#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Import a Stack Exchange Data Dump site (XML files) into PostgreSQL.

B4 implementation:
- stream XML with lxml.iterparse (DTD / external entities disabled);
- COPY raw rows into stg_* tables;
- transform/validate into A's content schema and B's user schema;
- write one import_batch row, record counts, refresh C's derived layer;
- full reload: TRUNCATE core tables (CASCADE) and staging before loading.
  This guarantees a re-run never doubles rows.
- votes.post_id is allowed to contain 242 historical orphans in the provided
  bioacoustics dump; after loading, a NOT VALID FK is added (sql/025).
"""
from __future__ import annotations

import argparse
import logging
import os
import sys
import time
from datetime import datetime
from pathlib import Path

__version__ = "1.0.0"

CORE_XML_FILES = (
    "Posts.xml",
    "Users.xml",
    "Comments.xml",
    "Votes.xml",
    "Badges.xml",
    "PostHistory.xml",
    "PostLinks.xml",
    "Tags.xml",
)

OPTIONAL_XML_FILES = (
    "PostNotices.xml",
    "PostNoticeTypes.xml",
    "ReviewTasks.xml",
    "ReviewTaskTypes.xml",
    "ReviewTaskResults.xml",
    "CloseReasonTypes.xml",
    "PostTypes.xml",
    "LinkTypes.xml",
    "HistoryTypes.xml",
    "VoteTypes.xml",
)

LOG = logging.getLogger("import_dump")

# Staging table and (staging column, XML attribute) pairs.
FILE_SPECS = {
    "Users.xml": (
        "stg_users",
        (
            ("id", "Id"), ("reputation", "Reputation"),
            ("creation_date", "CreationDate"), ("display_name", "DisplayName"),
            ("last_access_date", "LastAccessDate"), ("views", "Views"),
            ("up_votes", "UpVotes"), ("down_votes", "DownVotes"),
            ("account_id", "AccountId"), ("about_me", "AboutMe"),
            ("location", "Location"), ("website_url", "WebsiteUrl"),
        ),
    ),
    "Posts.xml": (
        "stg_posts",
        (
            ("id", "Id"), ("post_type_id", "PostTypeId"),
            ("accepted_answer_id", "AcceptedAnswerId"), ("parent_id", "ParentId"),
            ("creation_date", "CreationDate"), ("score", "Score"),
            ("view_count", "ViewCount"), ("body", "Body"),
            ("owner_user_id", "OwnerUserId"),
            ("owner_display_name", "OwnerDisplayName"),
            ("last_editor_user_id", "LastEditorUserId"),
            ("last_editor_display_name", "LastEditorDisplayName"),
            ("last_edit_date", "LastEditDate"),
            ("last_activity_date", "LastActivityDate"), ("title", "Title"),
            ("answer_count", "AnswerCount"), ("comment_count", "CommentCount"),
            ("closed_date", "ClosedDate"),
            ("community_owned_date", "CommunityOwnedDate"),
            ("content_license", "ContentLicense"), ("tags", "Tags"),
        ),
    ),
    "Comments.xml": (
        "stg_comments",
        (
            ("id", "Id"), ("post_id", "PostId"), ("score", "Score"),
            ("text", "Text"), ("creation_date", "CreationDate"),
            ("user_display_name", "UserDisplayName"), ("user_id", "UserId"),
            ("content_license", "ContentLicense"),
        ),
    ),
    "Votes.xml": (
        "stg_votes",
        (
            ("id", "Id"), ("post_id", "PostId"),
            ("vote_type_id", "VoteTypeId"), ("creation_date", "CreationDate"),
            ("user_id", "UserId"), ("bounty_amount", "BountyAmount"),
        ),
    ),
    "Badges.xml": (
        "stg_badges",
        (
            ("id", "Id"), ("user_id", "UserId"), ("name", "Name"),
            ("date", "Date"), ("class", "Class"), ("tag_based", "TagBased"),
        ),
    ),
    "PostHistory.xml": (
        "stg_post_history",
        (
            ("id", "Id"), ("post_history_type_id", "PostHistoryTypeId"),
            ("post_id", "PostId"), ("revision_guid", "RevisionGUID"),
            ("creation_date", "CreationDate"), ("user_id", "UserId"),
            ("user_display_name", "UserDisplayName"), ("comment", "Comment"),
            ("text", "Text"), ("content_license", "ContentLicense"),
        ),
    ),
    "PostLinks.xml": (
        "stg_post_links",
        (
            ("id", "Id"), ("post_id", "PostId"),
            ("related_post_id", "RelatedPostId"),
            ("link_type_id", "LinkTypeId"), ("creation_date", "CreationDate"),
        ),
    ),
    "Tags.xml": (
        "stg_tags",
        (
            ("id", "Id"), ("tag_name", "TagName"), ("count", "Count"),
            ("excerpt_post_id", "ExcerptPostId"),
            ("wiki_post_id", "WikiPostId"),
        ),
    ),
}

STAGING_TABLES = (
    "stg_users", "stg_posts", "stg_comments", "stg_votes", "stg_badges",
    "stg_post_history", "stg_post_links", "stg_tags", "stg_post_tag",
    "stg_error",
)

# Transform SQL. The order matches dependencies; accepted_answer_id is set
# after all posts exist so C's trg_accept_answer_check can validate it.
TRANSFORM_SQL = (
    """
    INSERT INTO public.users
        (id, reputation, creation_date, display_name, last_access_date,
         views, up_votes, down_votes, account_id, about_me, location, website_url)
    SELECT
        id::bigint, reputation::integer, creation_date::timestamptz,
        display_name, NULLIF(last_access_date, '')::timestamptz,
        NULLIF(views, '')::integer, NULLIF(up_votes, '')::integer,
        NULLIF(down_votes, '')::integer, account_id::bigint,
        about_me, location, website_url
    FROM public.stg_users
    """,
    """
    INSERT INTO public.posts
        (id, post_type_id, accepted_answer_id, parent_id, creation_date,
         score, view_count, body, owner_user_id, owner_display_name,
         last_editor_user_id, last_editor_display_name, last_edit_date,
         last_activity_date, title, answer_count, comment_count,
         closed_date, community_owned_date, content_license)
    SELECT
        id::bigint, post_type_id::smallint, NULL,
        NULLIF(parent_id, '')::bigint, creation_date::timestamptz,
        score::integer, NULLIF(view_count, '')::integer, body,
        NULLIF(owner_user_id, '')::bigint, owner_display_name,
        NULLIF(last_editor_user_id, '')::bigint, last_editor_display_name,
        NULLIF(last_edit_date, '')::timestamptz,
        last_activity_date::timestamptz, title,
        NULLIF(answer_count, '')::integer, NULLIF(comment_count, '')::integer,
        NULLIF(closed_date, '')::timestamptz,
        NULLIF(community_owned_date, '')::timestamptz,
        NULLIF(content_license, '')
    FROM public.stg_posts
    """,
    """
    UPDATE public.posts AS p
    SET accepted_answer_id = s.accepted_answer_id::bigint
    FROM public.stg_posts AS s
    WHERE p.id = s.id::bigint
      AND s.accepted_answer_id IS NOT NULL
      AND s.accepted_answer_id <> ''
    """,
    """
    INSERT INTO public.tags (id, tag_name, count, excerpt_post_id, wiki_post_id)
    SELECT
        id::bigint, tag_name, count::integer,
        NULLIF(excerpt_post_id, '')::bigint, NULLIF(wiki_post_id, '')::bigint
    FROM public.stg_tags
    """,
    """
    INSERT INTO public.post_links
        (id, post_id, related_post_id, link_type_id, creation_date)
    SELECT
        id::bigint, post_id::bigint, related_post_id::bigint,
        link_type_id::smallint, creation_date::timestamptz
    FROM public.stg_post_links
    """,
    """
    INSERT INTO public.comments
        (id, post_id, score, text, creation_date, user_display_name,
         user_id, content_license)
    SELECT
        id::bigint, post_id::bigint, score::integer, text,
        creation_date::timestamptz, user_display_name,
        NULLIF(user_id, '')::bigint, NULLIF(content_license, '')
    FROM public.stg_comments
    """,
    """
    INSERT INTO public.votes
        (id, post_id, vote_type_id, creation_date, user_id, bounty_amount)
    SELECT
        id::bigint, post_id::bigint, vote_type_id::smallint,
        creation_date::timestamptz, NULLIF(user_id, '')::bigint,
        NULLIF(bounty_amount, '')::integer
    FROM public.stg_votes
    """,
    """
    INSERT INTO public.badges
        (id, user_id, name, date, class, tag_based)
    SELECT
        id::bigint, user_id::bigint, name, date::timestamptz,
        class::smallint, tag_based::boolean
    FROM public.stg_badges
    """,
    """
    INSERT INTO public.post_history
        (id, post_history_type_id, post_id, revision_guid, creation_date,
         user_id, user_display_name, comment, text, content_license)
    SELECT
        id::bigint, post_history_type_id::smallint, post_id::bigint,
        NULLIF(revision_guid, '')::uuid, creation_date::timestamptz,
        NULLIF(user_id, '')::bigint, user_display_name, comment, text,
        NULLIF(content_license, '')
    FROM public.stg_post_history
    """,
)

# Split Posts.Tags (2026 community mirror uses <t1><t2>, older dumps use t1|t2).
POST_TAG_SPLIT_SQL = """
WITH tokens AS (
    SELECT p.id::bigint AS post_id, btrim(m[1]) AS tag_name
    FROM public.stg_posts AS p
    CROSS JOIN LATERAL regexp_matches(p.tags, '<([^<>]+)>', 'g') AS m
    WHERE p.tags IS NOT NULL
      AND p.tags <> ''
      AND p.tags ~ '<[^<>]+>'
    UNION ALL
    SELECT p.id::bigint AS post_id, btrim(t) AS tag_name
    FROM public.stg_posts AS p
    CROSS JOIN LATERAL regexp_split_to_table(p.tags, '[|]') AS t
    WHERE p.tags IS NOT NULL
      AND p.tags <> ''
      AND p.tags !~ '<[^<>]+>'
)
INSERT INTO public.stg_post_tag (post_id, tag_name)
SELECT DISTINCT post_id::text, tag_name
FROM tokens
WHERE tag_name <> '';
"""

INSERT_POST_TAG_SQL = """
INSERT INTO public.post_tag (post_id, tag_id)
SELECT s.post_id::bigint, t.id
FROM public.stg_post_tag AS s
JOIN public.tags AS t ON t.tag_name = s.tag_name
ON CONFLICT DO NOTHING;
"""

INSERT_TAG_ERRORS_SQL = """
INSERT INTO public.stg_error
    (batch_id, source_file, row_id, error_type, error_message, raw_row)
