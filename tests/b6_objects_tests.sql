-- ============================================================================
-- owner : C（B6 接管）
-- task  : B6 测试：视图结果、过程幂等、sp_run_analysis、触发器、fn_orphan_report
-- requires: 010/020/030/050/060/070/080 全部执行；建议在 C 的合成夹具库中运行
--           psql -d <db> -v ON_ERROR_STOP=1 -f tests/b6_objects_tests.sql
-- notes  :
--   * 断言基于“与重算结果一致 / 与对象定义一致”，不写死夹具的具体行数（可在真实数据上重跑）；
--   * 修改数据的测试均放在 BEGIN … ROLLBACK 中，不留下持久变更；
--   * 需要超级用户或能调用 SECURITY DEFINER 例程、能写测试表的账号。
-- ============================================================================
\set ON_ERROR_STOP on

\echo '== B6 1/5 对象清单与 SECURITY DEFINER =='
DO $$
DECLARE
    v_name text;
BEGIN
    FOREACH v_name IN ARRAY ARRAY['v_question_detail', 'v_tag_usage', 'v_user_activity',
                                  'v_import_qc', 'v_users_public', 'v_audit_public'] LOOP
        IF to_regclass('public.' || v_name) IS NULL THEN
            RAISE EXCEPTION 'FAIL: 缺少视图 %', v_name;
        END IF;
    END LOOP;

    FOREACH v_name IN ARRAY ARRAY['sp_refresh_tag_stats', 'sp_refresh_tag_cooccurrence',
                                  'sp_refresh_user_activity', 'sp_run_analysis', 'fn_orphan_report'] LOOP
        IF NOT EXISTS (
            SELECT 1 FROM pg_proc p JOIN pg_namespace n ON n.oid = p.pronamespace
            WHERE n.nspname = 'public' AND p.proname = v_name
        ) THEN
            RAISE EXCEPTION 'FAIL: 缺少例程 %', v_name;
        END IF;
    END LOOP;

    IF EXISTS (
        SELECT 1 FROM pg_proc p JOIN pg_namespace n ON n.oid = p.pronamespace
        WHERE n.nspname = 'public'
          AND p.proname IN ('sp_refresh_tag_stats', 'sp_refresh_tag_cooccurrence',
                            'sp_refresh_user_activity', 'sp_run_analysis', 'fn_orphan_report')
          AND NOT p.prosecdef
    ) THEN
        RAISE EXCEPTION 'FAIL: B6 的例程必须全部为 SECURITY DEFINER';
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM pg_trigger t JOIN pg_class c ON c.oid = t.tgrelid
        WHERE NOT t.tgisinternal AND t.tgname = 'trg_accept_answer_check' AND c.relname = 'posts'
    ) THEN
        RAISE EXCEPTION 'FAIL: 缺少触发器 trg_accept_answer_check';
    END IF;
    IF NOT EXISTS (
        SELECT 1 FROM pg_trigger t JOIN pg_class c ON c.oid = t.tgrelid
        WHERE NOT t.tgisinternal AND t.tgname = 'trg_tag_stats_inc' AND c.relname = 'post_tag'
    ) THEN
        RAISE EXCEPTION 'FAIL: 缺少触发器 trg_tag_stats_inc';
    END IF;
    IF NOT EXISTS (
        SELECT 1 FROM pg_trigger t JOIN pg_class c ON c.oid = t.tgrelid
        WHERE NOT t.tgisinternal AND t.tgname = 'trg_users_audit' AND c.relname = 'users'
    ) THEN
        RAISE EXCEPTION 'FAIL: 缺少触发器 trg_users_audit';
    END IF;

    RAISE NOTICE 'PASS: 6 视图 / 4 过程 / 3 触发器 / 1 函数（+ 支撑函数）存在；例程均为 SECURITY DEFINER';
END $$;

