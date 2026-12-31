-- ============================================================================
-- owner : A
-- task  : A6
-- file  : sql/010_content_schema.sql
-- requires: none (only A's content domain)
-- notes:
--   1. 按真实 dump 建内容域 10 张表：posts / comments / post_history /
--      post_links / tags / post_tag / post_types / link_types /
--      history_types / content_license。
--   2. 本文件先建内容表及“内容域内部”外键；4 个内容表 -> users 的外键
--      在 B 的 020 建好 users 后由 sql/015_content_user_fks.sql 补齐。
--      原因：任务书的 005->010->020->030 顺序下，010 执行时 users 尚不存在；
--      同时 B 的 votes 又引用 A 的 posts，不能让两个文件互相先建表。
--      集成时应由 B 的 run_all.sql 采用 005->010->020->015->030->...。
--   3. 本文件不创建索引、视图、过程、触发器（B 的 040~070 负责）。
--      但以下约束本身会产生唯一索引：tags.tag_name、四个查找表 PK、
--      post_tag 复合 PK。
--   4. 只写实际 XML 存在的属性：Posts.FavoriteCount、DeletionDate，
--      Tags.IsModeratorOnly、IsRequired 在本 dump 中不存在，故不建列。
--   5. 空值语义：源属性缺失 -> NULL；源属性存在但为空串 -> 保留空串。
--      不用 0 / 空串替代 NULL；-1 是 Users 中的哨兵用户，不是孤儿。
--   6. 查找表 XML 缺失：post_types / link_types / history_types 与
--      content_license 的种子数据写在文件末尾；名称来自随包
--      sede-and-data-dump-schema.md，不凭记忆编造。
-- ============================================================================

BEGIN;

-- ----------------------------------------------------------------------------
-- 1) 类型 / 许可查找表
-- ----------------------------------------------------------------------------
CREATE TABLE post_types (
    id          smallint PRIMARY KEY,
    name        text NOT NULL UNIQUE,
    CONSTRAINT post_types_name_not_blank CHECK (length(btrim(name)) > 0)
);

CREATE TABLE link_types (
    id          smallint PRIMARY KEY,
    name        text NOT NULL UNIQUE,
    CONSTRAINT link_types_name_not_blank CHECK (length(btrim(name)) > 0)
);

CREATE TABLE history_types (
    id          smallint PRIMARY KEY,
    name        text NOT NULL UNIQUE,
    CONSTRAINT history_types_name_not_blank CHECK (length(btrim(name)) > 0)
);

CREATE TABLE content_license (
    code        varchar(64) PRIMARY KEY,
    name        text NOT NULL,
    url         text NOT NULL,
    CONSTRAINT content_license_code_not_blank CHECK (length(btrim(code)) > 0)
);

-- ----------------------------------------------------------------------------
-- 2) 标签字典与多值桥接
--    tag_name：区分大小写的精确唯一；本数据 206 个名称互不相同。
--    不建 lower(tag_name) 唯一：避免把源数据中仅大小写不同的标签误合并。
--    count 是源站点快照值，不是 RQ1 的统计口径；RQ1 使用派生表 tag_stats。
-- ----------------------------------------------------------------------------
CREATE TABLE tags (
    id              bigint PRIMARY KEY,
    tag_name        varchar(35) NOT NULL,
    count           integer NOT NULL,
    excerpt_post_id bigint,
    wiki_post_id    bigint,
    CONSTRAINT uq_tags_tag_name UNIQUE (tag_name),
    CONSTRAINT tags_count_nonnegative CHECK (count >= 0),
    CONSTRAINT tags_tag_name_trimmed CHECK (
        tag_name <> '' AND tag_name = btrim(tag_name)
    )
);

CREATE TABLE post_tag (
    post_id bigint NOT NULL,
    tag_id  bigint NOT NULL,
    PRIMARY KEY (post_id, tag_id)
);

