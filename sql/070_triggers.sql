-- ============================================================================
-- owner : C（B6 接管，见 docs/planning/b-c-split.md）
-- task  : B6（原 B 的业务触发器）
-- file  : sql/070_triggers.sql
-- requires:
--   sql/010_content_schema.sql            (A: posts, post_tag, tags, ...)
--   sql/020_users_review_schema.sql       (B: users, badges, votes, ...)
--   sql/030_derived_governance_schema.sql (C: tag_stats, ...)
-- notes:
--   1. 本文件提供 2 个触发器：trg_accept_answer_check、trg_tag_stats_inc。
--      全组第 3 个触发器 trg_users_audit 在 080_security.sql。
--   2. trg_accept_answer_check 按“同题 + 是回答”校验 accepted_answer_id；普通 FK 无法表达。
--      除设置 accepted_answer_id 外，也阻止把已被某问题采纳的回答移动到别的问题或改成非回答类型
--      （否则已存在的采纳关系会静默失效）。ETL 注意：大量导入时要么先写 accepted_answer_id = NULL、
--      在回答入库后单独 UPDATE，要么在导入阶段禁用该触发器、导入后用校验 SQL 检查
--      （见 docs/derived_design.md 与 docs/etl 约定）。否则“问题先于其回答入库”会触发校验失败。
--   3. trg_tag_stats_inc 对 post_tag 的增删改按受影响 tag 重算 tag_stats（不逐行加减 avg_score）；
--      批量导入时可 `SET sedb.skip_tag_stats_trigger = 'on'` 跳过增量维护，导入后调用
--      sp_refresh_tag_stats() 统一刷新（见 docs/derived_design.md 2.1）。
-- ============================================================================

BEGIN;

-- ----------------------------------------------------------------------------
-- 1) trg_accept_answer_check：accepted_answer_id 必须指向同一问题下的回答
-- ----------------------------------------------------------------------------
CREATE OR REPLACE FUNCTION public.trg_accept_answer_check_fn()
RETURNS trigger
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public, pg_temp
AS $$
BEGIN
    -- 已有的采纳关系：若被采纳回答被移动到别的问题或改成非回答，
    -- 指向它的问题的 accepted_answer_id 会变成非法引用；必须在这里阻止。
    IF TG_OP = 'UPDATE'
       AND (NEW.post_type_id IS DISTINCT FROM OLD.post_type_id
            OR NEW.parent_id IS DISTINCT FROM OLD.parent_id)
    THEN
        IF EXISTS (
            SELECT 1
            FROM public.posts AS q
            WHERE q.accepted_answer_id = NEW.id
              AND (
                  NEW.post_type_id IS DISTINCT FROM 2
                  OR NEW.parent_id IS DISTINCT FROM q.id
              )
        ) THEN
            RAISE EXCEPTION 'post % is referenced as an accepted answer and cannot change its parent or post type', NEW.id
                USING ERRCODE = '23514';
        END IF;
    END IF;

    IF NEW.accepted_answer_id IS NULL THEN
        RETURN NEW;
    END IF;

    IF NEW.post_type_id IS DISTINCT FROM 1 THEN
        RAISE EXCEPTION 'only questions (post_type_id = 1) may have accepted_answer_id (post id %)', NEW.id
            USING ERRCODE = '23514';
    END IF;

    IF NOT EXISTS (
        SELECT 1
        FROM public.posts AS a
        WHERE a.id = NEW.accepted_answer_id
          AND a.post_type_id = 2
          AND a.parent_id = NEW.id
    ) THEN
        RAISE EXCEPTION 'accepted_answer_id % is not an answer to question %',
            NEW.accepted_answer_id, NEW.id
            USING ERRCODE = '23514';
    END IF;

    RETURN NEW;
END;
$$;

REVOKE ALL ON FUNCTION public.trg_accept_answer_check_fn() FROM PUBLIC;

DROP TRIGGER IF EXISTS trg_accept_answer_check ON public.posts;
CREATE TRIGGER trg_accept_answer_check
    BEFORE INSERT OR UPDATE OF accepted_answer_id, parent_id, post_type_id
    ON public.posts
    FOR EACH ROW
    EXECUTE FUNCTION public.trg_accept_answer_check_fn();

