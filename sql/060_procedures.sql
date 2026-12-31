-- ============================================================================
-- owner : C（B6 接管，见 docs/planning/b-c-split.md）
-- task  : B6（原 B 的存储过程/函数）
-- file  : sql/060_procedures.sql
-- requires:
--   sql/010_content_schema.sql            (A: posts, comments, tags, ...)
--   sql/020_users_review_schema.sql       (B: users, badges, votes, ...)
--   sql/030_derived_governance_schema.sql (C: tag_stats, tag_cooccurrence,
--                                            user_activity_summary, analysis_job, analysis_result)
-- notes:
--   1. 全部为 SECURITY DEFINER（D-010）；080 只授 EXECUTE，不再给调用者派生表写权限。
--   2. sp_refresh_tag_stats 绝不写生成列 tag_stats.avg_score（D-013）。
--   3. sp_run_analysis 记录 requested_by = session_user；RQ1/RQ2/RQ3 各写一种代表性结果集，
--      payload 的键 = 对应查询的列名；ADHOC 只建任务、不写结果；分析出错时任务记为 failed。
--   4. fn_orphan_report 返回 (source_table, source_column, orphan_rows)；供 ETL / 质检使用。
-- ============================================================================

BEGIN;

-- ----------------------------------------------------------------------------
-- 1) sp_refresh_tag_stats()：全量重算 tag_stats（幂等）
-- ----------------------------------------------------------------------------
CREATE OR REPLACE PROCEDURE public.sp_refresh_tag_stats()
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public, pg_temp
AS $$
BEGIN
    INSERT INTO public.tag_stats
        (tag_id, question_count, answer_count, post_count, score_sum, last_post_date, updated_at)
    SELECT
        t.id,
        count(*) FILTER (WHERE p.post_type_id = 1)::bigint,
        count(*) FILTER (WHERE p.post_type_id = 2)::bigint,
        count(p.id)::bigint,
        COALESCE(sum(p.score), 0)::bigint,
        max(p.creation_date),
        now()
    FROM public.tags AS t
    LEFT JOIN public.post_tag AS pt ON pt.tag_id = t.id
    LEFT JOIN public.posts AS p ON p.id = pt.post_id
    GROUP BY t.id
    ON CONFLICT (tag_id) DO UPDATE
        SET question_count = EXCLUDED.question_count,
            answer_count   = EXCLUDED.answer_count,
            post_count     = EXCLUDED.post_count,
            score_sum      = EXCLUDED.score_sum,
            last_post_date = EXCLUDED.last_post_date,
            updated_at     = EXCLUDED.updated_at;
END;
$$;

COMMENT ON PROCEDURE public.sp_refresh_tag_stats() IS
    '全量重算 tag_stats（B6）：按 tags × post_tag × posts 聚合；幂等；不写生成列 avg_score';

-- ----------------------------------------------------------------------------
-- 2) sp_refresh_tag_cooccurrence()：全量重算标签共现（幂等）
-- ----------------------------------------------------------------------------
CREATE OR REPLACE PROCEDURE public.sp_refresh_tag_cooccurrence()
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public, pg_temp
AS $$
BEGIN
    DELETE FROM public.tag_cooccurrence;

    INSERT INTO public.tag_cooccurrence
        (tag_a_id, tag_b_id, cooccurrence_count, updated_at)
    SELECT a.tag_id, b.tag_id, count(*)::bigint, now()
    FROM public.post_tag AS a
    JOIN public.post_tag AS b
      ON a.post_id = b.post_id
     AND a.tag_id < b.tag_id
    GROUP BY a.tag_id, b.tag_id;
END;
$$;

COMMENT ON PROCEDURE public.sp_refresh_tag_cooccurrence() IS
    '全量重算 tag_cooccurrence（B6）：post_tag 自连接；无序标签对；幂等';