-- ----------------------------------------------------------------------------
-- 3) 帖子主体（问题 / 回答 / 其他类型共表；PostTypeId 为判别列）
--    parent_id 与 accepted_answer_id 是自引用；为支持“回答先于问题出现”的
--    导入顺序，二者使用 DEFERRABLE INITIALLY DEFERRED。
--    删除动作保持默认 NO ACTION：归档数据不做级联删除。
--    posts.Tags 不落列，经 B 的 ETL 拆分到 post_tag。
-- ----------------------------------------------------------------------------
CREATE TABLE posts (
    id                       bigint PRIMARY KEY,
    post_type_id             smallint NOT NULL,
    accepted_answer_id       bigint,
    parent_id                bigint,
    creation_date            timestamptz NOT NULL,
    score                    integer NOT NULL,
    view_count               integer,
    body                     text,
    owner_user_id            bigint,
    owner_display_name       varchar(150),
    last_editor_user_id      bigint,
    last_editor_display_name varchar(150),
    last_edit_date           timestamptz,
    last_activity_date       timestamptz NOT NULL,
    title                    varchar(300),
    answer_count             integer,
    comment_count            integer,
    closed_date              timestamptz,
    community_owned_date     timestamptz,
    content_license          varchar(64),
    CONSTRAINT fk_posts_post_type FOREIGN KEY (post_type_id)
        REFERENCES post_types (id),
    CONSTRAINT fk_posts_parent FOREIGN KEY (parent_id)
        REFERENCES posts (id) DEFERRABLE INITIALLY DEFERRED,
    CONSTRAINT fk_posts_accepted_answer FOREIGN KEY (accepted_answer_id)
        REFERENCES posts (id) DEFERRABLE INITIALLY DEFERRED,
    CONSTRAINT fk_posts_content_license FOREIGN KEY (content_license)
        REFERENCES content_license (code),
    CONSTRAINT chk_posts_type_parent CHECK (
        (post_type_id = 1 AND parent_id IS NULL)
        OR (post_type_id = 2 AND parent_id IS NOT NULL)
        OR post_type_id NOT IN (1, 2)
    ),
    CONSTRAINT chk_posts_accepted_only_question CHECK (
        accepted_answer_id IS NULL OR post_type_id = 1
    )
);

-- ----------------------------------------------------------------------------
-- 4) 评论
--    user_id 可空；user_display_name 是事件当时的显示名快照。
--    本数据 65 行有 UserDisplayName 且无 UserId（被删用户）。
-- ----------------------------------------------------------------------------
CREATE TABLE comments (
    id                bigint PRIMARY KEY,
    post_id           bigint NOT NULL,
    score             integer NOT NULL,
    text              text NOT NULL,
    creation_date     timestamptz NOT NULL,
    user_display_name varchar(150),
    user_id           bigint,
    content_license   varchar(64),
    CONSTRAINT fk_comments_post FOREIGN KEY (post_id)
        REFERENCES posts (id),
    CONSTRAINT fk_comments_content_license FOREIGN KEY (content_license)
        REFERENCES content_license (code)
);

-- ----------------------------------------------------------------------------
-- 5) 修订历史
--    RevisionGUID 在源 schema 用于分组，同一 GUID 可对应多条事件
--    （本数据 803 个 GUID 出现多次），因此不建 UNIQUE。
--    user_display_name 是历史快照；PostHistory 有 192 行缺 ContentLicense。
-- ----------------------------------------------------------------------------
CREATE TABLE post_history (
    id                    bigint PRIMARY KEY,
    post_id               bigint NOT NULL,
    post_history_type_id  smallint NOT NULL,
    revision_guid         uuid,
    creation_date         timestamptz NOT NULL,
    user_id               bigint,
    user_display_name     varchar(150),
    comment               text,
    text                  text,
    content_license       varchar(64),
    CONSTRAINT fk_post_history_post FOREIGN KEY (post_id)
        REFERENCES posts (id),
    CONSTRAINT fk_post_history_type FOREIGN KEY (post_history_type_id)
        REFERENCES history_types (id),
    CONSTRAINT fk_post_history_content_license FOREIGN KEY (content_license)
        REFERENCES content_license (code)
);

