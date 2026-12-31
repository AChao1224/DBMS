-- ============================================================================
-- owner : C
-- task  : C4
-- file  : tests/security_tests.sql
-- purpose: 验证 080_security.sql 的角色权限、脱敏视图与审计触发器。
-- requires: sql/010..080 全部执行完毕；C 的 050/060/070（B6 接管）与 080 的脱敏视图/审计触发器存在。
-- run    : psql -d <db> -v ON_ERROR_STOP=1 -f tests/security_tests.sql
-- notes  :
--   * 脚本会使用 SET LOCAL ROLE / BEGIN..ROLLBACK，不修改持久数据；
--     需要以超级用户或具备 SET ROLE 能力的迁移账号运行。
--   * 任何一项失败都会抛异常并非零退出（ON_ERROR_STOP=1）。
-- ============================================================================
\set ON_ERROR_STOP on

\echo '== 1/5 静态权限矩阵检查 =='
DO $$
BEGIN
    -- web_ro：只读非敏感表 + 脱敏视图，不能写、不能看 users/audit_log 基表
    IF NOT has_table_privilege('web_ro', 'public.posts', 'SELECT') THEN
        RAISE EXCEPTION 'FAIL: web_ro 不能 SELECT posts';
    END IF;
    IF NOT has_table_privilege('web_ro', 'public.v_users_public', 'SELECT') THEN
        RAISE EXCEPTION 'FAIL: web_ro 不能 SELECT v_users_public';
    END IF;
    IF NOT has_table_privilege('web_ro', 'public.v_audit_public', 'SELECT') THEN
        RAISE EXCEPTION 'FAIL: web_ro 不能 SELECT v_audit_public';
    END IF;
    IF has_table_privilege('web_ro', 'public.users', 'SELECT') THEN
        RAISE EXCEPTION 'FAIL: web_ro 不应能直接 SELECT users';
    END IF;
    IF has_table_privilege('web_ro', 'public.audit_log', 'SELECT') THEN
        RAISE EXCEPTION 'FAIL: web_ro 不应能直接 SELECT audit_log';
    END IF;
    IF has_table_privilege('web_ro', 'public.posts', 'INSERT') THEN
        RAISE EXCEPTION 'FAIL: web_ro 不应能 INSERT posts';
    END IF;

    -- analyst_ro：只读核心/派生 + v_users_public，看不到 users/audit_log 基表
    IF NOT has_table_privilege('analyst_ro', 'public.posts', 'SELECT') THEN
        RAISE EXCEPTION 'FAIL: analyst_ro 不能 SELECT posts';
    END IF;
    IF NOT has_table_privilege('analyst_ro', 'public.v_users_public', 'SELECT') THEN
        RAISE EXCEPTION 'FAIL: analyst_ro 不能 SELECT v_users_public';
    END IF;
    IF has_table_privilege('analyst_ro', 'public.users', 'SELECT') THEN
        RAISE EXCEPTION 'FAIL: analyst_ro 不应能直接 SELECT users';
    END IF;
    IF has_table_privilege('analyst_ro', 'public.audit_log', 'SELECT') THEN
        RAISE EXCEPTION 'FAIL: analyst_ro 不应能直接 SELECT audit_log';
    END IF;
    IF has_table_privilege('analyst_ro', 'public.posts', 'INSERT') THEN
        RAISE EXCEPTION 'FAIL: analyst_ro 不应能 INSERT posts';
    END IF;
    IF has_table_privilege('analyst_ro', 'public.analysis_job', 'INSERT') THEN
        RAISE EXCEPTION 'FAIL: analyst_ro 应通过 sp_run_analysis 写任务，不应直接 INSERT analysis_job';
    END IF;

    -- etl_writer：可写核心表与暂存表，不能读审计日志
    IF NOT has_table_privilege('etl_writer', 'public.posts', 'INSERT') THEN
        RAISE EXCEPTION 'FAIL: etl_writer 不能 INSERT posts';
    END IF;
    IF NOT has_table_privilege('etl_writer', 'public.users', 'UPDATE') THEN
        RAISE EXCEPTION 'FAIL: etl_writer 不能 UPDATE users';
    END IF;
    IF NOT has_table_privilege('etl_writer', 'public.stg_posts', 'INSERT') THEN
        RAISE EXCEPTION 'FAIL: etl_writer 不能写 stg_posts';
    END IF;
    IF has_table_privilege('etl_writer', 'public.audit_log', 'SELECT') THEN
        RAISE EXCEPTION 'FAIL: etl_writer 不应能 SELECT audit_log';
    END IF;

    -- auditor：能读审计日志 / 导入批次 / 质检视图，看不到 users 基表
    IF NOT has_table_privilege('auditor', 'public.audit_log', 'SELECT') THEN
        RAISE EXCEPTION 'FAIL: auditor 不能 SELECT audit_log';
    END IF;
    IF NOT has_table_privilege('auditor', 'public.import_batch', 'SELECT') THEN
        RAISE EXCEPTION 'FAIL: auditor 不能 SELECT import_batch';
    END IF;
    IF NOT has_table_privilege('auditor', 'public.v_import_qc', 'SELECT') THEN
        RAISE EXCEPTION 'FAIL: auditor 不能 SELECT v_import_qc';
    END IF;
    IF has_table_privilege('auditor', 'public.users', 'SELECT') THEN
        RAISE EXCEPTION 'FAIL: auditor 不应能直接 SELECT users';
    END IF;

    -- 例程存在性 + EXECUTE 授权（B6 已由 C 接管；060_procedures.sql）
    IF NOT EXISTS (
        SELECT 1 FROM pg_proc p JOIN pg_namespace n ON n.oid = p.pronamespace
        WHERE n.nspname = 'public' AND p.proname = 'sp_run_analysis'
    ) THEN
        RAISE EXCEPTION 'FAIL: 缺少 sp_run_analysis（060_procedures.sql 未执行？）';
    END IF;
    IF EXISTS (
        SELECT 1 FROM pg_proc p JOIN pg_namespace n ON n.oid = p.pronamespace
        WHERE n.nspname = 'public' AND p.proname = 'sp_run_analysis'
          AND NOT has_function_privilege('analyst_ro', p.oid, 'EXECUTE')
    ) THEN
        RAISE EXCEPTION 'FAIL: analyst_ro 不能 EXECUTE sp_run_analysis';
    END IF;
    IF EXISTS (
        SELECT 1 FROM pg_proc p JOIN pg_namespace n ON n.oid = p.pronamespace
        WHERE n.nspname = 'public'
          AND p.proname IN ('sp_refresh_tag_stats', 'sp_refresh_tag_cooccurrence', 'sp_refresh_user_activity')
          AND (NOT has_function_privilege('etl_writer', p.oid, 'EXECUTE')
               OR NOT has_function_privilege('analyst_ro', p.oid, 'EXECUTE'))
    ) THEN
        RAISE EXCEPTION 'FAIL: etl_writer / analyst_ro 不能 EXECUTE 全部刷新过程';
    END IF;

    -- web_ro 不应能调用刷新 / 分析 / 质检例程（PUBLIC 的默认 EXECUTE 必须被收回）
    IF EXISTS (
        SELECT 1 FROM pg_proc p JOIN pg_namespace n ON n.oid = p.pronamespace
        WHERE n.nspname = 'public'
          AND p.proname IN ('sp_refresh_tag_stats', 'sp_refresh_tag_cooccurrence',
                            'sp_refresh_user_activity', 'sp_run_analysis', 'fn_orphan_report')
          AND has_function_privilege('web_ro', p.oid, 'EXECUTE')
    ) THEN
        RAISE EXCEPTION 'FAIL: web_ro 不应能 EXECUTE 刷新/分析/质检例程';
    END IF;

    -- etl_writer 不应能调用 sp_run_analysis（只对 analyst_ro 授权）
    IF EXISTS (
        SELECT 1 FROM pg_proc p JOIN pg_namespace n ON n.oid = p.pronamespace
        WHERE n.nspname = 'public' AND p.proname = 'sp_run_analysis'
          AND has_function_privilege('etl_writer', p.oid, 'EXECUTE')
    ) THEN
        RAISE EXCEPTION 'FAIL: etl_writer 不应能 EXECUTE sp_run_analysis';
    END IF;

    RAISE NOTICE 'PASS: 静态权限矩阵（web_ro / analyst_ro / etl_writer / auditor）';
