-- ============================================================================
-- owner : C
-- task  : C2
-- file  : sql/030_derived_governance_schema.sql
-- requires:
--   sql/010_content_schema.sql            (A: texts, tags, post_tag, ...)
--   sql/020_users_review_schema.sql       (B: users, badges, votes, ...)
-- notes:
--   1. 按 docs/review/plan-alignment-review.md 的建议，先按“22 张基线表”实现：
--      内容域 10 + 用户互动域 5 + 派生与治理域 7（本文件）。
--      审核/公告 5 张表为后续可选扩展，不影响本文件。
--   2. 本文件只创建 C 主责的 7 张表及其派生层局部索引；核心表的索引由 B 的
--      sql/040_indexes.sql 负责，请勿重复创建同名索引。
--   3. 在空 schema 中按 run_all.sql 顺序执行一次；不含 IF NOT EXISTS，
--      不用于反复覆盖已有结构。
-- ============================================================================

BEGIN;

-- ----------------------------------------------------------------------------
-- 1) tag_stats：标签统计（RQ1）
--    粒度：一个 tag_id 一行；在 users 之后、由 B 的过程/触发器维护。
-- ----------------------------------------------------------------------------
CREATE TABLE tag_stats (
    tag_id          bigint PRIMARY KEY REFERENCES tags (id) ON DELETE CASCADE,
    question_count  bigint NOT NULL DEFAULT 0 CHECK (question_count >= 0),
    answer_count    bigint NOT NULL DEFAULT 0 CHECK (answer_count >= 0),
    post_count      bigint NOT NULL DEFAULT 0 CHECK (post_count >= 0),
    score_sum       bigint NOT NULL DEFAULT 0,
    avg_score       numeric(14, 2) GENERATED ALWAYS AS (
                        CASE WHEN post_count = 0 THEN NULL
                             ELSE round(score_sum::numeric / post_count, 2)
                        END
                    ) STORED,
    last_post_date  timestamptz,
    updated_at      timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT tag_stats_count_chk CHECK (post_count >= question_count + answer_count)
);

COMMENT ON TABLE  tag_stats IS '标签统计派生表（RQ1）：一标签一行，可由 sp_refresh_tag_stats 全量重算';
COMMENT ON COLUMN tag_stats.question_count IS '带该标签且 post_type_id = 1（问题）的帖子数';
COMMENT ON COLUMN tag_stats.answer_count IS '带该标签且 post_type_id = 2（回答）的帖子数；通常为 0';
COMMENT ON COLUMN tag_stats.post_count IS '带该标签的全部帖子数';
COMMENT ON COLUMN tag_stats.score_sum IS '带该标签的帖子得分之和，用于精确计算平均分';
COMMENT ON COLUMN tag_stats.avg_score IS '生成列：score_sum / post_count；post_count = 0 时为 NULL';
COMMENT ON COLUMN tag_stats.last_post_date IS '带该标签帖子的最近创建时间';
COMMENT ON COLUMN tag_stats.updated_at IS '最近一次刷新/增量维护时间';

-- ----------------------------------------------------------------------------
-- 2) tag_cooccurrence：标签共现（RQ1）
--    粒度：无序标签对一行，约定 tag_a_id < tag_b_id；count >= 1。
-- ----------------------------------------------------------------------------
CREATE TABLE tag_cooccurrence (
    tag_a_id            bigint NOT NULL REFERENCES tags (id) ON DELETE CASCADE,
    tag_b_id            bigint NOT NULL REFERENCES tags (id) ON DELETE CASCADE,
    cooccurrence_count  bigint NOT NULL CHECK (cooccurrence_count > 0),
    updated_at          timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (tag_a_id, tag_b_id),
    CONSTRAINT tag_cooccurrence_ordered_chk CHECK (tag_a_id < tag_b_id)
);

CREATE INDEX tag_cooccurrence_tag_b_idx ON tag_cooccurrence (tag_b_id, tag_a_id);

COMMENT ON TABLE  tag_cooccurrence IS '标签共现派生表（RQ1）：同一帖子上的无序标签对及共同出现次数';
COMMENT ON COLUMN tag_cooccurrence.cooccurrence_count IS '同时带这两个标签的帖子数';
COMMENT ON COLUMN tag_cooccurrence.updated_at IS '最近一次刷新时间';

