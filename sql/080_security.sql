-- ============================================================================
-- owner : C
-- task  : C4
-- file  : sql/080_security.sql
-- requires:
--   sql/010_content_schema.sql, sql/020_users_review_schema.sql, sql/030_derived_governance_schema.sql,
--   sql/050_views_query.sql, sql/060_procedures.sql, sql/070_triggers.sql
-- notes:
--   1. 采用评审建议的“web_ro 方案 A”：非敏感基表 SELECT + users/audit_log 走脱敏视图。
--      v_audit_public 是为同时满足“前端可列出全部逻辑表”和“审计 detail 不暴露”而新增的视图，
--      已记录在 docs/decisions.md，待 A/B/C 确认；如不采纳，删除该视图及对应 GRANT 即可。
--   2. 需要具备 CREATEROLE 权限的账号执行（通常是 postgres / 安装账号）；脚本在空库按 run_all.sql
--      顺序执行，080 应排在最后（050/060/070 由 C 在 B6 接管后提供，须已存在）。
--   3. 5 个角色都是 NOLOGIN 的权限角色；应用 / 人员登录账号由 DBA 单独创建并授予相应角色
--      （见 docs/security.md 的“登录账号”一节），本脚本不创建口令。
--   4. 本脚本只授权、不转移对象 OWNER；迁移 DDL 由数据库所有者（或超级用户）执行。
-- ============================================================================

BEGIN;

-- ----------------------------------------------------------------------------
-- 1) 权限角色（幂等创建）
-- ----------------------------------------------------------------------------
DO $$
DECLARE
    r text;
BEGIN
    FOREACH r IN ARRAY ARRAY['db_owner', 'etl_writer', 'analyst_ro', 'web_ro', 'auditor'] LOOP
        IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = r) THEN
            EXECUTE format('CREATE ROLE %I NOLOGIN', r);
        END IF;
    END LOOP;
END $$;

-- ----------------------------------------------------------------------------
-- 2) schema 权限：public 不再对 PUBLIC 开放；只给本项目角色 USAGE
-- ----------------------------------------------------------------------------
REVOKE ALL ON SCHEMA public FROM PUBLIC;
GRANT USAGE ON SCHEMA public TO db_owner, etl_writer, analyst_ro, web_ro, auditor;
GRANT CREATE ON SCHEMA public TO db_owner;

-- ----------------------------------------------------------------------------
-- 3) etl_writer：装载核心表 + 写导入批次 + 使用 stg_*；无 DDL、无 audit_log 权限
-- ----------------------------------------------------------------------------
GRANT SELECT, INSERT, UPDATE, DELETE ON
    posts, comments, post_history, post_links, tags, post_tag,
    post_types, link_types, history_types, content_license,
    users, badges, votes, vote_types, close_reason_types
TO etl_writer;

GRANT SELECT, INSERT, UPDATE ON import_batch TO etl_writer;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO etl_writer;

-- 暂存表由 B 的 005_staging.sql 创建（stg_ 前缀）；存在多少授权多少，不因缺失而失败
DO $$
DECLARE
    t record;
BEGIN
    FOR t IN
        SELECT schemaname, tablename
        FROM pg_tables
        WHERE schemaname = 'public'
          AND tablename LIKE 'stg\_%' ESCAPE '\'
    LOOP
        EXECUTE format(
            'GRANT SELECT, INSERT, UPDATE, DELETE, TRUNCATE ON TABLE %I.%I TO etl_writer',
            t.schemaname, t.tablename
        );
    END LOOP;
END $$;

-- ----------------------------------------------------------------------------
-- 4) analyst_ro 与 web_ro：只读非敏感基表（20 张：A 的 10 + B 的 4 + C 的 6）
--    不包含 users（走 v_users_public）与 audit_log（走 v_audit_public / auditor）
-- ----------------------------------------------------------------------------
GRANT SELECT ON
    posts, comments, post_history, post_links, tags, post_tag,
    post_types, link_types, history_types, content_license,
    badges, votes, vote_types, close_reason_types,
    tag_stats, tag_cooccurrence, user_activity_summary,
    analysis_job, analysis_result, import_batch
TO analyst_ro, web_ro;