SELECT %s, 'Posts.xml', s.post_id, 'tag_not_found', s.tag_name, to_jsonb(s)
FROM public.stg_post_tag AS s
WHERE NOT EXISTS (
    SELECT 1 FROM public.tags AS t WHERE t.tag_name = s.tag_name
);
"""

VOTES_FK_SQL = """
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conname = 'fk_votes_post'
          AND conrelid = 'public.votes'::regclass
    ) THEN
        ALTER TABLE public.votes
            ADD CONSTRAINT fk_votes_post
            FOREIGN KEY (post_id) REFERENCES public.posts (id)
            NOT VALID;
    END IF;
END $$;
"""

COUNT_CORE_SQL = """
SELECT
    (SELECT count(*) FROM public.users) +
    (SELECT count(*) FROM public.posts) +
    (SELECT count(*) FROM public.comments) +
    (SELECT count(*) FROM public.votes) +
    (SELECT count(*) FROM public.badges) +
    (SELECT count(*) FROM public.post_history) +
    (SELECT count(*) FROM public.post_links) +
    (SELECT count(*) FROM public.tags)
"""


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="import_dump.py",
        description=(
            "Import a Stack Exchange Data Dump site (XML files) into PostgreSQL. "
            "B4 implementation: staging tables -> typed core tables -> derived refresh."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  python etl/import_dump.py --help\n"
            "  python etl/import_dump.py --site-dir data/bioacoustics.stackexchange.com --dry-run\n"
            "  python etl/import_dump.py --site-dir data/bioacoustics.stackexchange.com \\\n"
            "      --dsn \"$SEDB_DSN\" --dump-release 2026-03-31 \\\n"
            "      --source-sha256 8cfd761b903981f755742539352c53d401e4b30be177c96ba37f083b83557000\n\n"
            "Notes:\n"
            "  * The actual run is a FULL RELOAD: core tables are TRUNCATE ... CASCADE,\n"
            "    then all 8 core XML files are reloaded. Re-running never doubles rows.\n"
            "  * --files is supported for --dry-run only; the actual run requires all 8 core files.\n"
            "  * XML parsing disables DTD and external entities.\n"
        ),
    )
    parser.add_argument("--site-dir", required=True, type=Path,
                        help="Directory containing extracted site XML files.")
    parser.add_argument("--dsn", default=os.environ.get("SEDB_DSN"),
                        help="PostgreSQL connection string (default: $SEDB_DSN). Required unless --dry-run.")
    parser.add_argument("--batch-size", type=int, default=5000,
                        help="Rows per progress/log batch (default: 5000).")
    parser.add_argument("--dry-run", action="store_true",
                        help="Inspect the site directory; do not connect to PostgreSQL.")
    parser.add_argument("--files", default="",
                        help="Comma-separated subset of XML files (dry-run only).")
    parser.add_argument("--dump-release", default="unknown",
                        help="Dump release/date recorded in import_batch (e.g. 2026-03-31).")
    parser.add_argument("--site-name", default="",
                        help="Site name recorded in import_batch (default: site-dir name).")
    parser.add_argument("--source-sha256", default="",
                        help="SHA-256 of the source .7z, recorded in import_batch.")
    parser.add_argument("--skip-refresh", action="store_true",
                        help="Do not call C's sp_refresh_* after loading.")
    parser.add_argument("--log-level", default="INFO",
                        choices=("DEBUG", "INFO", "WARNING", "ERROR"),
                        help="Logging level (default: INFO).")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def selected_files(raw: str) -> list[str]:
    return [item.strip() for item in raw.split(",") if item.strip()]


def inspect_site(site_dir: Path, files: list[str]) -> tuple[list[str], list[str], list[str]]:
    expected = list(CORE_XML_FILES) if not files else files
    present: list[str] = []
    missing: list[str] = []
    optional_present: list[str] = []
    for name in expected:
        (present if (site_dir / name).is_file() else missing).append(name)
    for name in OPTIONAL_XML_FILES:
        if (site_dir / name).is_file():
            optional_present.append(name)
    return present, missing, optional_present


def iter_rows(path: Path):
    """Stream <row> attributes; disable DTD/XXE; clear parsed nodes."""
    from lxml import etree

    # iterparse does not take an XMLParser instance; its security-related
    # options are passed directly.
    context = etree.iterparse(
        str(path),
        events=("start", "end"),
        resolve_entities=False,
        no_network=True,
        dtd_validation=False,
        load_dtd=False,
        huge_tree=True,
        recover=True,
    )
    _, root = next(context)
    for event, elem in context:
        if event == "end" and elem.tag == "row":
            attrs = dict(elem.attrib)
            elem.clear()
            root.clear()
            yield attrs


def load_staging(cur, path: Path, spec, batch_size: int) -> int:
    table, fields = spec
    columns = [col for col, _ in fields]
    attrs = [attr for _, attr in fields]
    sql = f"COPY public.{table} ({', '.join(columns)}) FROM STDIN"
    count = 0
    with cur.copy(sql) as copy:
        for row in iter_rows(path):
            copy.write_row(tuple(row.get(attr) for attr in attrs))
            count += 1
            if count % batch_size == 0:
                LOG.info("%s: %s rows staged", path.name, count)
    LOG.info("%s: %s rows staged", path.name, count)
    return count


def run_import(args) -> int:
    import psycopg

    site_dir: Path = args.site_dir
    selected = selected_files(args.files)
    if selected and set(selected) != set(CORE_XML_FILES):
        raise SystemExit("--files is only supported for --dry-run; the actual run requires all 8 core files")
    if not args.dsn:
        raise SystemExit("--dsn is required unless --dry-run is used")

    site_name = args.site_name or site_dir.name
    batch_name = f"{site_name}-{args.dump_release}-{datetime.now():%Y%m%dT%H%M%S}"
    started = time.time()
    conn = psycopg.connect(args.dsn)
    batch_id = None
    rows_read = 0
    rows_loaded = 0
    rows_rejected = 0

    try:
        # Batch row is committed outside the data transaction so a failed load
        # can still be recorded as failed.
        with conn.transaction():
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO public.import_batch
                        (batch_name, site, dump_release, source_file, source_sha256, status)
                    VALUES (%s, %s, %s, NULL, %s, 'running')
                    RETURNING id
                    """,
                    (batch_name, site_name, args.dump_release, args.source_sha256 or None),
                )
                batch_id = cur.fetchone()[0]

        with conn.transaction():
            with conn.cursor() as cur:
                cur.execute("SET LOCAL sedb.skip_tag_stats_trigger = 'on'")
                # A NOT VALID FK still checks newly inserted rows. Drop it for
                # the reload and recreate it after all votes (including the
                # 242 historical orphans) are loaded.
                cur.execute("ALTER TABLE public.votes DROP CONSTRAINT IF EXISTS fk_votes_post")
                cur.execute("TRUNCATE TABLE public.users CASCADE")
                cur.execute("TRUNCATE TABLE " + ", ".join(f"public.{t}" for t in STAGING_TABLES))
                rows_read = 0
                for fname, spec in FILE_SPECS.items():
                    rows_read += load_staging(cur, site_dir / fname, spec, args.batch_size)
                for sql in TRANSFORM_SQL:
                    cur.execute(sql)
                cur.execute(POST_TAG_SPLIT_SQL)
                cur.execute(INSERT_POST_TAG_SQL)
                cur.execute(INSERT_TAG_ERRORS_SQL, (batch_id,))
                cur.execute(VOTES_FK_SQL)
                if not args.skip_refresh:
                    cur.execute("SET LOCAL sedb.skip_tag_stats_trigger = 'off'")
                    cur.execute("CALL public.sp_refresh_tag_stats()")
                    cur.execute("CALL public.sp_refresh_tag_cooccurrence()")
                    cur.execute("CALL public.sp_refresh_user_activity()")
                cur.execute(COUNT_CORE_SQL)
                rows_loaded = cur.fetchone()[0]
                cur.execute("SELECT count(*) FROM public.stg_error WHERE batch_id = %s", (batch_id,))
                rows_rejected = cur.fetchone()[0]
                cur.execute("SELECT count(*) FROM public.post_tag")
                post_tag_count = cur.fetchone()[0]
                elapsed = time.time() - started
                note = (
                    f"files={len(FILE_SPECS)}; post_tag={post_tag_count}; "
                    f"rows_read={rows_read}; rows_loaded={rows_loaded}; "
                    f"rows_rejected={rows_rejected}; elapsed={elapsed:.2f}s"
                )

        with conn.transaction():
            with conn.cursor() as cur:
                cur.execute(
                    """
                    UPDATE public.import_batch
                    SET status = 'succeeded', rows_read = %s, rows_loaded = %s,
                        rows_rejected = %s, finished_at = now(), note = %s
                    WHERE id = %s
                    """,
                    (rows_read, rows_loaded, rows_rejected, note, batch_id),
                )
        LOG.info("import succeeded: %s", note)
        return 0
    except Exception as exc:
        LOG.error("import failed: %s", exc, exc_info=True)
        if batch_id is not None:
            try:
                with conn.transaction():
                    with conn.cursor() as cur:
                        cur.execute(
                            """
                            UPDATE public.import_batch
                            SET status = 'failed', finished_at = now(), note = %s
                            WHERE id = %s
                            """,
                            (str(exc)[:1000], batch_id),
                        )
            except Exception:
                LOG.error("could not record failed import_batch", exc_info=True)
        return 1
    finally:
        conn.close()


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    logging.basicConfig(
        level=getattr(logging, args.log_level),
        format="%(levelname)s %(name)s: %(message)s",
    )
    if args.batch_size <= 0:
        parser.error("--batch-size must be a positive integer")
    site_dir: Path = args.site_dir
    if not site_dir.is_dir():
        parser.error(f"--site-dir does not exist or is not a directory: {site_dir}")

    files = selected_files(args.files)
    present, missing, optional_present = inspect_site(site_dir, files)
    LOG.info("site directory: %s", site_dir)
    LOG.info("core files present: %s", ", ".join(present) if present else "(none)")
    LOG.info("core files missing: %s", ", ".join(missing) if missing else "(none)")
    LOG.info(
        "optional lookup/review files present: %s",
        ", ".join(optional_present) if optional_present else "(none)",
    )
    if args.dry_run:
        LOG.info("dry-run: no PostgreSQL connection, no rows imported")
        return 0
    if missing:
        parser.error(f"missing required core files: {', '.join(missing)}")
    return run_import(args)


if __name__ == "__main__":
    sys.exit(main())