-- ----------------------------------------------------------------------------
-- 3) sp_refresh_user_activity()：全量重算用户活跃汇总（含零活跃用户）
-- ----------------------------------------------------------------------------
CREATE OR REPLACE PROCEDURE public.sp_refresh_user_activity()
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public, pg_temp
AS $$
BEGIN
    WITH post_agg AS (
        SELECT owner_user_id AS user_id,
               count(*) FILTER (WHERE post_type_id = 1)::bigint AS question_count,
               count(*) FILTER (WHERE post_type_id = 2)::bigint AS answer_count,
               max(creation_date) AS last_post_date
        FROM public.posts
        WHERE owner_user_id IS NOT NULL
        GROUP BY owner_user_id
    ),
    comment_agg AS (
        SELECT user_id, count(*)::bigint AS comment_count
        FROM public.comments
        WHERE user_id IS NOT NULL
        GROUP BY user_id
    ),
    vote_agg AS (
        SELECT user_id, count(*)::bigint AS vote_given_count
        FROM public.votes
        WHERE user_id IS NOT NULL
        GROUP BY user_id
    ),
    badge_agg AS (
        SELECT user_id, count(*)::bigint AS badge_count
        FROM public.badges
        WHERE user_id IS NOT NULL
        GROUP BY user_id
    )
    INSERT INTO public.user_activity_summary
        (user_id, question_count, answer_count, comment_count,
         vote_given_count, badge_count, last_post_date, updated_at)
    SELECT
        u.id,
        COALESCE(p.question_count, 0),
        COALESCE(p.answer_count, 0),
        COALESCE(c.comment_count, 0),
        COALESCE(v.vote_given_count, 0),
        COALESCE(b.badge_count, 0),
        p.last_post_date,
        now()
    FROM public.users AS u
    LEFT JOIN post_agg AS p ON p.user_id = u.id
    LEFT JOIN comment_agg AS c ON c.user_id = u.id
    LEFT JOIN vote_agg AS v ON v.user_id = u.id
    LEFT JOIN badge_agg AS b ON b.user_id = u.id
    ON CONFLICT (user_id) DO UPDATE
        SET question_count   = EXCLUDED.question_count,
            answer_count     = EXCLUDED.answer_count,
            comment_count    = EXCLUDED.comment_count,
            vote_given_count = EXCLUDED.vote_given_count,
            badge_count      = EXCLUDED.badge_count,
            last_post_date   = EXCLUDED.last_post_date,
            updated_at       = EXCLUDED.updated_at;
END;
$$;

COMMENT ON PROCEDURE public.sp_refresh_user_activity() IS
    '全量重算 user_activity_summary（B6）：以 users 为左表，含零活跃用户；幂等';

-- ----------------------------------------------------------------------------
-- 4) sp_run_analysis(...)：创建任务 → 执行一种代表性分析 → 写入 analysis_result → 更新状态
--    参数：p_job_name 任务名；p_rq_code RQ1/RQ2/RQ3/ADHOC；
--          p_params 支持 {"top_n": N, "min_count": N}（仅 RQ1 使用）。
--    结果集：RQ1 = 共现对 Top N；RQ2 = 回答数分桶；RQ3 = 按注册年份的平均贡献；ADHOC = 无结果。
-- ----------------------------------------------------------------------------
CREATE OR REPLACE PROCEDURE public.sp_run_analysis(
    p_job_name text,
    p_rq_code text DEFAULT 'ADHOC',
    p_params jsonb DEFAULT '{}'::jsonb
)
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public, pg_temp
AS $$
DECLARE
    v_job_id    bigint;
    v_top_n     integer;
    v_min_count integer;