-- 4 个查询视图（050_views_query.sql，C 在 B6 接管）：前端/分析只读
GRANT SELECT ON
    v_question_detail, v_tag_usage, v_user_activity, v_import_qc
TO analyst_ro, web_ro;

-- ----------------------------------------------------------------------------
-- 5) 脱敏视图
--    v_users_public：隐藏 AboutMe / Location / WebsiteURL / LastAccessDate /
--                    AccountId（真实 Users 无 EmailHash / ProfileImageURL / Age，D-016）
--    v_audit_public：隐藏 audit_log.detail（可能包含变更细节）
-- ----------------------------------------------------------------------------
CREATE OR REPLACE VIEW v_users_public WITH (security_barrier = true) AS
SELECT
    u.id,
    u.display_name,
    u.reputation,
    u.creation_date,
    u.views,
    u.up_votes,
    u.down_votes
FROM users AS u;

COMMENT ON VIEW v_users_public IS
    '脱敏用户视图（替代 users 供只读前端/分析使用）：仅公开 id、display_name、reputation、creation_date、views、up_votes、down_votes';

CREATE OR REPLACE VIEW v_audit_public AS
SELECT
    a.id,
    a.occurred_at,
    a.actor,
    a.action,
    a.object_type,
    a.object_id
FROM audit_log AS a;

COMMENT ON VIEW v_audit_public IS
    '脱敏审计视图：供只读前端展示，隐藏 audit_log.detail；完整日志仅 auditor 可读';

GRANT SELECT ON v_users_public TO analyst_ro, web_ro, auditor;
GRANT SELECT ON v_audit_public TO web_ro, auditor;

-- ----------------------------------------------------------------------------
-- 6) auditor：审计日志、导入血缘与质检视图
-- ----------------------------------------------------------------------------
GRANT SELECT ON audit_log, import_batch, v_import_qc, v_audit_public TO auditor;

-- ----------------------------------------------------------------------------
-- 7) 敏感字段变更审计：trg_users_audit（触发器函数为 SECURITY DEFINER）
--    只记录“哪些列变了”，不记录旧值/新值；actor 取数据库会话的登录用户 session_user。
-- ----------------------------------------------------------------------------
CREATE OR REPLACE FUNCTION users_audit_fn() RETURNS trigger
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public, pg_temp
AS $$
DECLARE
    changed text[] := ARRAY[]::text[];
BEGIN
    -- 真实 Users 字段（B2，D-016）：无 email_hash / profile_image_url / age。
    IF OLD.about_me          IS DISTINCT FROM NEW.about_me          THEN changed := array_append(changed, 'about_me'); END IF;
    IF OLD.location          IS DISTINCT FROM NEW.location          THEN changed := array_append(changed, 'location'); END IF;
    IF OLD.website_url       IS DISTINCT FROM NEW.website_url       THEN changed := array_append(changed, 'website_url'); END IF;
    IF OLD.last_access_date  IS DISTINCT FROM NEW.last_access_date  THEN changed := array_append(changed, 'last_access_date'); END IF;

    IF cardinality(changed) = 0 THEN
        RETURN NEW;
    END IF;

    INSERT INTO public.audit_log (actor, action, object_type, object_id, detail)
    VALUES (
        session_user,
        'UPDATE_SENSITIVE',
        'users',
        NEW.id::text,
        jsonb_build_object('changed_columns', to_jsonb(changed))
    );
    RETURN NEW;
END;
$$;

REVOKE ALL ON FUNCTION users_audit_fn() FROM PUBLIC;

DROP TRIGGER IF EXISTS trg_users_audit ON users;
CREATE TRIGGER trg_users_audit
    AFTER UPDATE OF about_me, location, website_url, last_access_date
    ON users
    FOR EACH ROW
    EXECUTE FUNCTION users_audit_fn();

COMMENT ON FUNCTION users_audit_fn() IS
    'users 敏感列变更时写 audit_log（只记录变更列名与操作者，不记录值）';
COMMENT ON TRIGGER trg_users_audit ON users IS
    '审计 users 敏感字段变更；与 trg_accept_answer_check、trg_tag_stats_inc 共同构成 3 个触发器';

