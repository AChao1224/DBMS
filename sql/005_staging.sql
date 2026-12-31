-- ============================================================================
-- owner : B
-- task  : B4（ETL 暂存层）
-- file  : sql/005_staging.sql
-- requires: none
-- notes:
--   1. 暂存表按 XML 属性原样存 text，不做类型转换；转换/校验在
--      etl/import_dump.py 的装载 SQL 中完成。
--   2. stg_* 不计入 22 张业务表；080 会按 stg_% 前缀授权给 etl_writer。
--   3. stg_error 记录拒收行/质量问题；本次导入的 242 个 votes.post_id 孤儿
--      按 D-018 选择“保留 + NOT VALID 外键”，不写入 stg_error。
--   4. stg_post_tag 是从 stg_posts.tags 解析出的中间表（兼容 <a><b> 与 a|b）。
-- ============================================================================

BEGIN;

CREATE TABLE stg_users (
    id                text,
    reputation        text,
    creation_date     text,
    display_name      text,
    last_access_date  text,
    views             text,
    up_votes          text,
    down_votes        text,
    account_id        text,
    about_me          text,
    location          text,
    website_url       text
);

CREATE TABLE stg_posts (
    id                        text,
    post_type_id              text,
    accepted_answer_id        text,
    parent_id                 text,
    creation_date             text,
    score                     text,
    view_count                text,
    body                      text,
    owner_user_id             text,
    owner_display_name        text,
    last_editor_user_id       text,
    last_editor_display_name  text,
    last_edit_date            text,
    last_activity_date        text,
    title                     text,
    answer_count              text,
    comment_count             text,
    closed_date               text,
    community_owned_date      text,
    content_license           text,
    tags                      text
);

CREATE TABLE stg_comments (
    id                text,
    post_id           text,
    score             text,
    text              text,
    creation_date     text,
    user_display_name text,
    user_id           text,
    content_license   text
);

CREATE TABLE stg_votes (
    id            text,
    post_id       text,
    vote_type_id  text,
    creation_date text,
    user_id       text,
    bounty_amount text
);

CREATE TABLE stg_badges (
    id        text,
    user_id   text,
    name      text,
    date      text,
    class     text,
    tag_based text
);

CREATE TABLE stg_post_history (
    id                   text,
    post_history_type_id text,
    post_id              text,
    revision_guid        text,
    creation_date        text,
    user_id              text,
    user_display_name    text,
    comment              text,
    text                 text,
    content_license      text
);

CREATE TABLE stg_post_links (
    id              text,
    post_id         text,
    related_post_id text,
    link_type_id    text,
    creation_date   text
);

CREATE TABLE stg_tags (
    id              text,
    tag_name        text,
    count           text,
    excerpt_post_id text,
    wiki_post_id    text
);

CREATE TABLE stg_post_tag (
    post_id  text,
    tag_name text
);

CREATE TABLE stg_error (
    id            bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    batch_id      bigint,
    source_file   text,
    row_id        text,
    error_type    text NOT NULL,
    error_message text,
    raw_row       jsonb,
    created_at    timestamptz NOT NULL DEFAULT now()
);

COMMENT ON TABLE stg_users IS 'Users.xml 原样暂存（B4）';
COMMENT ON TABLE stg_posts IS 'Posts.xml 原样暂存（B4）；tags 供 post_tag 拆分';
COMMENT ON TABLE stg_comments IS 'Comments.xml 原样暂存（B4）';
COMMENT ON TABLE stg_votes IS 'Votes.xml 原样暂存（B4）';
COMMENT ON TABLE stg_badges IS 'Badges.xml 原样暂存（B4）';
COMMENT ON TABLE stg_post_history IS 'PostHistory.xml 原样暂存（B4）';
COMMENT ON TABLE stg_post_links IS 'PostLinks.xml 原样暂存（B4）';
COMMENT ON TABLE stg_tags IS 'Tags.xml 原样暂存（B4）';
COMMENT ON TABLE stg_post_tag IS 'Posts.Tags 拆分后的中间表（B4；兼容 <a><b> 与 a|b）';
COMMENT ON TABLE stg_error IS 'ETL 拒收/质量问题登记（B4）';

COMMIT;