END $$;

\echo '== 2/5 脱敏视图列检查 =='
DO $$
DECLARE
    v_n int;
BEGIN
    -- 真实 Users 字段（B2，D-016）：敏感列是 account_id / about_me / location / website_url / last_access_date
    SELECT count(*) INTO v_n
    FROM information_schema.columns
    WHERE table_schema = 'public'
      AND table_name = 'v_users_public'
      AND column_name IN ('account_id', 'about_me', 'location', 'website_url',
                          'email_hash', 'profile_image_url', 'last_access_date');
    IF v_n > 0 THEN
        RAISE EXCEPTION 'FAIL: v_users_public 暴露了 % 个敏感列', v_n;
    END IF;
    IF EXISTS (
        SELECT 1 FROM information_schema.columns
        WHERE table_schema = 'public' AND table_name = 'v_users_public'
          AND column_name NOT IN ('id', 'display_name', 'reputation', 'creation_date',
                                  'views', 'up_votes', 'down_votes')
    ) THEN
        RAISE EXCEPTION 'FAIL: v_users_public 出现了预期之外的列';
    END IF;

    SELECT count(*) INTO v_n
    FROM information_schema.columns
    WHERE table_schema = 'public'
      AND table_name = 'v_audit_public'
      AND column_name = 'detail';
    IF v_n > 0 THEN
        RAISE EXCEPTION 'FAIL: v_audit_public 暴露了 detail 列';
    END IF;

    RAISE NOTICE 'PASS: v_users_public / v_audit_public 不暴露敏感列';