-- ----------------------------------------------------------------------------
-- 3) user_activity_summary：用户活跃汇总（RQ3）
--    粒度：一个 user_id 一行；包含零活跃用户（以 users 为左表）。
-- ----------------------------------------------------------------------------
CREATE TABLE user_activity_summary (
    user_id             bigint PRIMARY KEY REFERENCES users (id) ON DELETE CASCADE,
    question_count      bigint NOT NULL DEFAULT 0 CHECK (question_count >= 0),
    answer_count        bigint NOT NULL DEFAULT 0 CHECK (answer_count >= 0),
    comment_count       bigint NOT NULL DEFAULT 0 CHECK (comment_count >= 0),
    vote_given_count    bigint NOT NULL DEFAULT 0 CHECK (vote_given_count >= 0),
    badge_count         bigint NOT NULL DEFAULT 0 CHECK (badge_count >= 0),
    last_post_date      timestamptz,
    updated_at          timestamptz NOT NULL DEFAULT now()
);

COMMENT ON TABLE  user_activity_summary IS '用户活跃汇总派生表（RQ3）：一用户一行，含零活跃用户';
COMMENT ON COLUMN user_activity_summary.question_count IS '该用户作为 owner_user_id 的问题数';
COMMENT ON COLUMN user_activity_summary.answer_count IS '该用户作为 owner_user_id 的回答数';
COMMENT ON COLUMN user_activity_summary.comment_count IS '该用户发表的评论数';
COMMENT ON COLUMN user_activity_summary.vote_given_count IS '该用户投出的票数（按 votes.user_id 统计）';
COMMENT ON COLUMN user_activity_summary.badge_count IS '该用户获得的徽章数';
COMMENT ON COLUMN user_activity_summary.last_post_date IS '该用户最近一次发帖（问题或回答）时间';

-- ----------------------------------------------------------------------------
-- 4) analysis_job：分析任务（参数、状态、时间）
-- ----------------------------------------------------------------------------
CREATE TABLE analysis_job (
    id             bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    job_name       text NOT NULL CHECK (length(btrim(job_name)) > 0),
    rq_code        text NOT NULL DEFAULT 'ADHOC'
                   CHECK (rq_code IN ('RQ1', 'RQ2', 'RQ3', 'ADHOC')),
    params         jsonb NOT NULL DEFAULT '{}'::jsonb,
    status         text NOT NULL DEFAULT 'pending'
                   CHECK (status IN ('pending', 'running', 'succeeded', 'failed', 'cancelled')),
    requested_by   text NOT NULL DEFAULT (current_user)::text,
    created_at     timestamptz NOT NULL DEFAULT now(),
    started_at     timestamptz,
    finished_at    timestamptz,
    error_message  text,
    CONSTRAINT analysis_job_time_chk CHECK (
        finished_at IS NULL OR started_at IS NULL OR finished_at >= started_at
    )
);

CREATE INDEX analysis_job_rq_created_idx ON analysis_job (rq_code, created_at DESC);

COMMENT ON TABLE  analysis_job IS '分析任务（分析结果持久化的任务头）：记录参数、状态与起止时间';
COMMENT ON COLUMN analysis_job.rq_code IS '对应研究问题：RQ1/RQ2/RQ3，或 ADHOC';
COMMENT ON COLUMN analysis_job.params IS '分析参数 JSON，例如阈值、Top N、时间窗口；空对象表示默认参数';
COMMENT ON COLUMN analysis_job.status IS '任务状态：pending/running/succeeded/failed/cancelled';
COMMENT ON COLUMN analysis_job.requested_by IS '发起任务的数据库会话用户；由 sp_run_analysis 写入 session_user';

-- ----------------------------------------------------------------------------
-- 5) analysis_result：分析中间/结果数据
--    粒度：一个任务的一行结果；payload 的结构由对应 RQ 的 SQL 约定。
-- ----------------------------------------------------------------------------
CREATE TABLE analysis_result (
    id          bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    job_id      bigint NOT NULL REFERENCES analysis_job (id) ON DELETE CASCADE,
    row_no      integer NOT NULL CHECK (row_no >= 1),
    payload     jsonb NOT NULL,
    created_at  timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT analysis_result_job_row_uk UNIQUE (job_id, row_no)
);

COMMENT ON TABLE  analysis_result IS '分析中间/结果数据：每个任务可存多行 JSON 结果，按 (job_id,row_no) 排序';
COMMENT ON COLUMN analysis_result.row_no IS '任务内结果序号，从 1 开始；同一任务内唯一';
COMMENT ON COLUMN analysis_result.payload IS '结构化结果（JSONB）；字段约定见 docs/derived_design.md 的 RQ 约定';