COMMENT ON FUNCTION public.trg_accept_answer_check_fn() IS
    'trg_accept_answer_check 的支撑函数：accepted_answer_id 必须指向同 parent_id 且 post_type_id=2 的回答；并阻止被采纳回答改 parent/type 使既有采纳关系失效';
COMMENT ON TRIGGER trg_accept_answer_check ON public.posts IS
    '校验 accepted_answer_id：仅问题可设；目标必须是同题回答；被采纳回答不得移动或改类型（B6，BR-02）';

-- ----------------------------------------------------------------------------
-- 2) trg_tag_stats_inc：post_tag 增删改后按受影响标签重算 tag_stats
-- ----------------------------------------------------------------------------
CREATE OR REPLACE FUNCTION public.trg_tag_stats_inc_fn()
RETURNS trigger
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public, pg_temp
AS $$
DECLARE
    v_tag_ids bigint[];
    v_tag_id  bigint;
BEGIN
    -- 批量导入时可关闭增量维护：SET sedb.skip_tag_stats_trigger = 'on'；导入后统一刷新。
    IF lower(COALESCE(current_setting('sedb.skip_tag_stats_trigger', true), '')) IN ('on', 'true', '1') THEN
        RETURN NULL;
    END IF;

    IF TG_OP = 'INSERT' THEN
        v_tag_ids := ARRAY[NEW.tag_id];
    ELSIF TG_OP = 'DELETE' THEN
        v_tag_ids := ARRAY[OLD.tag_id];
    ELSE
        IF NEW.tag_id IS NOT DISTINCT FROM OLD.tag_id THEN
            v_tag_ids := ARRAY[NEW.tag_id];
        ELSE
            v_tag_ids := ARRAY[NEW.tag_id, OLD.tag_id];
        END IF;
    END IF;

    FOREACH v_tag_id IN ARRAY v_tag_ids LOOP
        IF v_tag_id IS NULL THEN
            CONTINUE;
        END IF;

        INSERT INTO public.tag_stats
            (tag_id, question_count, answer_count, post_count, score_sum, last_post_date, updated_at)
        SELECT
            t.id,
            count(*) FILTER (WHERE p.post_type_id = 1)::bigint,
            count(*) FILTER (WHERE p.post_type_id = 2)::bigint,
            count(p.id)::bigint,
            COALESCE(sum(p.score), 0)::bigint,
            max(p.creation_date),
            now()
        FROM public.tags AS t
        LEFT JOIN public.post_tag AS pt ON pt.tag_id = t.id
        LEFT JOIN public.posts AS p ON p.id = pt.post_id
        WHERE t.id = v_tag_id
        GROUP BY t.id
        ON CONFLICT (tag_id) DO UPDATE
            SET question_count = EXCLUDED.question_count,
                answer_count   = EXCLUDED.answer_count,
                post_count     = EXCLUDED.post_count,
                score_sum      = EXCLUDED.score_sum,
                last_post_date = EXCLUDED.last_post_date,
                updated_at     = EXCLUDED.updated_at;
    END LOOP;

    RETURN NULL;  -- AFTER 触发器返回值被忽略
END;
$$;

REVOKE ALL ON FUNCTION public.trg_tag_stats_inc_fn() FROM PUBLIC;

DROP TRIGGER IF EXISTS trg_tag_stats_inc ON public.post_tag;
CREATE TRIGGER trg_tag_stats_inc
    AFTER INSERT OR UPDATE OR DELETE
    ON public.post_tag
    FOR EACH ROW
    EXECUTE FUNCTION public.trg_tag_stats_inc_fn();

COMMENT ON FUNCTION public.trg_tag_stats_inc_fn() IS
    'trg_tag_stats_inc 的支撑函数：对受影响 tag 重算 tag_stats（支持 sedb.skip_tag_stats_trigger 跳过）';
COMMENT ON TRIGGER trg_tag_stats_inc ON public.post_tag IS
    'post_tag 增删改后增量维护 tag_stats（B6）；批量导入可跳过并统一刷新';

COMMIT;
