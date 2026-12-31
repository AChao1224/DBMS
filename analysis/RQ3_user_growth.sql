-- ============================================================================
-- owner : C
-- task  : C3
-- file  : analysis/RQ3_user_growth.sql
-- RQ3   : 用户成长与社区参与
-- requires:
--   sql/030_derived_governance_schema.sql（user_activity_summary）
--   sql/080_security.sql（v_users_public）
--   已执行 sp_refresh_user_activity()
-- run as:
--   analyst_ro（或数据库所有者）；psql -d <db> -f analysis/RQ3_user_growth.sql
-- notes:
--   * 使用 v_users_public 而非 users，确保分析角色看不到个人敏感字段
--   * “发帖” = 问题 + 回答；评论、投票、徽章分别计入汇总表
-- ============================================================================

-- Q3.1 按注册年份看用户平均贡献
SELECT
    date_part('year', u.creation_date AT TIME ZONE 'UTC')::int AS join_year,
    count(*) AS users,
    round(avg(s.question_count)::numeric, 2) AS avg_questions,
    round(avg(s.answer_count)::numeric, 2) AS avg_answers,
    round(avg(s.badge_count)::numeric, 2) AS avg_badges
FROM v_users_public u
LEFT JOIN user_activity_summary s ON s.user_id = u.id
WHERE u.creation_date IS NOT NULL
GROUP BY 1
ORDER BY 1;

-- Q3.2 声望分段与平均贡献
SELECT
    CASE
        WHEN u.reputation < 100 THEN '<100'
        WHEN u.reputation BETWEEN 100 AND 999 THEN '100-999'
        WHEN u.reputation BETWEEN 1000 AND 4999 THEN '1k-5k'
        WHEN u.reputation BETWEEN 5000 AND 19999 THEN '5k-20k'
        ELSE '20k+'
    END AS reputation_bucket,
    count(*) AS users,
    round(avg(s.question_count)::numeric, 2) AS avg_questions,
    round(avg(s.answer_count)::numeric, 2) AS avg_answers,
    round(avg(s.badge_count)::numeric, 2) AS avg_badges
FROM v_users_public u
LEFT JOIN user_activity_summary s ON s.user_id = u.id
GROUP BY 1
ORDER BY min(u.reputation);

-- Q3.3 徽章数量分段与平均发帖（仅统计至少发过一帖的用户）
SELECT
    CASE
        WHEN s.badge_count = 0 THEN '0'
        WHEN s.badge_count BETWEEN 1 AND 2 THEN '1-2'
        WHEN s.badge_count BETWEEN 3 AND 9 THEN '3-9'
        ELSE '10+'
    END AS badge_bucket,
    count(*) AS users,
    round(avg(s.question_count + s.answer_count)::numeric, 2) AS avg_posts,
    round(avg(s.answer_count)::numeric, 2) AS avg_answers
FROM user_activity_summary s
WHERE s.question_count + s.answer_count > 0
GROUP BY 1
ORDER BY min(s.badge_count);

-- Q3.4 高贡献用户样例（按回答数、问题数、声望排序，仅展示公开字段）
SELECT
    u.id,
    u.display_name,
    u.reputation,
    s.question_count,
    s.answer_count,
    s.comment_count,
    s.vote_given_count,
    s.badge_count
FROM v_users_public u
JOIN user_activity_summary s ON s.user_id = u.id
WHERE s.question_count + s.answer_count > 0
ORDER BY s.answer_count DESC, s.question_count DESC, u.reputation DESC
LIMIT 20;
