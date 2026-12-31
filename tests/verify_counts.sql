-- ============================================================================
-- owner : B
-- task  : B4（行数核对）
-- file  : tests/verify_counts.sql
-- data  : bioacoustics.stackexchange.com / 2026-03-31 社区镜像
-- notes:
--   1. 期望值来自 B2/C1/A2 的真实 dump 剖析，以及本次 ETL 的 import_batch。
--   2. 若换站点/版本，先更新本文件顶部期望值，再重新执行。
--   3. 检查“最新批次”必须 succeeded；失败批次保留在 import_batch 作为历史。
-- ============================================================================

DO $$
DECLARE
    r record;
    latest record;
BEGIN
    FOR r IN
        SELECT 'users' AS table_name, 3874 AS expected, count(*) AS actual FROM public.users
        UNION ALL SELECT 'posts', 1859, count(*) FROM public.posts
        UNION ALL SELECT 'comments', 1700, count(*) FROM public.comments
        UNION ALL SELECT 'votes', 11069, count(*) FROM public.votes
        UNION ALL SELECT 'badges', 4786, count(*) FROM public.badges
        UNION ALL SELECT 'post_history', 4688, count(*) FROM public.post_history
        UNION ALL SELECT 'post_links', 112, count(*) FROM public.post_links
        UNION ALL SELECT 'tags', 206, count(*) FROM public.tags
        UNION ALL SELECT 'post_tag', 1596, count(*) FROM public.post_tag
    LOOP
        IF r.expected <> r.actual THEN
            RAISE EXCEPTION 'count mismatch: % expected %, got %',
                r.table_name, r.expected, r.actual;
        END IF;
        RAISE NOTICE 'PASS: % = %', r.table_name, r.actual;
    END LOOP;

    SELECT id, status, rows_read, rows_loaded, rows_rejected
    INTO latest
    FROM public.import_batch
    ORDER BY id DESC
    LIMIT 1;

    IF latest.status IS DISTINCT FROM 'succeeded' THEN
        RAISE EXCEPTION 'latest import_batch is %, expected succeeded (id=%)',
            latest.status, latest.id;
    END IF;
    IF latest.rows_read <> 28294 OR latest.rows_loaded <> 28294 OR latest.rows_rejected <> 0 THEN
        RAISE EXCEPTION 'latest import_batch counts unexpected: read=%, loaded=%, rejected=%',
            latest.rows_read, latest.rows_loaded, latest.rows_rejected;
    END IF;

    IF (SELECT count(*) FROM public.stg_error WHERE batch_id = latest.id) <> 0 THEN
        RAISE EXCEPTION 'latest batch has stg_error rows';
    END IF;

    IF NOT EXISTS (SELECT 1 FROM public.users WHERE id = -1 AND account_id = -1) THEN
        RAISE EXCEPTION 'Community sentinel (-1/-1) missing';
    END IF;

    IF (SELECT count(*) FROM public.votes v
        LEFT JOIN public.posts p ON p.id = v.post_id
        WHERE p.id IS NULL) <> 242 THEN
        RAISE EXCEPTION 'expected 242 votes.post_id historical orphans';
    END IF;

    RAISE NOTICE 'ALL COUNT CHECKS PASSED';
END $$;