\echo '== B6 2/5 查询视图 =='
BEGIN;
INSERT INTO public.import_batch (batch_name, rows_read, rows_loaded, rows_rejected, status)
VALUES ('b6-test-batch', 100, 95, 5, 'succeeded');

DO $$
BEGIN
    IF (SELECT count(*) FROM public.v_question_detail)
       <> (SELECT count(*) FROM public.posts WHERE post_type_id = 1) THEN
        RAISE EXCEPTION 'FAIL: v_question_detail 行数与问题数不一致';
    END IF;
    IF (SELECT count(*) FROM public.v_tag_usage) <> (SELECT count(*) FROM public.tags) THEN
        RAISE EXCEPTION 'FAIL: v_tag_usage 行数与 tags 不一致';
    END IF;
    IF (SELECT count(*) FROM public.v_user_activity) <> (SELECT count(*) FROM public.users) THEN
        RAISE EXCEPTION 'FAIL: v_user_activity 行数与 users 不一致';
    END IF;
    IF (SELECT count(*) FROM public.v_import_qc) <> (SELECT count(*) FROM public.import_batch) THEN
        RAISE EXCEPTION 'FAIL: v_import_qc 行数与 import_batch 不一致';
    END IF;
    IF NOT EXISTS (
        SELECT 1 FROM public.v_import_qc
        WHERE batch_name = 'b6-test-batch' AND rejected_pct = 5.00
    ) THEN
        RAISE EXCEPTION 'FAIL: v_import_qc 的 rejected_pct 计算错误';
    END IF;

    IF EXISTS (
        SELECT 1 FROM information_schema.columns
        WHERE table_schema = 'public'
          AND table_name IN ('v_question_detail', 'v_user_activity')
          AND column_name IN ('about_me', 'location', 'website_url', 'last_access_date',
                              'account_id', 'email_hash', 'profile_image_url')
    ) THEN
        RAISE EXCEPTION 'FAIL: 查询视图暴露了 users 敏感列';
    END IF;

    IF EXISTS (
        SELECT 1
        FROM public.v_question_detail AS v
        JOIN public.posts AS a ON a.id = v.accepted_answer_id
        WHERE v.accepted_answer_id IS NOT NULL
          AND v.accepted_answer_score IS DISTINCT FROM a.score
    ) THEN
        RAISE EXCEPTION 'FAIL: v_question_detail 的 accepted_answer_score 与 posts 不一致';
    END IF;

    RAISE NOTICE 'PASS: 4 个查询视图行数正确；无敏感列；采纳答案摘要正确；导入质检 rejected_pct 正确';
END $$;
ROLLBACK;

\echo '== B6 3/5 过程幂等与重算一致 =='
CALL public.sp_refresh_tag_stats();
CALL public.sp_refresh_tag_stats();
CALL public.sp_refresh_tag_cooccurrence();
CALL public.sp_refresh_tag_cooccurrence();
CALL public.sp_refresh_user_activity();
CALL public.sp_refresh_user_activity();

