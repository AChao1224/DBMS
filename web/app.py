#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Stack Exchange 数据库只读列表页（C 任务 C5）。

设计要点
--------
* 只读：连接参数强制 default_transaction_read_only=on，且只提供 GET 路由；
  线上应使用 080_security.sql 创建的 web_ro 角色成员账号连接（见 docs/frontend.md）。
* 不写死表名/列名：展示对象与列从 pg_catalog / information_schema 按当前账号权限发现；
  对象名由数据库返回的列表校验（白名单），查询使用 psycopg.sql 标识符转义 + 参数化。
* 分页：每页固定行数（默认 50），多取 1 行判断是否有下一页，避免 COUNT(*) 大表开销。
* 脱敏由数据库视图完成：users 通过 v_users_public、audit_log 通过 v_audit_public 展示，
  本应用不会也不能绕过视图去读基表的敏感列（web_ro 无基表权限）。
"""
from __future__ import annotations

import json
import os

import psycopg
from psycopg import sql
from psycopg.rows import dict_row
from flask import Flask, abort, jsonify, render_template, request

app = Flask(__name__)


def _env_int(name: str, default: int, minimum: int, maximum: int) -> int:
    try:
        value = int(os.environ.get(name, str(default)))
    except ValueError:
        value = default
    return max(minimum, min(maximum, value))


PAGE_SIZE = _env_int("SEDB_PAGE_SIZE", 50, 5, 200)
SCHEMA = os.environ.get("SEDB_SCHEMA", "public")
DSN = os.environ.get("SEDB_DSN", "").strip()


def _connect() -> psycopg.Connection:
    """建立只读连接。DSN 只从环境变量读取，不在页面/日志中输出。"""
    if not DSN:
        raise RuntimeError("SEDB_DSN 未设置；请参考 docs/frontend.md 配置只读连接串")
    return psycopg.connect(
        DSN,
        row_factory=dict_row,
        options="-c default_transaction_read_only=on",
    )


def _objects(cur) -> list[dict]:
    """当前账号可见（有 SELECT 权限）的表/视图清单。"""
    cur.execute(
        """
        SELECT
            c.oid,
            c.relname AS name,
            CASE WHEN c.relkind IN ('v', 'm') THEN 'view' ELSE 'table' END AS kind,
            pg_catalog.obj_description(c.oid, 'pg_class') AS description
        FROM pg_catalog.pg_class AS c
        JOIN pg_catalog.pg_namespace AS n ON n.oid = c.relnamespace
        WHERE n.nspname = %s
          AND c.relkind IN ('r', 'p', 'v', 'm')
          AND NOT c.relispartition
          AND pg_catalog.has_table_privilege(current_user, c.oid, 'SELECT')
        ORDER BY
            CASE WHEN c.relkind IN ('v', 'm') THEN 1 ELSE 0 END,
            c.relname
        """,
        (SCHEMA,),
    )
    return cur.fetchall()


def _columns(cur, oid: int) -> list[dict]:
    """当前账号可见的列（按物理顺序）。"""
    cur.execute(
        """
        SELECT
            a.attname AS name,
            pg_catalog.format_type(a.atttypid, a.atttypmod) AS data_type,
            pg_catalog.col_description(a.attrelid, a.attnum) AS description
        FROM pg_catalog.pg_attribute AS a
        WHERE a.attrelid = %s
          AND a.attnum > 0
          AND NOT a.attisdropped
          AND pg_catalog.has_column_privilege(current_user, a.attrelid, a.attnum, 'SELECT')
        ORDER BY a.attnum
        """,
        (oid,),
    )
    return cur.fetchall()


def _primary_key(cur, oid: int) -> list[str]:
    cur.execute(
        """
        SELECT a.attname AS name
        FROM pg_catalog.pg_index AS i
        JOIN LATERAL unnest(i.indkey::smallint[]) WITH ORDINALITY AS k(attnum, ord) ON TRUE
        JOIN pg_catalog.pg_attribute AS a
          ON a.attrelid = i.indrelid AND a.attnum = k.attnum
        WHERE i.indrelid = %s
          AND i.indisprimary
        ORDER BY k.ord
        """,
        (oid,),
    )
    return [r["name"] for r in cur.fetchall()]


@app.template_filter("cell")
def cell_filter(value) -> str:
    """单元格展示：NULL 用 —；结构化值转 JSON；长文本截断（Jinja 自动转义）。"""
    if value is None:
        return "—"
    if isinstance(value, (dict, list)):
        text = json.dumps(value, ensure_ascii=False)
    else:
        text = str(value)
    if len(text) > 240:
        text = text[:240] + " …"
    return text


@app.get("/")
def index():
    try:
        with _connect() as conn, conn.cursor() as cur:
            objects = _objects(cur)
    except (RuntimeError, psycopg.Error):
        app.logger.exception("数据库连接失败")
        return render_template(
            "error.html",
            title="无法连接数据库",
            message="请检查 PostgreSQL 是否运行，以及 SEDB_DSN 是否指向具有只读权限的账号。",
        ), 503

    tables = [o for o in objects if o["kind"] == "table"]
    views = [o for o in objects if o["kind"] == "view"]
    return render_template(
        "index.html",
        objects=objects,
        tables=tables,
        views=views,
        schema=SCHEMA,
        page_size=PAGE_SIZE,
    )


@app.get("/object/<path:object_name>")
def show_object(object_name: str):
    try:
        page = max(1, int(request.args.get("page", "1")))
    except ValueError:
        page = 1

    try:
        with _connect() as conn, conn.cursor() as cur:
            objects = _objects(cur)
            obj = next((o for o in objects if o["name"] == object_name), None)
            if obj is None:
                abort(404)

            columns = _columns(cur, obj["oid"])
            if not columns:
                abort(404)

            visible = {c["name"] for c in columns}
            pk = [name for name in _primary_key(cur, obj["oid"]) if name in visible]
            order_cols = pk if pk else [columns[0]["name"]]

            stmt = sql.SQL(
                "SELECT {fields} FROM {schema}.{relation} ORDER BY {order_by} "
                "LIMIT %s OFFSET %s"
            ).format(
                fields=sql.SQL(", ").join(sql.Identifier(c["name"]) for c in columns),
                schema=sql.Identifier(SCHEMA),
                relation=sql.Identifier(obj["name"]),
                order_by=sql.SQL(", ").join(sql.Identifier(n) for n in order_cols),
            )
            cur.execute(stmt, (PAGE_SIZE + 1, (page - 1) * PAGE_SIZE))
            fetched = cur.fetchall()
            has_next = len(fetched) > PAGE_SIZE
            rows = fetched[:PAGE_SIZE]
    except psycopg.Error:
        app.logger.exception("查询对象失败：%s", object_name)
        return render_template(
            "error.html",
            title="查询失败",
            message="数据库返回错误；请检查对象权限或稍后重试。",
        ), 503
    except RuntimeError:
        app.logger.exception("数据库连接失败")
        return render_template(
            "error.html",
            title="无法连接数据库",
            message="请检查 PostgreSQL 是否运行，以及 SEDB_DSN 是否已配置。",
        ), 503

    return render_template(
        "table.html",
        obj=obj,
        columns=columns,
        rows=rows,
        page=page,
        has_next=has_next,
        page_size=PAGE_SIZE,
        schema=SCHEMA,
        object_name=object_name,
    )


@app.get("/healthz")
def healthz():
    try:
        with _connect() as conn, conn.cursor() as cur:
            cur.execute("SELECT 1 AS ok")
            cur.fetchone()
    except (RuntimeError, psycopg.Error):
        return jsonify(status="error"), 503
    return jsonify(status="ok")


@app.errorhandler(404)
def not_found(_error):
    return render_template(
        "error.html",
        title="对象不存在",
        message="该对象不在当前只读账号的可访问清单中，或名称有误。",
    ), 404


if __name__ == "__main__":
    host = os.environ.get("SEDB_WEB_HOST", "127.0.0.1")
    port = int(os.environ.get("SEDB_WEB_PORT", "5000"))
    app.run(host=host, port=port, debug=False)
