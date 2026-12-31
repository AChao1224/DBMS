-- ============================================================================
-- owner : B
-- task  : B4（约束/对象核对）
-- file  : tests/verify_constraints.sql
-- data  : bioacoustics.stackexchange.com / 2026-03-31 社区镜像
-- notes:
--   1. 检查 B3/B4 的 PK/FK/UK/CHECK 与 votes.post_id 的 NOT VALID 外键。
--   2. 242 个 votes.post_id 历史孤儿按 D-018 保留；不要求 convalidated=true。
--   3. 不修改数据；只读检查。
-- ============================================================================

DO $$
BEGIN
    -- B3 表与约束
    IF to_regclass('public.users') IS NULL
       OR to_regclass('public.badges') IS NULL
       OR to_regclass('public.votes') IS NULL
       OR to_regclass('public.vote_types') IS NULL
       OR to_regclass('public.close_reason_types') IS NULL THEN
        RAISE EXCEPTION 'B3 tables missing';
    END IF;

    IF NOT EXISTS (SELECT 1 FROM pg_constraint
                   WHERE conname = 'uq_users_account_id'
                     AND conrelid = 'public.users'::regclass) THEN
        RAISE EXCEPTION 'uq_users_account_id missing';
    END IF;

    IF NOT EXISTS (SELECT 1 FROM pg_constraint
                   WHERE conname = 'fk_badges_user'
                     AND conrelid = 'public.badges'::regclass) THEN
        RAISE EXCEPTION 'fk_badges_user missing';
    END IF;

    IF NOT EXISTS (SELECT 1 FROM pg_constraint
                   WHERE conname = 'fk_votes_user'
                     AND conrelid = 'public.votes'::regclass) THEN
        RAISE EXCEPTION 'fk_votes_user missing';
    END IF;

    IF NOT EXISTS (SELECT 1 FROM pg_constraint
                   WHERE conname = 'fk_votes_vote_type'
                     AND conrelid = 'public.votes'::regclass) THEN
        RAISE EXCEPTION 'fk_votes_vote_type missing';
    END IF;

    IF NOT EXISTS (SELECT 1 FROM pg_constraint
                   WHERE conname = 'chk_badges_class'
                     AND conrelid = 'public.badges'::regclass) THEN
        RAISE EXCEPTION 'chk_badges_class missing';
    END IF;

    IF NOT EXISTS (SELECT 1 FROM pg_constraint
                   WHERE conname = 'chk_votes_bounty_amount'
                     AND conrelid = 'public.votes'::regclass) THEN
        RAISE EXCEPTION 'chk_votes_bounty_amount missing';
    END IF;

    -- A 的 posts 自引用外键应存在且可延迟
    IF NOT EXISTS (SELECT 1 FROM pg_constraint
                   WHERE conname = 'fk_posts_parent'
                     AND conrelid = 'public.posts'::regclass
                     AND condeferrable) THEN
        RAISE EXCEPTION 'fk_posts_parent missing or not deferrable';
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_constraint
                   WHERE conname = 'fk_posts_accepted_answer'
                     AND conrelid = 'public.posts'::regclass
                     AND condeferrable) THEN
        RAISE EXCEPTION 'fk_posts_accepted_answer missing or not deferrable';
    END IF;

    -- votes.post_id：保留 242 个历史孤儿，NOT VALID
    IF NOT EXISTS (SELECT 1 FROM pg_constraint
                   WHERE conname = 'fk_votes_post'
                     AND conrelid = 'public.votes'::regclass) THEN
        RAISE EXCEPTION 'fk_votes_post missing';
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_constraint
                   WHERE conname = 'fk_votes_post'
                     AND conrelid = 'public.votes'::regclass
                     AND NOT convalidated) THEN
        RAISE EXCEPTION 'fk_votes_post should be NOT VALID';
    END IF;

    -- 触发器
    IF NOT EXISTS (SELECT 1 FROM pg_trigger
                   WHERE tgname = 'trg_accept_answer_check'
                     AND tgrelid = 'public.posts'::regclass
                     AND NOT tgisinternal) THEN
        RAISE EXCEPTION 'trg_accept_answer_check missing';
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_trigger
                   WHERE tgname = 'trg_tag_stats_inc'
                     AND tgrelid = 'public.post_tag'::regclass
                     AND NOT tgisinternal) THEN
        RAISE EXCEPTION 'trg_tag_stats_inc missing';
    END IF;

    -- 数据侧约束：account_id 唯一、badges.user_id / votes.user_id 无孤儿
    IF (SELECT count(*) FROM public.users) <>
       (SELECT count(DISTINCT account_id) FROM public.users) THEN
        RAISE EXCEPTION 'users.account_id not unique';
    END IF;
    IF (SELECT count(*) FROM public.badges b
        LEFT JOIN public.users u ON u.id = b.user_id
        WHERE u.id IS NULL) <> 0 THEN
        RAISE EXCEPTION 'badges.user_id orphans';
    END IF;
    IF (SELECT count(*) FROM public.votes v
        LEFT JOIN public.users u ON u.id = v.user_id
        WHERE v.user_id IS NOT NULL AND u.id IS NULL) <> 0 THEN
        RAISE EXCEPTION 'votes.user_id orphans';
    END IF;
    IF (SELECT count(*) FROM public.votes v
        LEFT JOIN public.posts p ON p.id = v.post_id
        WHERE p.id IS NULL) <> 242 THEN
        RAISE EXCEPTION 'expected 242 votes.post_id historical orphans';
    END IF;

    RAISE NOTICE 'ALL CONSTRAINT CHECKS PASSED';
END $$;