-- ----------------------------------------------------------------------------
-- 6) import_batch：导入批次与血缘（B 的 ETL 写入）
-- ----------------------------------------------------------------------------
CREATE TABLE import_batch (
    id             bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    batch_name     text NOT NULL CHECK (length(btrim(batch_name)) > 0),
    site           text,
    dump_release   text,
    source_file    text,
    source_sha256  text,
    status         text NOT NULL DEFAULT 'running'
                   CHECK (status IN ('running', 'succeeded', 'failed', 'cancelled')),
    rows_read      bigint NOT NULL DEFAULT 0 CHECK (rows_read >= 0),
    rows_loaded    bigint NOT NULL DEFAULT 0 CHECK (rows_loaded >= 0),
    rows_rejected  bigint NOT NULL DEFAULT 0 CHECK (rows_rejected >= 0),
    started_at     timestamptz NOT NULL DEFAULT now(),
    finished_at    timestamptz,
    note           text,
    CONSTRAINT import_batch_sha256_chk CHECK (
        source_sha256 IS NULL OR source_sha256 ~ '^[0-9a-f]{64}$'
    ),
    CONSTRAINT import_batch_time_chk CHECK (
        finished_at IS NULL OR finished_at >= started_at
    )
);

CREATE INDEX import_batch_started_idx ON import_batch (started_at DESC);
CREATE INDEX import_batch_name_started_idx ON import_batch (batch_name, started_at DESC);

COMMENT ON TABLE  import_batch IS '导入批次与血缘：一次导入（站点级或文件级）一行，由 ETL 写入';
COMMENT ON COLUMN import_batch.batch_name IS '批次名，建议包含站点与 dump 日期；同一次运行的前缀相同即可';
COMMENT ON COLUMN import_batch.site IS '站点名，例如 emacs.stackexchange.com';
COMMENT ON COLUMN import_batch.dump_release IS 'dump 发行标识（日期或版本），来自 docs/data.md';
COMMENT ON COLUMN import_batch.source_file IS '批次对应的源文件名；站点级批次可为 NULL';
COMMENT ON COLUMN import_batch.source_sha256 IS '源文件 SHA-256；以源文件为单位记录时为 64 位小写十六进制';
COMMENT ON COLUMN import_batch.rows_read IS '解析读到的行数（含拒收行）';
COMMENT ON COLUMN import_batch.rows_loaded IS '成功写入核心表的行数';
COMMENT ON COLUMN import_batch.rows_rejected IS '拒收/隔离的行数，须与 stg_error 的计数口径一致';
COMMENT ON COLUMN import_batch.started_at IS '批次开始时间（默认 now()）';
COMMENT ON COLUMN import_batch.finished_at IS '批次结束时间；未结束为 NULL';
COMMENT ON COLUMN import_batch.note IS '失败原因、异常说明等自由文本';

-- ----------------------------------------------------------------------------
-- 7) audit_log：审计日志（由 trg_users_audit 等写入）
-- ----------------------------------------------------------------------------
CREATE TABLE audit_log (
    id           bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    occurred_at  timestamptz NOT NULL DEFAULT now(),
    actor        text NOT NULL DEFAULT (current_user)::text,
    action       text NOT NULL CHECK (length(btrim(action)) > 0),
    object_type  text NOT NULL CHECK (length(btrim(object_type)) > 0),
    object_id    text,
    detail       jsonb
);

CREATE INDEX audit_log_occurred_idx ON audit_log (occurred_at DESC);

COMMENT ON TABLE  audit_log IS '审计日志：记录敏感字段变更与关键操作；不记录字段值，只记录改了哪些列';
COMMENT ON COLUMN audit_log.actor IS '触发变更的数据库用户；由触发器写入 session_user（登录角色）';
COMMENT ON COLUMN audit_log.action IS '操作类型，例如 UPDATE_SENSITIVE';
COMMENT ON COLUMN audit_log.object_type IS '对象类型，例如 users、analysis_job';
COMMENT ON COLUMN audit_log.object_id IS '对象标识（文本形式，例如 users.id）';
COMMENT ON COLUMN audit_log.detail IS '附加信息 JSON，例如 changed_columns 数组；不得写入敏感原值';

COMMIT;
