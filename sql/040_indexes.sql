-- ============================================================================
-- owner : B
-- task  : B5（索引）
-- file  : sql/040_indexes.sql
-- requires: 005/010/020/015/030
-- notes:
--   1. 查询驱动 + 外键覆盖；不重复 C 的 030 局部索引（D-009）。
--   2. 不建 GIN/全文/部分索引；当前数据量小，性能对比见 docs/performance.md。
--   3. 真实数据：Posts 1,859 / Votes 11,069；索引收益有限，本文件同时为
--      B2 建议的 FK 覆盖补索引。
--   4. 幂等：CREATE INDEX IF NOT EXISTS。
-- ============================================================================

BEGIN;

-- 帖子：问题时间线、回答列表、作者/编辑者、活跃度、采纳答案
CREATE INDEX IF NOT EXISTS idx_posts_type_created
    ON public.posts (post_type_id, creation_date);
CREATE INDEX IF NOT EXISTS idx_posts_parent
    ON public.posts (parent_id);
CREATE INDEX IF NOT EXISTS idx_posts_owner
    ON public.posts (owner_user_id);
CREATE INDEX IF NOT EXISTS idx_posts_last_editor
    ON public.posts (last_editor_user_id);
CREATE INDEX IF NOT EXISTS idx_posts_last_activity
    ON public.posts (last_activity_date);
CREATE INDEX IF NOT EXISTS idx_posts_accepted_answer
    ON public.posts (accepted_answer_id);

-- 评论：帖子评论列表、用户评论
CREATE INDEX IF NOT EXISTS idx_comments_post
    ON public.comments (post_id);
CREATE INDEX IF NOT EXISTS idx_comments_user
    ON public.comments (user_id);

-- 修订：帖子时间线、用户编辑贡献
CREATE INDEX IF NOT EXISTS idx_post_history_post_created
    ON public.post_history (post_id, creation_date);
CREATE INDEX IF NOT EXISTS idx_post_history_user
    ON public.post_history (user_id);

-- 链接：两端帖子、类型（低选择性，保留用于 FK 覆盖）
CREATE INDEX IF NOT EXISTS idx_post_links_post
    ON public.post_links (post_id);
CREATE INDEX IF NOT EXISTS idx_post_links_related
    ON public.post_links (related_post_id);
CREATE INDEX IF NOT EXISTS idx_post_links_type
    ON public.post_links (link_type_id);

-- 标签：反查帖子；Tags 的 excerpt/wiki 外键覆盖
CREATE INDEX IF NOT EXISTS idx_post_tag_tag_post
    ON public.post_tag (tag_id, post_id);
CREATE INDEX IF NOT EXISTS idx_tags_excerpt_post
    ON public.tags (excerpt_post_id);
CREATE INDEX IF NOT EXISTS idx_tags_wiki_post
    ON public.tags (wiki_post_id);

-- 投票：帖子投票统计、用户投票时间线
CREATE INDEX IF NOT EXISTS idx_votes_post_type
    ON public.votes (post_id, vote_type_id);
CREATE INDEX IF NOT EXISTS idx_votes_user_created
    ON public.votes (user_id, creation_date);

-- 徽章：用户徽章
CREATE INDEX IF NOT EXISTS idx_badges_user
    ON public.badges (user_id);

ANALYZE public.posts;
ANALYZE public.comments;
ANALYZE public.post_history;
ANALYZE public.post_links;
ANALYZE public.post_tag;
ANALYZE public.tags;
ANALYZE public.votes;
ANALYZE public.badges;

COMMIT;
