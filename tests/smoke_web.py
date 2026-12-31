#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""C5 前端冒烟测试（Flask test_client）。

前置：
  1. 数据库已按 C 本地夹具（tests/fixtures/run_c_local.sh）或 A/B 正式脚本建好；
  2. 环境变量 SEDB_DSN 指向 web_ro 角色的登录账号（如 sedb_web），分页大小建议 SEDB_PAGE_SIZE=3。

运行：
  SEDB_DSN="host=127.0.0.1 port=5432 dbname=sedb_test user=sedb_web password=..." \
      python tests/smoke_web.py
退出码 0 表示通过；任一步失败会打印 FAIL 并以非零退出。
"""
from __future__ import annotations

import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

if not os.environ.get("SEDB_DSN"):
    print("FAIL: 请先设置 SEDB_DSN（web_ro 登录账号）")
    sys.exit(2)
os.environ.setdefault("SEDB_PAGE_SIZE", "3")

from web.app import app  # noqa: E402

client = app.test_client()
failures: list[str] = []


def check(cond: bool, message: str) -> None:
    if cond:
        print(f"PASS: {message}")
    else:
        failures.append(message)
        print(f"FAIL: {message}")


# 首页：只读对象清单
r = client.get("/")
html = r.get_data(as_text=True)
check(r.status_code == 200, "GET / 返回 200")
links = re.findall(r'href="/object/([^"]+)"', html)
check(len(links) > 0, f"首页列出可访问对象（{len(links)} 个）")
check("object/v_users_public" in html, "首页存在 v_users_public（脱敏用户视图）")
check("object/users" not in html, "首页不直接列出 users 基表")
check("object/audit_log" not in html, "首页不直接列出 audit_log 基表")

# 健康检查
r = client.get("/healthz")
check(r.status_code == 200 and r.get_json().get("status") == "ok", "GET /healthz 返回 ok")

# 敏感对象应 404（当前账号不可见 → 不在白名单）
for name in ("users", "audit_log"):
    r = client.get(f"/object/{name}")
    check(r.status_code == 404, f"/object/{name} 返回 404（web_ro 无权限）")

# 正常对象与分页
r = client.get("/object/posts?page=1")
html = r.get_data(as_text=True)
check(r.status_code == 200, "GET /object/posts?page=1 返回 200")
cells = re.findall(r'<td><div class="cell">(.*?)</div></td>', html, re.S)
check(any("&lt;p&gt;" in cell for cell in cells)
      and not any(re.search(r"<p(?:\s|>)", cell) for cell in cells),
      "posts.body 含 HTML 且已转义（未输出原始标签）")
r = client.get("/object/posts?page=2")
check(r.status_code == 200, "GET /object/posts?page=2 返回 200")

# 脱敏视图：敏感列名不出现在页面
r = client.get("/object/v_users_public")
html = r.get_data(as_text=True)
check(r.status_code == 200, "GET /object/v_users_public 返回 200")
for col in ("about_me", "location", "website_url", "last_access_date", "account_id"):
    check(col not in html, f"v_users_public 页面不出现敏感列名 {col}")

# 注入样式的对象名不被接受
r = client.get("/object/posts%27%20OR%201=1")
check(r.status_code == 404, "带注入样式字符的对象名返回 404")

if failures:
    print(f"\n{len(failures)} check(s) FAILED:")
    for item in failures:
        print(" -", item)
    sys.exit(1)
print("\nALL WEB SMOKE TESTS PASSED")