DO $$
BEGIN
    -- tag_stats 与重算一致
    IF EXISTS (
        WITH recomputed AS (
            SELECT t.id AS tag_id,
                   count(*) FILTER (WHERE p.post_type_id = 1)::bigint AS question_count,
                   count(*) FILTER (WHERE p.post_type_id = 2)::bigint AS answer_count,
                   count(p.id)::bigint AS post_count,
                   COALESCE(sum(p.score), 0)::bigint AS score_sum,
                   max(p.creation_date) AS last_post_date
            FROM public.tags AS t
            LEFT JOIN public.post_tag AS pt ON pt.tag_id = t.id
            LEFT JOIN public.posts AS p ON p.id = pt.post_id
            GROUP BY t.id
        )
        SELECT 1
        FROM recomputed AS r
        FULL JOIN public.tag_stats AS s ON s.tag_id = r.tag_id
        WHERE r.tag_id IS NULL OR s.tag_id IS NULL
           OR s.question_count IS DISTINCT FROM r.question_count
           OR s.answer_count IS DISTINCT FROM r.answer_count
           OR s.post_count IS DISTINCT FROM r.post_count
           OR s.score_sum IS DISTINCT FROM r.score_sum
           OR s.last_post_date IS DISTINCT FROM r.last_post_date
    ) THEN
        RAISE EXCEPTION 'FAIL: tag_stats 与重算不一致';
    END IF;

    IF EXISTS (
        SELECT 1 FROM public.tag_stats
        WHERE avg_score IS DISTINCT FROM
              CASE WHEN post_count = 0 THEN NULL
                   ELSE round(score_sum::numeric / post_count, 2) END
    ) THEN
        RAISE EXCEPTION 'FAIL: avg_score 生成列与公式不一致';
    END IF;

    -- tag_cooccurrence 与重算一致
    IF EXISTS (
        WITH recomputed AS (
            SELECT a.tag_id AS tag_a_id, b.tag_id AS tag_b_id, count(*)::bigint AS cooccurrence_count
            FROM public.post_tag AS a
            JOIN public.post_tag AS b
              ON a.post_id = b.post_id AND a.tag_id < b.tag_id
            GROUP BY a.tag_id, b.tag_id
        )
        SELECT 1
        FROM recomputed AS r
        FULL JOIN public.tag_cooccurrence AS c
          ON c.tag_a_id = r.tag_a_id AND c.tag_b_id = r.tag_b_id
        WHERE r.tag_a_id IS NULL OR c.tag_a_id IS NULL
           OR c.cooccurrence_count IS DISTINCT FROM r.cooccurrence_count
    ) THEN
        RAISE EXCEPTION 'FAIL: tag_cooccurrence 与重算不一致';
    END IF;

    -- user_activity_summary 与重算一致
    IF EXISTS (
        WITH post_agg AS (
            SELECT owner_user_id AS user_id,
                   count(*) FILTER (WHERE post_type_id = 1)::bigint AS question_count,
                   count(*) FILTER (WHERE post_type_id = 2)::bigint AS answer_count,
                   max(creation_date) AS last_post_date
            FROM public.posts WHERE owner_user_id IS NOT NULL GROUP BY owner_user_id
        ),
        comment_agg AS (
            SELECT user_id, count(*)::bigint AS comment_count
            FROM public.comments WHERE user_id IS NOT NULL GROUP BY user_id
        ),
        vote_agg AS (
            SELECT user_id, count(*)::bigint AS vote_given_count
            FROM public.votes WHERE user_id IS NOT NULL GROUP BY user_id
        ),
        badge_agg AS (
            SELECT user_id, count(*)::bigint AS badge_count
            FROM public.badges WHERE user_id IS NOT NULL GROUP BY user_id
        ),
        recomputed AS (
            SELECT u.id AS user_id,
                   COALESCE(p.question_count, 0) AS question_count,
                   COALESCE(p.answer_count, 0) AS answer_count,
                   COALESCE(c.comment_count, 0) AS comment_count,
                   COALESCE(v.vote_given_count, 0) AS vote_given_count,
                   COALESCE(b.badge_count, 0) AS badge_count,
                   p.last_post_date
            FROM public.users AS u
            LEFT JOIN post_agg AS p ON p.user_id = u.id
            LEFT JOIN comment_agg AS c ON c.user_id = u.id
            LEFT JOIN vote_agg AS v ON v.user_id = u.id
            LEFT JOIN badge_agg AS b ON b.user_id = u.id
        )
        SELECT 1
        FROM recomputed AS r
        FULL JOIN public.user_activity_summary AS s ON s.user_id = r.user_id
        WHERE r.user_id IS NULL OR s.user_id IS NULL
           OR s.question_count IS DISTINCT FROM r.question_count
           OR s.answer_count IS DISTINCT FROM r.answer_count
           OR s.comment_count IS DISTINCT FROM r.comment_count
           OR s.vote_given_count IS DISTINCT FROM r.vote_given_count
           OR s.badge_count IS DISTINCT FROM r.badge_count
           OR s.last_post_date IS DISTINCT FROM r.last_post_date
    ) THEN
        RAISE EXCEPTION 'FAIL: user_activity_summary 与重算不一致';
    END IF;

    RAISE NOTICE 'PASS: 三个刷新过程重复执行结果一致；tag_stats / tag_cooccurrence / user_activity_summary 与重算一致';
