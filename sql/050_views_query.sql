-- ============================================================================
-- owner : C（B6 接管，见 docs/planning/b-c-split.md）
-- task  : B6（原 B 的查询视图）
-- file  : sql/050_views_query.sql
-- requires:
--   sql/010_content_schema.sql            (A: posts, comments, tags, ...)
--   sql/020_users_review_schema.sql       (B: users, badges, votes, ...)
--   sql/030_derived_governance_schema.sql (C: tag_stats, user_activity_summary, import_batch, ...)
-- notes:
--   1. 4 个查询视图，名称与列按 B6 约定；授权在 080（analyst_ro / web_ro）。
--   2. 不暴露 users 敏感列：v_user_activity 只用公开字段 id/display_name/reputation/creation_date；
--      v_question_detail 只取 users.display_name；v_import_qc 不包含 note / source_file 等可能含路径的列。
--   3. 视图定义依赖 A 的 010 列名（posts.answer_count / view_count / comment_count /
--      accepted_answer_id / owner_user_id 等）与 B2 的真实 users 字段；若 A 的 010 列名不同，需按
--      docs/decisions.md 的同步流程更新本文件。
--   4. A 的 010 按真实 XML 不建 posts.favorite_count，因此本视图不选该列。
-- ============================================================================

BEGIN;

-- ----------------------------------------------------------------------------
-- 1) v_question_detail：问题 + 提问者公开显示名 + 采纳答案摘要
-- ----------------------------------------------------------------------------
CREATE OR REPLACE VIEW public.v_question_detail AS
SELECT
    q.id                         AS question_id,
    q.title,
    q.score,
    q.view_count,
    q.answer_count,
    q.comment_count,
    q.accepted_answer_id,
    q.owner_user_id,
    COALESCE(u.display_name, q.owner_display_name) AS owner_display_name,
    q.creation_date,
    q.last_activity_date,
    a.score                      AS accepted_answer_score,
    a.creation_date              AS accepted_answer_creation_date
FROM public.posts AS q
LEFT JOIN public.users AS u ON u.id = q.owner_user_id
LEFT JOIN public.posts AS a ON a.id = q.accepted_answer_id
WHERE q.post_type_id = 1;

COMMENT ON VIEW public.v_question_detail IS
    '问题详情视图（B6）：问题、提问者公开显示名与采纳答案摘要（不暴露用户敏感列）；优先当前 users.display_name，缺失时回退 posts.owner_display_name 历史快照';

-- ----------------------------------------------------------------------------
-- 2) v_tag_usage：标签 + 源计数 + 派生统计（RQ1）
-- ----------------------------------------------------------------------------
CREATE OR REPLACE VIEW public.v_tag_usage AS
SELECT
    t.id                         AS tag_id,
    t.tag_name,
    t.count                      AS source_count,
    COALESCE(s.post_count, 0)    AS post_count,
    COALESCE(s.question_count, 0) AS question_count,
    COALESCE(s.answer_count, 0)  AS answer_count,
    s.score_sum,
    s.avg_score,
    s.last_post_date,
    s.updated_at
FROM public.tags AS t
LEFT JOIN public.tag_stats AS s ON s.tag_id = t.id;

COMMENT ON VIEW public.v_tag_usage IS
    '标签使用视图（B6）：Tags.Count 源计数 + tag_stats 派生统计（未刷新时计数为 0）';

-- ----------------------------------------------------------------------------
-- 3) v_user_activity：公开用户字段 + 活跃汇总（RQ3；不含个人资料敏感列）
-- ----------------------------------------------------------------------------
CREATE OR REPLACE VIEW public.v_user_activity AS
SELECT
    u.id                         AS user_id,
    u.display_name,
    u.reputation,
    u.creation_date              AS member_since,
    COALESCE(s.question_count, 0) AS question_count,
    COALESCE(s.answer_count, 0)   AS answer_count,
    COALESCE(s.comment_count, 0)  AS comment_count,
    COALESCE(s.vote_given_count, 0) AS vote_given_count,
    COALESCE(s.badge_count, 0)    AS badge_count,
    s.last_post_date,
    s.updated_at
FROM public.users AS u
LEFT JOIN public.user_activity_summary AS s ON s.user_id = u.id;

COMMENT ON VIEW public.v_user_activity IS
    '用户活动视图（B6）：公开用户字段（id/display_name/reputation/creation_date）与活跃汇总；不含 about_me、location、website_url、last_access_date、account_id';

-- ----------------------------------------------------------------------------
-- 4) v_import_qc：导入批次质检（不暴露 note / source_file 等可能含路径或细节的列）
-- ----------------------------------------------------------------------------
CREATE OR REPLACE VIEW public.v_import_qc AS
SELECT
    b.id                         AS batch_id,
    b.batch_name,
    b.site,
    b.dump_release,
    b.status,
    b.rows_read,
    b.rows_loaded,
    b.rows_rejected,
    CASE
        WHEN b.rows_read > 0
        THEN round(100.0 * b.rows_rejected / b.rows_read, 2)
        ELSE NULL
    END                          AS rejected_pct,
    b.started_at,
    b.finished_at
FROM public.import_batch AS b;

COMMENT ON VIEW public.v_import_qc IS
    '导入质检视图（B6）：批次行数、拒收率与起止时间（隐藏 note/source_file）';

-- 默认不对 PUBLIC 开放；080 会按角色授权（analyst_ro / web_ro）
REVOKE ALL ON public.v_question_detail, public.v_tag_usage,
               public.v_user_activity, public.v_import_qc FROM PUBLIC;

COMMIT;