-- ----------------------------------------------------------------------------
-- 6) 相关 / 重复链接（双角色外键：post_id 与 related_post_id）
-- ----------------------------------------------------------------------------
CREATE TABLE post_links (
    id              bigint PRIMARY KEY,
    post_id         bigint NOT NULL,
    related_post_id bigint NOT NULL,
    link_type_id    smallint NOT NULL,
    creation_date   timestamptz NOT NULL,
    CONSTRAINT fk_post_links_post FOREIGN KEY (post_id)
        REFERENCES posts (id),
    CONSTRAINT fk_post_links_related FOREIGN KEY (related_post_id)
        REFERENCES posts (id),
    CONSTRAINT fk_post_links_link_type FOREIGN KEY (link_type_id)
        REFERENCES link_types (id)
);

-- ----------------------------------------------------------------------------
-- 7) 评论 / 历史 / 标签指向 posts 的域内外键
--    放在表创建之后：posts / tags 已存在，避免循环创建顺序。
-- ----------------------------------------------------------------------------
ALTER TABLE tags
    ADD CONSTRAINT fk_tags_excerpt_post FOREIGN KEY (excerpt_post_id)
        REFERENCES posts (id),
    ADD CONSTRAINT fk_tags_wiki_post FOREIGN KEY (wiki_post_id)
        REFERENCES posts (id);

ALTER TABLE post_tag
    ADD CONSTRAINT fk_post_tag_post FOREIGN KEY (post_id)
        REFERENCES posts (id),
    ADD CONSTRAINT fk_post_tag_tag FOREIGN KEY (tag_id)
        REFERENCES tags (id);

-- ----------------------------------------------------------------------------
-- 8) 查找表种子
--    来源：随包 schemas 文档 + 核心文件实际枚举值（A2）。
--    说明：post_types 保留官方 1~17 的全部已定义类型（含 3/7/8/9/10/12/13/14/15/17），
--    实际 dump 只用了 1/2/4/5/6；history_types 覆盖实际 18 个 ID，并保留
--    同一文档中 1~66 的现代定义；未收录文档明确标为“older dumps/猜测”的旧 ID。
-- ----------------------------------------------------------------------------
INSERT INTO post_types (id, name) VALUES
    (1,  'Question'),
    (2,  'Answer'),
    (3,  'Orphaned Tag Wiki'),
    (4,  'Tag Wiki Excerpt'),
    (5,  'Tag Wiki'),
    (6,  'Moderator Nomination'),
    (7,  'Wiki Placeholder'),
    (8,  'Privilege Wiki'),
    (9,  'Article'),
    (10, 'Help Article'),
    (12, 'Collection'),
    (13, 'Moderator Questionnaire Response'),
    (14, 'Announcement'),
    (15, 'Collective Discussion'),
    (17, 'Collective Collection');

INSERT INTO link_types (id, name) VALUES
    (1, 'Linked'),
    (3, 'Duplicate');

INSERT INTO history_types (id, name) VALUES
    (1,  'Initial Title'),
    (2,  'Initial Body'),
    (3,  'Initial Tags'),
    (4,  'Edit Title'),
    (5,  'Edit Body'),
    (6,  'Edit Tags'),
    (7,  'Rollback Title'),
    (8,  'Rollback Body'),
    (9,  'Rollback Tags'),
    (10, 'Post Closed'),
    (11, 'Post Reopened'),
    (12, 'Post Deleted'),
    (13, 'Post Undeleted'),
    (14, 'Post Locked'),
    (15, 'Post Unlocked'),
    (16, 'Community Owned'),
    (17, 'Post Migrated'),
    (18, 'Question Merged'),
    (19, 'Question Protected'),
    (20, 'Question Unprotected'),
    (21, 'Post Disassociated'),
    (22, 'Question Unmerged'),
    (24, 'Suggested Edit Applied'),
    (25, 'Post Tweeted'),
    (31, 'Comment Discussion Moved to Chat'),
    (33, 'Post Notice Added'),
    (34, 'Post Notice Removed'),
    (35, 'Post Migrated Away'),
    (36, 'Post Migrated Here'),
    (37, 'Post Merge Source'),
    (38, 'Post Merge Destination'),
    (50, 'Bumped by Community User'),
    (52, 'Question Became Hot Network Question'),
    (53, 'Question Removed from Hot Network/Meta Questions'),
    (66, 'Created from Ask Wizard');