END $$;

\echo '== B6 4/5 sp_run_analysis（RQ1/RQ2/RQ3/ADHOC/失败任务） =='
BEGIN;
CALL public.sp_run_analysis('b6-test-rq1', 'RQ1', '{"top_n": 3, "min_count": 1}'::jsonb);
CALL public.sp_run_analysis('b6-test-rq2', 'RQ2', '{}'::jsonb);
CALL public.sp_run_analysis('b6-test-rq3', 'RQ3', '{}'::jsonb);
CALL public.sp_run_analysis('b6-test-adhoc', 'ADHOC', '{}'::jsonb);
CALL public.sp_run_analysis('b6-test-fail', 'RQ1', '{"top_n": "not-an-int"}'::jsonb);

DO $$
DECLARE
    v_job_id bigint;
    v_rows   bigint;
    v_expect bigint;
BEGIN
    -- RQ1
    SELECT id INTO v_job_id FROM public.analysis_job
    WHERE job_name = 'b6-test-rq1' ORDER BY id DESC LIMIT 1;
    IF v_job_id IS NULL OR NOT EXISTS (
        SELECT 1 FROM public.analysis_job WHERE id = v_job_id AND status = 'succeeded'
    ) THEN
        RAISE EXCEPTION 'FAIL: RQ1 任务不存在或未成功';
    END IF;
    SELECT count(*) INTO v_expect FROM public.tag_cooccurrence WHERE cooccurrence_count >= 1;
    v_expect := LEAST(3, v_expect);
    SELECT count(*) INTO v_rows FROM public.analysis_result WHERE job_id = v_job_id;
    IF v_rows <> v_expect THEN
        RAISE EXCEPTION 'FAIL: RQ1 结果行数 %，期望 %', v_rows, v_expect;
    END IF;
    IF v_rows > 0 AND (
        EXISTS (
            SELECT 1 FROM public.analysis_result AS r
            WHERE r.job_id = v_job_id
              AND NOT (r.payload ? 'tag_a' AND r.payload ? 'tag_b' AND r.payload ? 'cooccurrence_count')
        )
        OR EXISTS (
            SELECT 1 FROM public.analysis_result AS r, LATERAL jsonb_object_keys(r.payload) AS k
            WHERE r.job_id = v_job_id
              AND k NOT IN ('tag_a', 'tag_b', 'cooccurrence_count')
        )
    ) THEN
        RAISE EXCEPTION 'FAIL: RQ1 结果 payload 字段不符合约定';
    END IF;

    -- RQ2
    SELECT id INTO v_job_id FROM public.analysis_job
    WHERE job_name = 'b6-test-rq2' ORDER BY id DESC LIMIT 1;
    IF v_job_id IS NULL OR NOT EXISTS (
        SELECT 1 FROM public.analysis_job WHERE id = v_job_id AND status = 'succeeded'
    ) THEN
        RAISE EXCEPTION 'FAIL: RQ2 任务不存在或未成功';
    END IF;
    SELECT count(*) INTO v_expect FROM public.posts WHERE post_type_id = 1;
    SELECT count(*) INTO v_rows FROM public.analysis_result WHERE job_id = v_job_id;
    IF v_expect > 0 AND v_rows = 0 THEN
        RAISE EXCEPTION 'FAIL: 有问题数据但 RQ2 无结果';
    END IF;
    IF v_rows > 0 AND EXISTS (
        SELECT 1 FROM public.analysis_result AS r
        WHERE r.job_id = v_job_id
          AND NOT (r.payload ? 'answer_bucket' AND r.payload ? 'questions'
                   AND r.payload ? 'accepted_questions' AND r.payload ? 'acceptance_rate_pct'
                   AND r.payload ? 'avg_score')
    ) THEN
        RAISE EXCEPTION 'FAIL: RQ2 结果 payload 字段不符合约定';
    END IF;

    -- RQ3
    SELECT id INTO v_job_id FROM public.analysis_job
    WHERE job_name = 'b6-test-rq3' ORDER BY id DESC LIMIT 1;
    IF v_job_id IS NULL OR NOT EXISTS (
        SELECT 1 FROM public.analysis_job WHERE id = v_job_id AND status = 'succeeded'
    ) THEN
        RAISE EXCEPTION 'FAIL: RQ3 任务不存在或未成功';
    END IF;
    SELECT count(*) INTO v_expect FROM public.users WHERE creation_date IS NOT NULL;
    SELECT count(*) INTO v_rows FROM public.analysis_result WHERE job_id = v_job_id;
    IF v_expect > 0 AND v_rows = 0 THEN
        RAISE EXCEPTION 'FAIL: 有用户数据但 RQ3 无结果';
    END IF;
    IF v_rows > 0 AND EXISTS (
        SELECT 1 FROM public.analysis_result AS r
        WHERE r.job_id = v_job_id
          AND NOT (r.payload ? 'join_year' AND r.payload ? 'users'
                   AND r.payload ? 'avg_questions' AND r.payload ? 'avg_answers'
                   AND r.payload ? 'avg_badges')
    ) THEN
        RAISE EXCEPTION 'FAIL: RQ3 结果 payload 字段不符合约定';
    END IF;

    -- ADHOC
    SELECT id INTO v_job_id FROM public.analysis_job
    WHERE job_name = 'b6-test-adhoc' ORDER BY id DESC LIMIT 1;
    IF v_job_id IS NULL OR NOT EXISTS (
        SELECT 1 FROM public.analysis_job WHERE id = v_job_id AND status = 'succeeded'
    ) OR EXISTS (SELECT 1 FROM public.analysis_result WHERE job_id = v_job_id) THEN
        RAISE EXCEPTION 'FAIL: ADHOC 任务应成功且无结果行';
    END IF;

    -- 失败任务：参数转换错误被内部捕获，任务保留 failed + error_message，且无结果行
    SELECT id INTO v_job_id FROM public.analysis_job
    WHERE job_name = 'b6-test-fail' ORDER BY id DESC LIMIT 1;
    IF v_job_id IS NULL OR NOT EXISTS (
        SELECT 1 FROM public.analysis_job
        WHERE id = v_job_id AND status = 'failed' AND error_message IS NOT NULL
    ) OR EXISTS (SELECT 1 FROM public.analysis_result WHERE job_id = v_job_id) THEN
        RAISE EXCEPTION 'FAIL: 失败任务的失败状态 / error_message / 结果清理不正确';
    END IF;

    RAISE NOTICE 'PASS: sp_run_analysis 的 RQ1/RQ2/RQ3/ADHOC/失败任务行为符合约定';
