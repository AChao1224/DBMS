-- ============================================================================
-- 仅用于 C 分支本地联调的“基表占位 + 合成样例数据”
-- 不要在生产库或共享测试库执行：本文件会 DROP SCHEMA public CASCADE。
-- 合并前请用 A/B 正式的 010 / 020 脚本替换本文件；本文件不是 A/B 的交付物。
-- 运行方式（专用测试库 sedb_test）：
--   psql -d sedb_test -v ON_ERROR_STOP=1 -f tests/fixtures/c_base_stub.sql
-- ============================================================================

DROP SCHEMA IF EXISTS public CASCADE;
CREATE SCHEMA public;

-- ---------------------------------------------------------------------------
-- 查找 / 字典表（A 的内容域表组；此处只建 C 脚本与前端联调需要的列）
-- ---------------------------------------------------------------------------
CREATE TABLE content_license (
    code varchar(64) PRIMARY KEY,
    name text,
    url text
);
CREATE TABLE post_types (
    id smallint PRIMARY KEY,
    name text NOT NULL
);
CREATE TABLE link_types (
    id smallint PRIMARY KEY,
    name text NOT NULL
);
CREATE TABLE history_types (
    id smallint PRIMARY KEY,
    name text NOT NULL
);
CREATE TABLE vote_types (
    id smallint PRIMARY KEY,
    name text NOT NULL
);
CREATE TABLE close_reason_types (
    id smallint PRIMARY KEY,
    name text NOT NULL
);

-- ---------------------------------------------------------------------------
-- 内容域基表（A 主责）
-- ---------------------------------------------------------------------------
CREATE TABLE tags (
    id bigint PRIMARY KEY,
    tag_name varchar(35) NOT NULL UNIQUE,
    count integer,
    excerpt_post_id bigint,
    wiki_post_id bigint
);

CREATE TABLE posts (
    id bigint PRIMARY KEY,
    post_type_id smallint NOT NULL,
    accepted_answer_id bigint,
    parent_id bigint,
    score integer NOT NULL DEFAULT 0,
    view_count integer,
    body text,
    owner_user_id bigint,
    last_editor_user_id bigint,
    owner_display_name varchar(150),
    last_editor_display_name varchar(150),
    last_edit_date timestamptz,
    last_activity_date timestamptz,
    title varchar(300),
    answer_count integer,
    comment_count integer,
    favorite_count integer,
    community_owned_date timestamptz,
    closed_date timestamptz,
    content_license varchar(64),
    creation_date timestamptz NOT NULL
);

CREATE TABLE comments (
    id bigint PRIMARY KEY,
    post_id bigint NOT NULL,
    user_id bigint,
    score integer,
    text text,
    creation_date timestamptz,
    content_license varchar(64)
);

CREATE TABLE post_history (
    id bigint PRIMARY KEY,
    post_id bigint,
    post_history_type_id smallint,
    revision_guid uuid,
    user_id bigint,
    text text,
    comment text,
    creation_date timestamptz,
    user_display_name varchar(150),
    content_license varchar(64)
);

CREATE TABLE post_links (
    id bigint PRIMARY KEY,
    post_id bigint,
    related_post_id bigint,
    link_type_id smallint,
    creation_date timestamptz
);

CREATE TABLE post_tag (
    post_id bigint NOT NULL,
    tag_id bigint NOT NULL,
    PRIMARY KEY (post_id, tag_id)
);

-- ---------------------------------------------------------------------------
-- 用户互动与审核域基表（B 主责；基线 5 张）
-- ---------------------------------------------------------------------------
CREATE TABLE users (
    id bigint PRIMARY KEY,
    account_id bigint,
    reputation integer,
    creation_date timestamptz,
    display_name varchar(150),
    last_access_date timestamptz,
    website_url text,
    location varchar(100),
    about_me text,
    views integer,
    up_votes integer,
    down_votes integer,
    profile_image_url text,
    email_hash varchar(64)
);

CREATE TABLE badges (
    id bigint PRIMARY KEY,
    user_id bigint,
    name varchar(50),
    date timestamptz,
    class smallint,
    tag_based boolean
);

CREATE TABLE votes (
    id bigint PRIMARY KEY,
    post_id bigint,
    vote_type_id smallint,
    user_id bigint,
    creation_date timestamptz,
    bounty_amount integer
);

-- ---------------------------------------------------------------------------
-- 暂存表占位（B 的 005_staging.sql 的简化版，仅用于验证 080 的 stg_* 授权）
-- ---------------------------------------------------------------------------
CREATE TABLE stg_posts (
    id bigint,
    post_type_id smallint,
    score integer,
    owner_user_id bigint,
    creation_date timestamptz
);
CREATE TABLE stg_error (
    id bigint,
    source_file text,
    message text
);

