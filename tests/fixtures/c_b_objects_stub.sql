-- ============================================================================
-- 仅用于 C 分支本地联调的 B 侧对象占位（视图 + 过程/函数）
-- 不是 B 的交付物：合并前以 B 的 050/060/070 正式脚本为准。
-- 依赖：已执行 tests/fixtures/c_base_stub.sql 与 sql/030_derived_governance_schema.sql
-- 运行方式（专用测试库 sedb_test）：
--   psql -d sedb_test -v ON_ERROR_STOP=1 -f tests/fixtures/c_b_objects_stub.sql
-- ============================================================================

-- ---------------------------------------------------------------------------
-- B 的 4 个查询视图（占位：保持与总体方案约定的对象名一致）
-- ---------------------------------------------------------------------------
CREATE OR REPLACE VIEW v_question_detail AS
SELECT
    p.id AS question_id,
    p.title,
    p.score,
    p.view_count,
    p.answer_count,
    p.accepted_answer_id,
    p.owner_user_id,
    u.display_name AS owner_display_name,
    p.creation_date
FROM posts p
LEFT JOIN users u ON u.id = p.owner_user_id
WHERE p.post_type_id = 1;

CREATE OR REPLACE VIEW v_tag_usage AS
SELECT
    t.id AS tag_id,
    t.tag_name,
    COALESCE(s.question_count, 0) AS question_count,
    COALESCE(s.answer_count, 0) AS answer_count,
    COALESCE(s.post_count, 0) AS post_count,
    s.avg_score
FROM tags t
LEFT JOIN tag_stats s ON s.tag_id = t.id;

CREATE OR REPLACE VIEW v_user_activity AS
SELECT
    u.id AS user_id,
    u.display_name,
    u.reputation,
    COALESCE(s.question_count, 0) AS question_count,
    COALESCE(s.answer_count, 0) AS answer_count,
    COALESCE(s.comment_count, 0) AS comment_count,
    COALESCE(s.vote_given_count, 0) AS vote_given_count,
    COALESCE(s.badge_count, 0) AS badge_count
FROM users u
LEFT JOIN user_activity_summary s ON s.user_id = u.id;

CREATE OR REPLACE VIEW v_import_qc AS
SELECT
    b.id,
    b.batch_name,
    b.site,
    b.dump_release,
    b.status,
    b.rows_read,
    b.rows_loaded,
    b.rows_rejected,
    b.started_at,
    b.finished_at,
    round(100.0 * b.rows_rejected / NULLIF(b.rows_read, 0), 2) AS rejected_pct
FROM import_batch b;

-- ---------------------------------------------------------------------------
-- B 的过程/函数占位（SECURITY DEFINER，与 080_security.sql 的接口约定一致）
-- ---------------------------------------------------------------------------
CREATE OR REPLACE PROCEDURE sp_refresh_tag_stats()
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public, pg_temp
AS $$
BEGIN
    INSERT INTO tag_stats (tag_id, question_count, answer_count, post_count,
                           score_sum, last_post_date, updated_at)
    SELECT
        t.id,
        count(*) FILTER (WHERE p.post_type_id = 1),
        count(*) FILTER (WHERE p.post_type_id = 2),
        count(p.id),
        COALESCE(sum(p.score), 0)::bigint,
        max(p.creation_date),
        now()
    FROM tags t
    LEFT JOIN post_tag pt ON pt.tag_id = t.id
    LEFT JOIN posts p ON p.id = pt.post_id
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

CREATE OR REPLACE PROCEDURE sp_refresh_tag_cooccurrence()
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public, pg_temp
AS $$
BEGIN
    DELETE FROM tag_cooccurrence;

    INSERT INTO tag_cooccurrence (tag_a_id, tag_b_id, cooccurrence_count, updated_at)
    SELECT a.tag_id, b.tag_id, count(*), now()
    FROM post_tag a
    JOIN post_tag b ON a.post_id = b.post_id AND a.tag_id < b.tag_id
    GROUP BY a.tag_id, b.tag_id;
END;
$$;

CREATE OR REPLACE PROCEDURE sp_refresh_user_activity()
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public, pg_temp
AS $$
BEGIN
    WITH post_agg AS (
        SELECT owner_user_id AS user_id,
               count(*) FILTER (WHERE post_type_id = 1) AS question_count,
               count(*) FILTER (WHERE post_type_id = 2) AS answer_count,
               max(creation_date) AS last_post_date
        FROM posts
        WHERE owner_user_id IS NOT NULL
        GROUP BY owner_user_id
    ),
    comment_agg AS (
        SELECT user_id, count(*) AS comment_count FROM comments GROUP BY user_id
    ),
    vote_agg AS (
        SELECT user_id, count(*) AS vote_given_count FROM votes GROUP BY user_id
    ),
    badge_agg AS (
        SELECT user_id, count(*) AS badge_count FROM badges GROUP BY user_id
    )
    INSERT INTO user_activity_summary (user_id, question_count, answer_count, comment_count,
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
    FROM users u
    LEFT JOIN post_agg p ON p.user_id = u.id
    LEFT JOIN comment_agg c ON c.user_id = u.id
    LEFT JOIN vote_agg v ON v.user_id = u.id
    LEFT JOIN badge_agg b ON b.user_id = u.id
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

CREATE OR REPLACE PROCEDURE sp_run_analysis(
    p_job_name text,
    p_rq_code text DEFAULT 'ADHOC',
    p_params jsonb DEFAULT '{}'::jsonb
)
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public, pg_temp
AS $$
BEGIN
    INSERT INTO analysis_job (job_name, rq_code, params, requested_by)
    VALUES (p_job_name, p_rq_code, p_params, session_user);
END;
$$;

CREATE OR REPLACE FUNCTION fn_orphan_report()
RETURNS bigint
LANGUAGE sql
SECURITY DEFINER
SET search_path = public, pg_temp
AS $$
    SELECT count(*)
    FROM post_tag pt
    LEFT JOIN posts p ON p.id = pt.post_id
    LEFT JOIN tags t ON t.id = pt.tag_id
    WHERE p.id IS NULL OR t.id IS NULL;
$$;