BEGIN
    INSERT INTO public.analysis_job
        (job_name, rq_code, params, status, requested_by, started_at)
    VALUES
        (p_job_name, p_rq_code, COALESCE(p_params, '{}'::jsonb),
         'running', session_user, now())
    RETURNING id INTO v_job_id;

    BEGIN
        IF p_rq_code = 'RQ1' THEN
            v_top_n     := GREATEST(1, LEAST(COALESCE((p_params ->> 'top_n')::integer, 20), 1000));
            v_min_count := GREATEST(1, COALESCE((p_params ->> 'min_count')::integer, 1));

            INSERT INTO public.analysis_result (job_id, row_no, payload)
            SELECT
                v_job_id,
                (row_number() OVER (ORDER BY c.cooccurrence_count DESC, ta.tag_name, tb.tag_name))::integer,
                jsonb_build_object(
                    'tag_a', ta.tag_name,
                    'tag_b', tb.tag_name,
                    'cooccurrence_count', c.cooccurrence_count
                )
            FROM public.tag_cooccurrence AS c
            JOIN public.tags AS ta ON ta.id = c.tag_a_id
            JOIN public.tags AS tb ON tb.id = c.tag_b_id
            WHERE c.cooccurrence_count >= v_min_count
            ORDER BY c.cooccurrence_count DESC, ta.tag_name, tb.tag_name
            LIMIT v_top_n;

        ELSIF p_rq_code = 'RQ2' THEN
            WITH buckets AS (
                SELECT
                    CASE
                        WHEN answer_count IS NULL OR answer_count = 0 THEN '0'
                        WHEN answer_count BETWEEN 1 AND 2 THEN '1-2'
                        WHEN answer_count BETWEEN 3 AND 5 THEN '3-5'
                        WHEN answer_count BETWEEN 6 AND 10 THEN '6-10'
                        ELSE '11+'
                    END AS answer_bucket,
                    count(*)::bigint AS questions,
                    count(*) FILTER (WHERE accepted_answer_id IS NOT NULL)::bigint AS accepted_questions,
                    round(
                        100.0 * count(*) FILTER (WHERE accepted_answer_id IS NOT NULL)
                        / NULLIF(count(*), 0),
                        2
                    ) AS acceptance_rate_pct,
                    round(avg(score)::numeric, 2) AS avg_score,
                    min(answer_count) AS _min_answer_count
                FROM public.posts
                WHERE post_type_id = 1
                GROUP BY 1
            )
            INSERT INTO public.analysis_result (job_id, row_no, payload)
            SELECT
                v_job_id,
                (row_number() OVER (ORDER BY _min_answer_count NULLS FIRST))::integer,
                to_jsonb(b) - '_min_answer_count'
            FROM buckets AS b;

        ELSIF p_rq_code = 'RQ3' THEN
            INSERT INTO public.analysis_result (job_id, row_no, payload)
            SELECT
                v_job_id,
                (row_number() OVER (ORDER BY t.join_year))::integer,
                to_jsonb(t)
            FROM (
                SELECT
                    date_part('year', u.creation_date AT TIME ZONE 'UTC')::integer AS join_year,
                    count(*)::bigint AS users,
                    round(avg(s.question_count)::numeric, 2) AS avg_questions,
                    round(avg(s.answer_count)::numeric, 2) AS avg_answers,
                    round(avg(s.badge_count)::numeric, 2) AS avg_badges
                FROM public.users AS u
                LEFT JOIN public.user_activity_summary AS s ON s.user_id = u.id
                WHERE u.creation_date IS NOT NULL
                GROUP BY 1
            ) AS t;
        ELSE
            -- ADHOC：只建任务，不写结果；由迁移账号或后续任务补结果
            NULL;
        END IF;

        UPDATE public.analysis_job
        SET status = 'succeeded', finished_at = now()
        WHERE id = v_job_id;

    EXCEPTION WHEN OTHERS THEN
        -- 失败时保留任务记录（status=failed + error_message）；不向外抛异常，调用方查任务状态。
        UPDATE public.analysis_job
        SET status = 'failed', finished_at = now(), error_message = SQLERRM
        WHERE id = v_job_id;
    END;
END;
$$;

COMMENT ON PROCEDURE public.sp_run_analysis(text, text, jsonb) IS
    '执行代表性分析并写入 analysis_result（B6）：RQ1 共现对 TopN / RQ2 回答数分桶 / RQ3 注册年份平均贡献 / ADHOC 只建任务；失败任务保留为 failed';