END $$;
ROLLBACK;

\echo '== B6 5/5 触发器与 fn_orphan_report =='
-- 5.1 accepted_answer_id 校验（事务回滚，不留下修改）
BEGIN;
DO $$
DECLARE
    v_q_id            bigint;
    v_own_answer      bigint;
    v_other_answer    bigint;
    v_other_question  bigint;
    v_move_question   bigint;
BEGIN
    SELECT q.id,
           (SELECT a.id FROM public.posts AS a
            WHERE a.parent_id = q.id AND a.post_type_id = 2
            ORDER BY a.id LIMIT 1)
      INTO v_q_id, v_own_answer
    FROM public.posts AS q
    WHERE q.post_type_id = 1
      AND EXISTS (SELECT 1 FROM public.posts AS a WHERE a.parent_id = q.id AND a.post_type_id = 2)
    ORDER BY q.id
    LIMIT 1;

    IF v_q_id IS NULL THEN
        RAISE NOTICE 'SKIP: 没有可测试的“问题 + 回答”数据';
        RETURN;
    END IF;

    -- 合法：指向自己的回答
    UPDATE public.posts SET accepted_answer_id = v_own_answer WHERE id = v_q_id;

    -- 非法：把已被采纳的回答移到别的问题（否则原采纳关系会静默失效）
    SELECT id INTO v_move_question
    FROM public.posts
    WHERE post_type_id = 1 AND id <> v_q_id
    ORDER BY id LIMIT 1;
    IF v_move_question IS NOT NULL THEN
        BEGIN
            UPDATE public.posts
            SET parent_id = v_move_question
            WHERE id = v_own_answer;
            RAISE EXCEPTION 'FAIL: 已采纳回答被移到其他问题后仍成功';
        EXCEPTION WHEN check_violation THEN
            RAISE NOTICE 'PASS: 已采纳回答的 parent_id 变更被 trg_accept_answer_check 拒绝';
        END;
    END IF;

    -- 非法：把已被采纳的回答改成问题类型
    BEGIN
        UPDATE public.posts
        SET post_type_id = 1, parent_id = NULL
        WHERE id = v_own_answer;
        RAISE EXCEPTION 'FAIL: 已采纳回答被改成问题后仍成功';
    EXCEPTION WHEN check_violation THEN
        RAISE NOTICE 'PASS: 已采纳回答的 post_type_id 变更被 trg_accept_answer_check 拒绝';
    END;

    -- 非法：指向另一个问题的回答
    SELECT a.id INTO v_other_answer
    FROM public.posts AS a
    WHERE a.post_type_id = 2 AND a.parent_id <> v_q_id
    ORDER BY a.id LIMIT 1;
    IF v_other_answer IS NOT NULL THEN
        BEGIN
            UPDATE public.posts SET accepted_answer_id = v_other_answer WHERE id = v_q_id;
            RAISE EXCEPTION 'FAIL: 接受了其他问题的回答 %', v_other_answer;
        EXCEPTION WHEN check_violation THEN
            RAISE NOTICE 'PASS: 其他问题的回答被 trg_accept_answer_check 拒绝';
        END;
    END IF;

    -- 非法：指向一个问题（而非回答）
    SELECT id INTO v_other_question
    FROM public.posts WHERE post_type_id = 1 AND id <> v_q_id
    ORDER BY id LIMIT 1;
    IF v_other_question IS NOT NULL THEN
        BEGIN
            UPDATE public.posts SET accepted_answer_id = v_other_question WHERE id = v_q_id;
            RAISE EXCEPTION 'FAIL: accepted_answer_id 指向了问题 %', v_other_question;
        EXCEPTION WHEN check_violation THEN
            RAISE NOTICE 'PASS: 指向问题（而非回答）的 accepted_answer_id 被拒绝';
        END;
    END IF;

    -- 非法：回答行不能设置 accepted_answer_id
    IF EXISTS (SELECT 1 FROM public.posts WHERE post_type_id = 2) THEN
        BEGIN
            UPDATE public.posts
            SET accepted_answer_id = (SELECT id FROM public.posts WHERE post_type_id = 2 ORDER BY id LIMIT 1)
            WHERE id = (SELECT id FROM public.posts WHERE post_type_id = 2 ORDER BY id LIMIT 1);
            RAISE EXCEPTION 'FAIL: 回答行接受了 accepted_answer_id';
        EXCEPTION WHEN check_violation THEN
            RAISE NOTICE 'PASS: 非问题（回答）行不能设置 accepted_answer_id';
        END;
    END IF;