-- ===========================================================================
-- 查找表数据
-- ===========================================================================
INSERT INTO content_license (code, name, url) VALUES
    ('CC BY-SA 4.0', 'Creative Commons Attribution-ShareAlike 4.0', 'https://creativecommons.org/licenses/by-sa/4.0/'),
    ('CC BY-SA 3.0', 'Creative Commons Attribution-ShareAlike 3.0', 'https://creativecommons.org/licenses/by-sa/3.0/');

INSERT INTO post_types (id, name) VALUES (1, 'Question'), (2, 'Answer');
INSERT INTO link_types (id, name) VALUES (1, 'Linked'), (3, 'Duplicate');
INSERT INTO history_types (id, name) VALUES (1, 'Initial Title'), (2, 'Initial Body'), (4, 'Edit Title'), (5, 'Edit Body');
INSERT INTO vote_types (id, name) VALUES
    (1, 'AcceptedByOriginator'), (2, 'UpMod'), (3, 'DownMod'),
    (5, 'Favorite'), (8, 'BountyStart'), (9, 'BountyClose');
INSERT INTO close_reason_types (id, name) VALUES
    (1, 'Duplicate'), (2, 'OffTopic'), (3, 'Subjective'), (4, 'NotARealQuestion');

-- ===========================================================================
-- 合成样例数据（非真实 Stack Exchange 数据，仅用于联调）
-- ===========================================================================
INSERT INTO users (id, account_id, reputation, creation_date, display_name, last_access_date,
                   website_url, location, about_me, views, up_votes, down_votes,
                   profile_image_url, email_hash) VALUES
    (101, 90001, 500, '2020-03-01 00:00:00+00', 'alice', '2024-05-01 00:00:00+00',
     'https://alice.example', 'Beijing', 'I like databases and Python.', 1000, 50, 2,
     'https://example.com/alice.png', 'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa'),
    (102, 90002, 120, '2021-06-15 00:00:00+00', 'bob', '2024-06-01 00:00:00+00',
     'https://bob.example', 'Shanghai', 'SQL enthusiast.', 300, 20, 1,
     'https://example.com/bob.png', 'bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb'),
    (103, 90003, 2500, '2019-01-10 00:00:00+00', 'carol', '2024-06-02 00:00:00+00',
     NULL, 'Shenzhen', 'Data scientist.', 5000, 200, 5,
     'https://example.com/carol.png', 'cccccccccccccccccccccccccccccccc'),
    (104, 90004, 35, '2023-09-20 00:00:00+00', 'dave', '2024-06-01 00:00:00+00',
     NULL, NULL, NULL, 10, 3, 0, NULL, NULL),
    (105, 90005, 1, '2024-05-30 00:00:00+00', 'eve', NULL,
     NULL, NULL, NULL, 1, 0, 0, NULL, NULL);

INSERT INTO tags (id, tag_name, count, excerpt_post_id, wiki_post_id) VALUES
    (1, 'python', 3, NULL, NULL),
    (2, 'sql', 3, NULL, NULL),
    (3, 'pandas', 1, NULL, NULL),
    (4, 'database', 2, NULL, NULL),
    (5, 'performance', 2, NULL, NULL);

