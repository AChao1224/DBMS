-- ============================================================================
-- owner : B
-- task  : B4（导入后补 votes.post_id 外键）
-- file  : sql/025_votes_post_fk_not_valid.sql
-- requires: sql/020_users_review_schema.sql + votes 已导入
-- notes:
--   1. 真实 Votes.xml 有 242 行（2.2%）先于已删帖，直接建严格 FK 会失败。
--      按 D-018 的默认策略：保留全部投票，导入后建 NOT VALID 外键；
--      新写入的 votes 仍会被 FK 检查，历史 242 个孤儿由 fn_orphan_report 报告。
--   2. 本文件必须在投票数据导入后执行；ETL 在装载末尾调用。
--   3. 若小组决定隔离 242 行，则改为先清理/隔离再建严格 FK（另开决策）。
--   4. 可重复执行。
-- ============================================================================

BEGIN;

DO $$
BEGIN
    IF to_regclass('public.votes') IS NULL THEN
        RAISE EXCEPTION
            '025_votes_post_fk_not_valid.sql: votes 不存在；请先执行 020';
    END IF;

    IF NOT EXISTS (
        SELECT 1
        FROM pg_constraint
        WHERE conname = 'fk_votes_post'
          AND conrelid = 'public.votes'::regclass
    ) THEN
        ALTER TABLE public.votes
            ADD CONSTRAINT fk_votes_post
            FOREIGN KEY (post_id) REFERENCES public.posts (id)
            NOT VALID;
    END IF;
END $$;

COMMENT ON CONSTRAINT fk_votes_post ON public.votes IS
    'votes.post_id -> posts.id；NOT VALID：真实数据有 242 个历史孤儿（D-018）';

COMMIT;
