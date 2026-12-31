-- ============================================================================
-- owner : A
-- task  : A6 (cross-domain FK integration)
-- file  : sql/015_content_user_fks.sql
-- requires: sql/010_content_schema.sql, sql/020_users_review_schema.sql
-- notes:
--   1. 010 先建内容表，020 才能建 users；B 的 votes 又引用 010 的 posts，
--      所以两个领域不能在 010 / 020 内互相满足全部跨域外键。
--      run_all.sql 的集成顺序应为：
--      005 -> 010 -> 020 -> 015 -> 030 -> 040 -> 050 -> 060 -> 070 -> 080。
--   2. 本文件补 4 个内容表 -> users 的外键；不修改 users，也不改 B 的表。
--   3. 本文件必须在 020 之后执行；若 users 尚不存在会显式报错，不静默跳过。
--   4. 可重复执行（约束存在则跳过）。外键采用默认 NO ACTION，不级联删除。
-- ============================================================================

BEGIN;

DO $$
BEGIN
    IF to_regclass('users') IS NULL THEN
        RAISE EXCEPTION
            '015_content_user_fks.sql: users 不存在；请先执行 B 的 020_users_review_schema.sql';
    END IF;
END $$;

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conname = 'fk_posts_owner_user'
          AND conrelid = 'posts'::regclass
    ) THEN
        ALTER TABLE posts
            ADD CONSTRAINT fk_posts_owner_user FOREIGN KEY (owner_user_id)
            REFERENCES users (id);
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conname = 'fk_posts_last_editor_user'
          AND conrelid = 'posts'::regclass
    ) THEN
        ALTER TABLE posts
            ADD CONSTRAINT fk_posts_last_editor_user FOREIGN KEY (last_editor_user_id)
            REFERENCES users (id);
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conname = 'fk_comments_user'
          AND conrelid = 'comments'::regclass
    ) THEN
        ALTER TABLE comments
            ADD CONSTRAINT fk_comments_user FOREIGN KEY (user_id)
            REFERENCES users (id);
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conname = 'fk_post_history_user'
          AND conrelid = 'post_history'::regclass
    ) THEN
        ALTER TABLE post_history
            ADD CONSTRAINT fk_post_history_user FOREIGN KEY (user_id)
            REFERENCES users (id);
    END IF;
END $$;

COMMENT ON CONSTRAINT fk_posts_owner_user ON posts IS
    '作者 -> users.id（角色 1）；-1 为哨兵用户，必须由 users 数据提供';
COMMENT ON CONSTRAINT fk_posts_last_editor_user ON posts IS
    '最后编辑者 -> users.id（角色 2，与作者不同）';
COMMENT ON CONSTRAINT fk_comments_user ON comments IS
    '评论作者 -> users.id；源缺属性时为 NULL';
COMMENT ON CONSTRAINT fk_post_history_user ON post_history IS
    '修订者 -> users.id；源缺属性时为 NULL；显示名快照在 post_history.user_display_name';

COMMIT;

-- ============================================================================
-- 验收检查（DBA / B 可在导入后执行；本文件不自动执行）：
--   SELECT conname, conrelid::regclass, pg_get_constraintdef(oid)
--   FROM pg_constraint
--   WHERE conname IN ('fk_posts_owner_user', 'fk_posts_last_editor_user',
--                     'fk_comments_user', 'fk_post_history_user')
--   ORDER BY conname;
-- 预期：4 行，全部为 FOREIGN KEY ... REFERENCES users(id)。
-- ============================================================================