END $$;
ROLLBACK;

-- 5.2 trg_tag_stats_inc：post_tag 增删后 tag_stats 立即更新
BEGIN;
DO $$
DECLARE
    v_tag_id bigint;
    v_q_id   bigint;
    v_qc     bigint;
    v_pc     bigint;
BEGIN
    SELECT id INTO v_q_id FROM public.posts WHERE post_type_id = 1 ORDER BY id LIMIT 1;
    IF v_q_id IS NULL THEN
        RAISE NOTICE 'SKIP: 没有可测试的问题数据';
        RETURN;
    END IF;

    SELECT COALESCE(max(id), 0) + 100000 INTO v_tag_id FROM public.tags;
    INSERT INTO public.tags (id, tag_name, count) VALUES (v_tag_id, 'b6test-' || v_tag_id::text, 0);

    INSERT INTO public.post_tag (post_id, tag_id) VALUES (v_q_id, v_tag_id);
    SELECT question_count, post_count INTO v_qc, v_pc
    FROM public.tag_stats WHERE tag_id = v_tag_id;
    IF v_qc IS DISTINCT FROM 1 OR v_pc IS DISTINCT FROM 1 THEN
        RAISE EXCEPTION 'FAIL: INSERT post_tag 后 tag_stats 未更新（q=%, p=%）', v_qc, v_pc;
    END IF;

    DELETE FROM public.post_tag WHERE post_id = v_q_id AND tag_id = v_tag_id;
    SELECT question_count, post_count INTO v_qc, v_pc
    FROM public.tag_stats WHERE tag_id = v_tag_id;
    IF v_qc IS DISTINCT FROM 0 OR v_pc IS DISTINCT FROM 0 THEN
        RAISE EXCEPTION 'FAIL: DELETE post_tag 后 tag_stats 未更新（q=%, p=%）', v_qc, v_pc;
    END IF;

    RAISE NOTICE 'PASS: trg_tag_stats_inc 在 post_tag 增删后按标签重算 tag_stats';