-- ----------------------------------------------------------------------------
-- 5) fn_orphan_report()：统计核心表中隐含外键的孤儿引用（返回每个检查一行）
-- ----------------------------------------------------------------------------
CREATE OR REPLACE FUNCTION public.fn_orphan_report()
RETURNS TABLE (source_table text, source_column text, orphan_rows bigint)
LANGUAGE sql
SECURITY DEFINER
SET search_path = public, pg_temp
AS $$
    SELECT source_table, source_column, orphan_rows
    FROM (
        SELECT 'posts'::text AS source_table, 'owner_user_id'::text AS source_column,
               count(*)::bigint AS orphan_rows
        FROM public.posts AS p
        LEFT JOIN public.users AS u ON u.id = p.owner_user_id
        WHERE p.owner_user_id IS NOT NULL AND u.id IS NULL
        UNION ALL
        SELECT 'posts', 'last_editor_user_id', count(*)
        FROM public.posts AS p
        LEFT JOIN public.users AS u ON u.id = p.last_editor_user_id
        WHERE p.last_editor_user_id IS NOT NULL AND u.id IS NULL
        UNION ALL
        SELECT 'posts', 'parent_id', count(*)
        FROM public.posts AS p
        LEFT JOIN public.posts AS pp ON pp.id = p.parent_id
        WHERE p.parent_id IS NOT NULL AND pp.id IS NULL
        UNION ALL
        SELECT 'posts', 'accepted_answer_id', count(*)
        FROM public.posts AS p
        LEFT JOIN public.posts AS a ON a.id = p.accepted_answer_id
        WHERE p.accepted_answer_id IS NOT NULL AND a.id IS NULL
        UNION ALL
        SELECT 'comments', 'post_id', count(*)
        FROM public.comments AS c
        LEFT JOIN public.posts AS p ON p.id = c.post_id
        WHERE c.post_id IS NOT NULL AND p.id IS NULL
        UNION ALL
        SELECT 'comments', 'user_id', count(*)
        FROM public.comments AS c
        LEFT JOIN public.users AS u ON u.id = c.user_id
        WHERE c.user_id IS NOT NULL AND u.id IS NULL
        UNION ALL
        SELECT 'post_history', 'post_id', count(*)
        FROM public.post_history AS h
        LEFT JOIN public.posts AS p ON p.id = h.post_id
        WHERE h.post_id IS NOT NULL AND p.id IS NULL
        UNION ALL
        SELECT 'post_history', 'user_id', count(*)
        FROM public.post_history AS h
        LEFT JOIN public.users AS u ON u.id = h.user_id
        WHERE h.user_id IS NOT NULL AND u.id IS NULL
        UNION ALL
        SELECT 'post_links', 'post_id', count(*)
        FROM public.post_links AS l
        LEFT JOIN public.posts AS p ON p.id = l.post_id
        WHERE l.post_id IS NOT NULL AND p.id IS NULL
        UNION ALL
        SELECT 'post_links', 'related_post_id', count(*)
        FROM public.post_links AS l
        LEFT JOIN public.posts AS p ON p.id = l.related_post_id
        WHERE l.related_post_id IS NOT NULL AND p.id IS NULL
        UNION ALL
        SELECT 'post_tag', 'post_id', count(*)
        FROM public.post_tag AS pt
        LEFT JOIN public.posts AS p ON p.id = pt.post_id
        WHERE p.id IS NULL
        UNION ALL
        SELECT 'post_tag', 'tag_id', count(*)
        FROM public.post_tag AS pt
        LEFT JOIN public.tags AS t ON t.id = pt.tag_id
        WHERE t.id IS NULL
        UNION ALL
        SELECT 'tags', 'excerpt_post_id', count(*)
        FROM public.tags AS t
        LEFT JOIN public.posts AS p ON p.id = t.excerpt_post_id
        WHERE t.excerpt_post_id IS NOT NULL AND p.id IS NULL
        UNION ALL
        SELECT 'tags', 'wiki_post_id', count(*)
        FROM public.tags AS t
        LEFT JOIN public.posts AS p ON p.id = t.wiki_post_id
        WHERE t.wiki_post_id IS NOT NULL AND p.id IS NULL
        UNION ALL
        SELECT 'badges', 'user_id', count(*)
        FROM public.badges AS b
        LEFT JOIN public.users AS u ON u.id = b.user_id
        WHERE b.user_id IS NOT NULL AND u.id IS NULL
        UNION ALL
        SELECT 'votes', 'post_id', count(*)
        FROM public.votes AS v
        LEFT JOIN public.posts AS p ON p.id = v.post_id
        WHERE v.post_id IS NOT NULL AND p.id IS NULL
        UNION ALL
        SELECT 'votes', 'user_id', count(*)
        FROM public.votes AS v
        LEFT JOIN public.users AS u ON u.id = v.user_id
        WHERE v.user_id IS NOT NULL AND u.id IS NULL
    ) AS checks
    ORDER BY orphan_rows DESC, source_table, source_column;
$$;

COMMENT ON FUNCTION public.fn_orphan_report() IS
    '孤儿引用报告（B6）：按隐含外键统计核心表的孤儿行数，返回 source_table/source_column/orphan_rows；供 ETL 与质检使用';

-- 默认 PUBLIC 有函数/过程 EXECUTE 权限；先收回，再由 080 按角色授权。
REVOKE ALL ON PROCEDURE public.sp_refresh_tag_stats() FROM PUBLIC;
REVOKE ALL ON PROCEDURE public.sp_refresh_tag_cooccurrence() FROM PUBLIC;
REVOKE ALL ON PROCEDURE public.sp_refresh_user_activity() FROM PUBLIC;
REVOKE ALL ON PROCEDURE public.sp_run_analysis(text, text, jsonb) FROM PUBLIC;
REVOKE ALL ON FUNCTION public.fn_orphan_report() FROM PUBLIC;

COMMIT;
