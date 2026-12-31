-- ============================================================================
-- owner : C
-- task  : C3
-- file  : analysis/RQ2_answer_quality.sql
-- RQ2   : 回答质量与采纳行为
-- requires:
--   sql/010_content_schema.sql 的 posts / votes
-- run as:
--   analyst_ro（或数据库所有者）；psql -d <db> -f analysis/RQ2_answer_quality.sql
-- notes:
--   * VoteTypeId：2 = UpMod（赞成），3 = DownMod（反对）；与官方 VoteTypes 对齐
--   * 采纳状态以 posts.accepted_answer_id 为准，不依赖 Votes 中的 AcceptedByOriginator
--   * 评审建议 RQ2 可改由 B 负责；本文件可直接移交，无需改动
-- ============================================================================

-- Q2.1 问题回答数分桶：采纳率与平均得分
SELECT
    CASE
        WHEN answer_count IS NULL OR answer_count = 0 THEN '0'
        WHEN answer_count BETWEEN 1 AND 2 THEN '1-2'
        WHEN answer_count BETWEEN 3 AND 5 THEN '3-5'
        WHEN answer_count BETWEEN 6 AND 10 THEN '6-10'
        ELSE '11+'
    END AS answer_bucket,
    count(*) AS questions,
    count(*) FILTER (WHERE accepted_answer_id IS NOT NULL) AS accepted_questions,
    round(100.0 * count(*) FILTER (WHERE accepted_answer_id IS NOT NULL)
          / NULLIF(count(*), 0), 2) AS acceptance_rate_pct,
    round(avg(score)::numeric, 2) AS avg_score
FROM posts
WHERE post_type_id = 1
GROUP BY 1
ORDER BY min(answer_count) NULLS FIRST;

-- Q2.2 被采纳回答与非采纳回答的得分 / 赞成 / 反对对比
WITH answer_votes AS (
    SELECT
        a.id,
        a.parent_id,
        a.score,
        (q.accepted_answer_id IS NOT NULL AND a.id = q.accepted_answer_id) AS is_accepted,
        count(v.id) FILTER (WHERE v.vote_type_id = 2) AS upvotes,
        count(v.id) FILTER (WHERE v.vote_type_id = 3) AS downvotes
    FROM posts a
    JOIN posts q ON q.id = a.parent_id AND q.post_type_id = 1
    LEFT JOIN votes v ON v.post_id = a.id
    WHERE a.post_type_id = 2
    GROUP BY a.id, a.parent_id, a.score, q.accepted_answer_id
)
SELECT
    is_accepted,
    count(*) AS answers,
    round(avg(score)::numeric, 2) AS avg_score,
    round(avg(upvotes)::numeric, 2) AS avg_upvotes,
    round(avg(downvotes)::numeric, 2) AS avg_downvotes
FROM answer_votes
GROUP BY is_accepted
ORDER BY is_accepted;

-- Q2.3 在已采纳的问题中，被采纳回答是否为最高分（并列第一均算最高分）
WITH accepted AS (
    SELECT q.id AS question_id, q.accepted_answer_id
    FROM posts q
    WHERE q.post_type_id = 1
      AND q.accepted_answer_id IS NOT NULL
),
ranked AS (
    SELECT
        a.id,
        a.parent_id,
        a.score,
        (a.id = accepted.accepted_answer_id) AS is_accepted,
        rank() OVER (PARTITION BY a.parent_id ORDER BY a.score DESC) AS score_rank
    FROM posts a
    JOIN accepted ON accepted.question_id = a.parent_id
    WHERE a.post_type_id = 2
)
SELECT
    (score_rank = 1) AS accepted_is_top_scored,
    count(*) AS accepted_answers
FROM ranked
WHERE is_accepted
GROUP BY 1
ORDER BY 1 DESC;