-- ----------------------------------------------------------------------------
-- 8) B 的过程/函数授权：存在性检查 + 按实际签名授权（ROUTINE 覆盖函数/过程）
--    约定：sp_refresh_* 与 sp_run_analysis 以 SECURITY DEFINER 实现（否则调用者无派生表写入权），
--          详见 docs/security.md 的“与 B 的接口约定”。
-- ----------------------------------------------------------------------------
DO $$
DECLARE
    v_missing text := '';
    v_fn text;
    rec record;
BEGIN
    FOREACH v_fn IN ARRAY ARRAY['sp_refresh_tag_stats', 'sp_refresh_tag_cooccurrence', 'sp_refresh_user_activity', 'sp_run_analysis'] LOOP
        IF NOT EXISTS (
            SELECT 1 FROM pg_proc p JOIN pg_namespace n ON n.oid = p.pronamespace
            WHERE n.nspname = 'public' AND p.proname = v_fn
        ) THEN
            v_missing := v_missing || v_fn || ' ';
        END IF;
    END LOOP;
    IF v_missing <> '' THEN
        RAISE EXCEPTION
            '080_security.sql：缺少过程/函数（请先执行 060_procedures.sql，B6 已由 C 接管）：%', v_missing;
    END IF;

    FOR rec IN
        SELECT n.nspname, p.proname, pg_get_function_identity_arguments(p.oid) AS args
        FROM pg_proc p JOIN pg_namespace n ON n.oid = p.pronamespace
        WHERE n.nspname = 'public'
          AND p.proname IN ('sp_refresh_tag_stats', 'sp_refresh_tag_cooccurrence', 'sp_refresh_user_activity')
    LOOP
        EXECUTE format('REVOKE ALL ON ROUTINE %I.%I(%s) FROM PUBLIC',
                       rec.nspname, rec.proname, rec.args);
        EXECUTE format('GRANT EXECUTE ON ROUTINE %I.%I(%s) TO etl_writer, analyst_ro',
                       rec.nspname, rec.proname, rec.args);
    END LOOP;

    FOR rec IN
        SELECT n.nspname, p.proname, pg_get_function_identity_arguments(p.oid) AS args
        FROM pg_proc p JOIN pg_namespace n ON n.oid = p.pronamespace
        WHERE n.nspname = 'public' AND p.proname = 'sp_run_analysis'
    LOOP
        EXECUTE format('REVOKE ALL ON ROUTINE %I.%I(%s) FROM PUBLIC',
                       rec.nspname, rec.proname, rec.args);
        EXECUTE format('GRANT EXECUTE ON ROUTINE %I.%I(%s) TO analyst_ro',
                       rec.nspname, rec.proname, rec.args);
    END LOOP;

    -- fn_orphan_report 为对象总账中的函数（B6 由 C 实现）；存在则授权
    FOR rec IN
        SELECT n.nspname, p.proname, pg_get_function_identity_arguments(p.oid) AS args
        FROM pg_proc p JOIN pg_namespace n ON n.oid = p.pronamespace
        WHERE n.nspname = 'public' AND p.proname = 'fn_orphan_report'
    LOOP
        EXECUTE format('REVOKE ALL ON ROUTINE %I.%I(%s) FROM PUBLIC',
                       rec.nspname, rec.proname, rec.args);
        EXECUTE format('GRANT EXECUTE ON ROUTINE %I.%I(%s) TO etl_writer, analyst_ro, auditor',
                       rec.nspname, rec.proname, rec.args);
    END LOOP;
END $$;

-- ----------------------------------------------------------------------------
-- 9) db_owner：运维角色的全量对象权限（对象 OWNER 不在本脚本中转移）
-- ----------------------------------------------------------------------------
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO db_owner;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO db_owner;
GRANT ALL PRIVILEGES ON ALL ROUTINES IN SCHEMA public TO db_owner;

COMMIT;

-- ============================================================================
-- 登录账号（由 DBA 按环境创建；不要把真实口令写进仓库或本文件）
--   CREATE USER sedb_web LOGIN PASSWORD '<change-me>';
--   GRANT web_ro TO sedb_web;
--   CREATE USER sedb_etl LOGIN PASSWORD '<change-me>';
--   GRANT etl_writer TO sedb_etl;
--   CREATE USER sedb_analyst LOGIN PASSWORD '<change-me>';
--   GRANT analyst_ro TO sedb_analyst;
-- 详见 docs/security.md。
-- ============================================================================