INSERT INTO posts (id, post_type_id, accepted_answer_id, parent_id, score, view_count,
                   body, owner_user_id, title, answer_count, comment_count, content_license,
                   creation_date, last_activity_date) VALUES
    (1000, 1, 1009, NULL, 4, 120, '<p>How do I index a small table?</p>', 102,
     'How do I index a small table?', 1, 1, 'CC BY-SA 4.0',
     '2021-11-01 10:00:00+00', '2021-11-02 10:00:00+00'),
    (1001, 1, 1002, NULL, 10, 500, '<p>How to JOIN two tables?</p>', 101,
     'How to JOIN two tables?', 2, 1, 'CC BY-SA 4.0',
     '2022-01-10 10:00:00+00', '2022-01-15 10:00:00+00'),
    (1002, 2, NULL, 1001, 25, NULL, '<p>Use an explicit JOIN condition.</p>', 103,
     NULL, NULL, NULL, 'CC BY-SA 4.0',
     '2022-01-11 09:00:00+00', '2022-01-11 09:00:00+00'),
    (1003, 2, NULL, 1001, 5, NULL, '<p>Make sure there is an index on the join key.</p>', 102,
     NULL, NULL, NULL, 'CC BY-SA 4.0',
     '2022-01-12 09:00:00+00', '2022-01-12 09:00:00+00'),
    (1004, 1, 1005, NULL, 20, 800, '<p>Pandas groupby question</p>', 102,
     'Pandas groupby question', 1, 1, 'CC BY-SA 4.0',
     '2023-03-05 10:00:00+00', '2023-03-07 10:00:00+00'),
    (1005, 2, NULL, 1004, 7, NULL, '<p>Try groupby with as_index=False.</p>', 103,
     NULL, NULL, NULL, 'CC BY-SA 4.0',
     '2023-03-06 09:00:00+00', '2023-03-06 09:00:00+00'),
    (1006, 1, NULL, NULL, 3, 50, '<p>Database index design</p>', 104,
     'Database index design', 0, 0, 'CC BY-SA 3.0',
     '2024-02-20 10:00:00+00', '2024-02-20 10:00:00+00'),
    (1007, 1, 1008, NULL, 6, 300, '<p>Python performance tips</p>', 101,
     'Python performance tips', 1, 1, 'CC BY-SA 4.0',
     '2024-06-01 10:00:00+00', '2024-06-03 10:00:00+00'),
    (1008, 2, NULL, 1007, 9, NULL, '<p>Profile before optimizing.</p>', 102,
     NULL, NULL, NULL, 'CC BY-SA 4.0',
     '2024-06-02 09:00:00+00', '2024-06-02 09:00:00+00'),
    (1009, 2, NULL, 1000, 6, NULL, '<p>Use a composite index on the filter columns.</p>', 103,
     NULL, NULL, NULL, 'CC BY-SA 3.0',
     '2021-11-02 09:00:00+00', '2021-11-02 09:00:00+00');

INSERT INTO post_tag (post_id, tag_id) VALUES
    (1000, 1), (1000, 2),
    (1001, 2), (1001, 4),
    (1004, 1), (1004, 3),
    (1006, 2), (1006, 4), (1006, 5),
    (1007, 1), (1007, 5);

INSERT INTO comments (id, post_id, user_id, score, text, creation_date, content_license) VALUES
    (5001, 1001, 102, 2, 'Use an explicit JOIN condition.', '2022-01-13 10:00:00+00', 'CC BY-SA 4.0'),
    (5002, 1004, 101, 1, 'Try groupby with as_index=False.', '2023-03-07 10:00:00+00', 'CC BY-SA 4.0'),
    (5003, 1007, 104, 0, 'Profile before optimizing.', '2024-06-03 10:00:00+00', 'CC BY-SA 4.0');

INSERT INTO badges (id, user_id, name, date, class, tag_based) VALUES
    (7001, 101, 'Teacher', '2022-02-01 00:00:00+00', 3, false),
    (7002, 103, 'Nice Answer', '2022-01-13 00:00:00+00', 2, false),
    (7003, 102, 'Editor', '2021-12-01 00:00:00+00', 1, false),
    (7004, 101, 'Python', '2024-06-05 00:00:00+00', 3, true);

INSERT INTO votes (id, post_id, vote_type_id, user_id, creation_date, bounty_amount) VALUES
    (6001, 1001, 2, 103, '2022-01-11 10:00:00+00', NULL),
    (6002, 1002, 2, 101, '2022-01-11 10:00:00+00', NULL),
    (6003, 1003, 2, 101, '2022-01-12 10:00:00+00', NULL),
    (6004, 1003, 3, 103, '2022-01-13 10:00:00+00', NULL),
    (6005, 1004, 2, 101, '2023-03-05 11:00:00+00', NULL),
    (6006, 1005, 2, 102, '2023-03-06 10:00:00+00', NULL),
    (6007, 1006, 2, 102, '2024-02-21 10:00:00+00', NULL),
    (6008, 1007, 2, 103, '2024-06-01 11:00:00+00', NULL),
    (6009, 1008, 2, 101, '2024-06-02 10:00:00+00', NULL),
    (6010, 1000, 2, 103, '2021-11-01 11:00:00+00', NULL);

INSERT INTO post_history (id, post_id, post_history_type_id, revision_guid, user_id,
                          text, comment, creation_date, user_display_name, content_license) VALUES
    (8001, 1001, 5, '00000000-0000-0000-0000-000000000001', 101,
     '<p>How to JOIN two tables?</p>', 'fixed typo', '2022-01-14 10:00:00+00', 'alice', 'CC BY-SA 4.0');

INSERT INTO post_links (id, post_id, related_post_id, link_type_id, creation_date) VALUES
    (9001, 1007, 1006, 1, '2024-06-04 10:00:00+00');

-- 给 stg_error 一行样例，方便前端/授权测试看到“异常行”对象
INSERT INTO stg_error (id, source_file, message) VALUES
    (1, 'Posts.xml', 'synthetic sample: missing OwnerUserId for a deleted user');
