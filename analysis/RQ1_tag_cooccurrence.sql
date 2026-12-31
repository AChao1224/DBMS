-- ============================================================================
-- owner : C
-- task  : C3
-- file  : analysis/RQ1_tag_cooccurrence.sql
-- RQ1   : 技术主题演化与标签共现
-- requires:
--   sql/030_derived_governance_schema.sql
--   已执行 sp_refresh_tag_stats() 与 sp_refresh_tag_cooccurrence()
-- run as:
--   analyst_ro（或数据库所有者）；psql -d <db> -f analysis/RQ1_tag_cooccurrence.sql
-- notes:
--   * 共现表按无序标签对存储（tag_a_id < tag_b_id），次数 = 同时带两标签的帖子数
--   * 阈值 2 仅为展示口径，可按分析任务参数调整
--   * 评审建议 RQ1 可改由 A 负责；本文件可直接移交，C 的派生层无需改动
-- ============================================================================

-- Q1.1 标签热度 Top 20（按带该标签的帖子数）
SELECT
    t.tag_name,
    s.post_count,
    s.question_count,
    s.answer_count,
    s.avg_score,
    s.last_post_date
FROM tag_stats s
JOIN tags t ON t.id = s.tag_id
ORDER BY s.post_count DESC, t.tag_name
LIMIT 20;

-- Q1.2 共现对 Top 30（共同出现至少 2 次）
SELECT
    ta.tag_name AS tag_a,
    tb.tag_name AS tag_b,
    c.cooccurrence_count
FROM tag_cooccurrence c
JOIN tags ta ON ta.id = c.tag_a_id
JOIN tags tb ON tb.id = c.tag_b_id
WHERE c.cooccurrence_count >= 2
ORDER BY c.cooccurrence_count DESC, tag_a, tag_b
LIMIT 30;

-- Q1.3 热度 Top 10 标签的年度问题数（主题演化）
WITH top_tags AS (
    SELECT tag_id
    FROM tag_stats
    ORDER BY question_count DESC, tag_id
    LIMIT 10
)
SELECT
    t.tag_name,
    date_trunc('year', p.creation_date AT TIME ZONE 'UTC')::date AS year,
    count(*) AS question_count
FROM post_tag pt
JOIN posts p ON p.id = pt.post_id AND p.post_type_id = 1
JOIN tags t ON t.id = pt.tag_id
JOIN top_tags tt ON tt.tag_id = pt.tag_id
GROUP BY t.tag_name, year
ORDER BY t.tag_name, year;