END $$;
ROLLBACK;

-- 5.3 fn_orphan_report：可返回检查行，并能统计 votes.post_id 孤儿（若 FK 不允许注入则跳过）
BEGIN;
DO $$
DECLARE
    v_before bigint;
    v_after  bigint;
    v_id     bigint;
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM public.fn_orphan_report()
        WHERE source_table = 'votes' AND source_column = 'post_id'
    ) THEN
        RAISE EXCEPTION 'FAIL: fn_orphan_report 缺少 votes.post_id 检查行';
    END IF;
    IF (SELECT count(*) FROM public.fn_orphan_report()) < 17 THEN
        RAISE EXCEPTION 'FAIL: fn_orphan_report 检查行数不足（预期 17 项）';
    END IF;

    SELECT orphan_rows INTO v_before
    FROM public.fn_orphan_report()
    WHERE source_table = 'votes' AND source_column = 'post_id';

    SELECT COALESCE(max(id), 0) + 1000000 INTO v_id FROM public.votes;
    BEGIN
        INSERT INTO public.votes (id, post_id, vote_type_id, user_id, creation_date)
        VALUES (v_id, -999999, 2, NULL, now());
    EXCEPTION WHEN foreign_key_violation THEN
        RAISE NOTICE 'SKIP: votes.post_id 已被真实 FK 约束，无法注入孤儿；fn_orphan_report 可运行';
        RETURN;
    END;

    SELECT orphan_rows INTO v_after
    FROM public.fn_orphan_report()
    WHERE source_table = 'votes' AND source_column = 'post_id';
    IF v_after <> v_before + 1 THEN
        RAISE EXCEPTION 'FAIL: fn_orphan_report 未统计注入的 votes.post_id 孤儿（before=%, after=%）', v_before, v_after;
    END IF;
    RAISE NOTICE 'PASS: fn_orphan_report 能统计 votes.post_id 孤儿';
END $$;
ROLLBACK;

\echo '== ALL B6 TESTS PASSED =='
SELECT 'ALL B6 TESTS PASSED' AS result;