END $$;

\echo '== 3/5 web_ro 实际访问测试（拒绝 users / audit_log，允许 posts / v_users_public） =='
BEGIN;
SET LOCAL ROLE web_ro;
DO $$
BEGIN
    BEGIN
        PERFORM 1 FROM public.users LIMIT 1;
        RAISE EXCEPTION 'FAIL: web_ro 实际读到了 users';
    EXCEPTION WHEN insufficient_privilege THEN
        RAISE NOTICE 'PASS: web_ro 读取 users 被拒绝';
    END;

    BEGIN
        PERFORM 1 FROM public.audit_log LIMIT 1;
        RAISE EXCEPTION 'FAIL: web_ro 实际读到了 audit_log';
    EXCEPTION WHEN insufficient_privilege THEN
        RAISE NOTICE 'PASS: web_ro 读取 audit_log 被拒绝';
    END;

    BEGIN
        PERFORM 1 FROM public.posts LIMIT 1;
        PERFORM 1 FROM public.v_users_public LIMIT 1;
        PERFORM 1 FROM public.v_question_detail LIMIT 1;
        RAISE NOTICE 'PASS: web_ro 可读 posts / v_users_public / v_question_detail';
    END;
END $$;
ROLLBACK;

\echo '== 4/5 etl_writer 敏感更新 + 审计触发器（事务内验证，随后回滚） =='
BEGIN;
SET LOCAL ROLE etl_writer;
UPDATE public.users SET location = 'TestCity' WHERE id = 104;
RESET ROLE;
DO $$
DECLARE
    v_n int;
BEGIN
    SELECT count(*) INTO v_n
    FROM public.audit_log
    WHERE object_type = 'users'
      AND object_id = '104'
      AND action = 'UPDATE_SENSITIVE'
      AND detail -> 'changed_columns' @> '["location"]'::jsonb;
    IF v_n <> 1 THEN
        RAISE EXCEPTION 'FAIL: etl_writer 更新 users.location 后应有 1 条审计日志，实际 %', v_n;
    END IF;
    RAISE NOTICE 'PASS: etl_writer 更新 users.location 触发审计（仅记录变更列名）';
END $$;
ROLLBACK;

\echo '== 5/5 非敏感更新不写审计；敏感更新写审计 =='
BEGIN;
DO $$
DECLARE
    v_before bigint;
    v_after bigint;
BEGIN
    SELECT count(*) INTO v_before FROM public.audit_log;

    UPDATE public.users SET reputation = reputation WHERE id = 101;
    SELECT count(*) INTO v_after FROM public.audit_log;
    IF v_after <> v_before THEN
        RAISE EXCEPTION 'FAIL: 非敏感列（reputation）更新不应写审计';
    END IF;

    UPDATE public.users SET about_me = 'audit test' WHERE id = 101;
    SELECT count(*) INTO v_after FROM public.audit_log;
    IF v_after <> v_before + 1 THEN
        RAISE EXCEPTION 'FAIL: users.about_me 更新应写 1 条审计，实际 %', v_after - v_before;
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM public.audit_log
        WHERE object_type = 'users' AND object_id = '101'
          AND action = 'UPDATE_SENSITIVE'
          AND detail -> 'changed_columns' @> '["about_me"]'::jsonb
          AND NOT (detail ? 'old_value')
    ) THEN
        RAISE EXCEPTION 'FAIL: 审计日志内容不正确（应含 changed_columns，不含值）';
    END IF;

    RAISE NOTICE 'PASS: 非敏感更新不写审计，敏感更新写审计且不含原值';
END $$;
ROLLBACK;

\echo '== ALL SECURITY TESTS PASSED =='
SELECT 'ALL SECURITY TESTS PASSED' AS result;
