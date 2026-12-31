-- ============================================================================
-- owner : B
-- task  : B3（用户互动域 DDL）
-- file  : sql/020_users_review_schema.sql
-- requires:
--   sql/010_content_schema.sql  (A: posts 等；votes.post_id 引用 posts)
-- notes:
--   1. 实际 Users.xml 字段（B2）：Id, Reputation, CreationDate, DisplayName,
--      LastAccessDate, Views, UpVotes, DownVotes, AccountId, AboutMe, Location,
--      WebsiteUrl。真实数据没有 EmailHash / ProfileImageUrl / Age，不建这些列。
--   2. users.account_id 3,874 个值、无重复、无空值（B2），建 UNIQUE；
--      Id=-1 / AccountId=-1 是 Community 哨兵，保留。
--   3. badges.user_id、votes.user_id 在真实数据中孤儿为 0（B2）；BADGES.Class
--      实际只有 1/2/3；TagBased 全为 False，仍按 boolean 建。
--   4. votes.user_id 只有 8 行有值（B2），但列/外键保留为可空；votes.post_id
--      有 242 个历史孤儿（指向已删帖），本文件不建该 FK，由 B4 ETL 在导入
--      全部投票后执行 sql/025_votes_post_fk_not_valid.sql 建 NOT VALID 外键。
--      （若最终决定隔离这 242 行，则改走严格 FK，见 D-018。）
--   5. vote_types / close_reason_types 无独立 XML，种子来自随包官方 schema
--      说明（sede-and-data-dump-schema.md）；vote_types 覆盖官方 1..16，
--      close_reason_types 覆盖 old/current close reasons。
-- ============================================================================

BEGIN;

-- ----------------------------------------------------------------------------
-- 1) 查找表：投票类型、关闭原因
-- ----------------------------------------------------------------------------
CREATE TABLE vote_types (
    id   smallint PRIMARY KEY,
    name text NOT NULL,
    CONSTRAINT vote_types_name_not_blank CHECK (length(btrim(name)) > 0)
);

COMMENT ON TABLE vote_types IS
    '投票类型字典（B3）：源码无 VoteTypes.xml，按 Votes.VoteTypeId 实际值与官方 schema 种子化';

CREATE TABLE close_reason_types (
    id   smallint PRIMARY KEY,
    name text NOT NULL,
    CONSTRAINT close_reason_types_name_not_blank CHECK (length(btrim(name)) > 0)
);

COMMENT ON TABLE close_reason_types IS
    '关闭原因字典（B3）：无独立 XML / 无直接引用列；作为参考字典保留，是否用于分析由 A/B 决定';

-- ----------------------------------------------------------------------------
-- 2) 用户
-- ----------------------------------------------------------------------------
CREATE TABLE users (
    id                 bigint PRIMARY KEY,
    reputation         integer NOT NULL,
    creation_date      timestamptz NOT NULL,
    display_name       varchar(150) NOT NULL,
    last_access_date   timestamptz,
    views              integer,
    up_votes           integer,
    down_votes         integer,
    account_id         bigint NOT NULL,
    about_me           text,
    location           text,
    website_url        text,
    CONSTRAINT uq_users_account_id UNIQUE (account_id),
    CONSTRAINT users_display_name_not_blank CHECK (length(btrim(display_name)) > 0)
);

COMMENT ON TABLE users IS
    '用户（B3）：12 个真实 XML 字段；含 Id=-1/AccountId=-1 的 Community 哨兵';
COMMENT ON COLUMN users.account_id IS
    '跨站账号 ID；真实数据 3,874 个值、无重复、无空值；含 -1';
COMMENT ON COLUMN users.about_me IS
    '个人简介（可能含 HTML）；敏感/可选字段，只通过受控角色/脱敏视图访问';
COMMENT ON COLUMN users.location IS '所在地；敏感/可选字段';
COMMENT ON COLUMN users.website_url IS '个人网站；敏感/可选字段';

-- ----------------------------------------------------------------------------
-- 3) 徽章
-- ----------------------------------------------------------------------------
CREATE TABLE badges (
    id         bigint PRIMARY KEY,
    user_id    bigint NOT NULL,
    name       text NOT NULL,
    date       timestamptz NOT NULL,
    class      smallint NOT NULL,
    tag_based  boolean NOT NULL,
    CONSTRAINT fk_badges_user FOREIGN KEY (user_id)
        REFERENCES users (id),
    CONSTRAINT chk_badges_class CHECK (class IN (1, 2, 3)),
    CONSTRAINT badges_name_not_blank CHECK (length(btrim(name)) > 0)
);

COMMENT ON TABLE badges IS
    '用户徽章（B3）：UserId 无孤儿；不建 (user_id,name,date) UK（B2 实测 19 组重复）';

-- ----------------------------------------------------------------------------
-- 4) 投票
-- ----------------------------------------------------------------------------
CREATE TABLE votes (
    id            bigint PRIMARY KEY,
    post_id       bigint NOT NULL,
    vote_type_id  smallint NOT NULL,
    creation_date timestamptz NOT NULL,
    user_id       bigint,
    bounty_amount integer,
    CONSTRAINT fk_votes_user FOREIGN KEY (user_id)
        REFERENCES users (id),
    CONSTRAINT fk_votes_vote_type FOREIGN KEY (vote_type_id)
        REFERENCES vote_types (id),
    CONSTRAINT chk_votes_bounty_amount CHECK (
        bounty_amount IS NULL OR bounty_amount >= 0
    )
);

COMMENT ON TABLE votes IS
    '投票（B3）：votes.user_id 可空（真实数据仅 8 行有值）；votes.post_id 的 242 个历史孤儿由 ETL 后置 NOT VALID FK 处理（D-018）';
COMMENT ON COLUMN votes.post_id IS
    '指向 posts.id；真实数据有 242 行指向已删帖；本表初始不建 FK，B4 导入后由 025 建 NOT VALID FK';

-- ----------------------------------------------------------------------------
-- 5) 查找表种子
-- ----------------------------------------------------------------------------
INSERT INTO vote_types (id, name) VALUES
    (1,  'AcceptedByTargetOwner'),
    (2,  'UpMod'),
    (3,  'DownMod'),
    (4,  'Offensive'),
    (5,  'Favorite'),
    (6,  'Close'),
    (7,  'Reopen'),
    (8,  'BountyStart'),
    (9,  'BountyClose'),
    (10, 'Deletion'),
    (11, 'Undeletion'),
    (12, 'Spam'),
    (13, 'InformModerator'),
    (14, 'ModeratorReview'),
    (15, 'ApprovedByCommunity'),
    (16, 'CloseAsOffTopic');

INSERT INTO close_reason_types (id, name) VALUES
    (1,   'Exact Duplicate'),
    (2,   'Off-topic'),
    (3,   'Subjective and argumentative'),
    (4,   'Not a real question'),
    (7,   'Too localized'),
    (10,  'General reference'),
    (20,  'Noise or pointless (Meta sites only)'),
    (101, 'Duplicate'),
    (102, 'Off-topic'),
    (103, 'Unclear what you''re asking'),
    (104, 'Too broad'),
    (105, 'Primarily opinion-based');

COMMIT;