INSERT INTO content_license (code, name, url) VALUES
    ('CC BY-SA 4.0', 'Creative Commons Attribution-ShareAlike 4.0',
     'https://creativecommons.org/licenses/by-sa/4.0/'),
    ('CC BY-SA 3.0', 'Creative Commons Attribution-ShareAlike 3.0',
     'https://creativecommons.org/licenses/by-sa/3.0/'),
    ('CC BY-SA 2.5', 'Creative Commons Attribution-ShareAlike 2.5',
     'https://creativecommons.org/licenses/by-sa/2.5/');

-- ----------------------------------------------------------------------------
-- 9) 文档性注释（便于 \d+ 与数据库自描述）
-- ----------------------------------------------------------------------------
COMMENT ON TABLE posts IS
    'Stack Exchange Posts（问题/回答/其他类型共表）；Tags 已拆到 post_tag';
COMMENT ON COLUMN posts.parent_id IS
    '自引用 posts.id；PostTypeId=1 问题为空，PostTypeId=2 回答必填';
COMMENT ON COLUMN posts.accepted_answer_id IS
    '自引用 posts.id；只对问题有值；是否同题/回答由 B 的 trg_accept_answer_check 校验';
COMMENT ON COLUMN posts.owner_user_id IS
    '作者 users.id；可空；-1 为 Users 中的哨兵用户；外键见 015';
COMMENT ON COLUMN posts.last_editor_user_id IS
    '最后编辑者 users.id；与 owner_user_id 是两种角色；外键见 015';
COMMENT ON COLUMN posts.last_activity_date IS
    '源站点的最后活动时间，UTC；是快照，不随评论/投票导入自动更新';
COMMENT ON TABLE comments IS
    '帖子评论；user_id 可空，user_display_name 是事件当时显示名快照';
COMMENT ON TABLE post_history IS
    '帖子修订历史；RevisionGUID 只用于分组，不唯一；text/comment 语义随类型变化';
COMMENT ON COLUMN post_history.user_display_name IS
    '历史快照，不随 users.display_name 当前值更新';
COMMENT ON TABLE post_links IS
    '相关/重复链接；post_id 为源帖，related_post_id 为目标帖，二者都可指向 posts';
COMMENT ON TABLE tags IS
    '标签字典；tag_name 区分大小写且唯一；count 是源站点缓存值';
COMMENT ON TABLE post_tag IS
    '由 Posts.Tags 拆分出的帖子-标签 M:N 桥接表；不在 post_tag 中存原始标签串';
COMMENT ON TABLE content_license IS
    'ContentLicense 属性去重字典；posts/comments/post_history 三处引用';
COMMENT ON TABLE post_types IS 'PostTypeId 查找表（种子；本 dump 无独立 XML）';
COMMENT ON TABLE link_types IS 'LinkTypeId 查找表（种子；本 dump 无独立 XML）';
COMMENT ON TABLE history_types IS 'PostHistoryTypeId 查找表（种子；本 dump 无独立 XML）';

COMMIT;

-- ============================================================================
-- 执行顺序（B 的 run_all.sql 需同步）：
--   005_staging -> 010_content -> 020_users_review -> 015_content_user_fks
--   -> 030_derived_governance -> 040_indexes -> 050_views_query
--   -> 060_procedures -> 070_triggers -> 080_security
-- 若 B 的 020 尚未提供：010 可单独成功执行，但 posts/comments/
-- post_history 的 users 外键不会建立；导入前必须补 020 与 015。
-- ============================================================================
