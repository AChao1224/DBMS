#!/usr/bin/env python3
"""Import Stack Exchange Data Dump XML files into PostgreSQL.

T-6 skeleton:
- The CLI contract is fixed here so the rest of the team can call it.
- `--help` and `--dry-run` work without lxml/psycopg installed.
- The actual streaming parse / COPY implementation lands in T-3 (task B4).
"""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

__version__ = "0.1.0"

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


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="import_dump.py",
        description=(
            "Import a Stack Exchange Data Dump site (XML files) into PostgreSQL. "
            "This is the T-6 CLI skeleton; the streaming loader is implemented in T-3."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  python etl/import_dump.py --help\n"
            "  python etl/import_dump.py --site-dir D:/data/stackexchange/dba --dry-run\n"
            "  python etl/import_dump.py --site-dir D:/data/stackexchange/dba \\\n"
            "      --dsn \"$SEDB_DSN\" --batch-size 5000\n\n"
            "Safety:\n"
            "  XML parsing must disable DTD and external entities (XXE prevention).\n"
            "  Raw dump data and connection strings must never be committed to Git."
        ),
    )
    parser.add_argument(
        "--site-dir",
        required=True,
        type=Path,
        help="Directory containing the extracted site XML files (e.g. Posts.xml, Users.xml).",
    )
    parser.add_argument(
        "--dsn",
        help="PostgreSQL connection string. Required unless --dry-run is used.",
    )
    parser.add_argument(
        "--batch-size",
        type=int,
        default=5000,
        help="Rows per batch / commit (default: 5000).",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Only inspect the site directory and print the planned files; do not connect to PostgreSQL.",
    )
    parser.add_argument(
        "--files",
        default="",
        help="Comma-separated subset of XML files to import, e.g. Posts.xml,Users.xml.",
    )
    parser.add_argument(
        "--log-level",
        default="INFO",
        choices=("DEBUG", "INFO", "WARNING", "ERROR"),
        help="Logging level (default: INFO).",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )
    return parser


def selected_files(raw: str) -> list[str]:
    return [item.strip() for item in raw.split(",") if item.strip()]


def inspect_site(site_dir: Path, files: list[str]) -> tuple[list[str], list[str], list[str]]:
    expected = list(CORE_XML_FILES) if not files else files
    present: list[str] = []
    missing: list[str] = []
    optional_present: list[str] = []

    for name in expected:
        path = site_dir / name
        if path.is_file():
            present.append(name)
        else:
            missing.append(name)

    for name in OPTIONAL_XML_FILES:
        if (site_dir / name).is_file():
            optional_present.append(name)

    return present, missing, optional_present


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    logging.basicConfig(
        level=getattr(logging, args.log_level),
        format="%(levelname)s %(name)s: %(message)s",
    )

    if args.batch_size <= 0:
        parser.error("--batch-size must be a positive integer")

    if not args.dry_run and not args.dsn:
        parser.error("--dsn is required unless --dry-run is used")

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

    LOG.error(
        "T-6 skeleton only: the streaming XML -> staging -> COPY implementation is task B4 (T-3). "
        "Use --dry-run to inspect the site directory for now."
    )
    return 2


if __name__ == "__main__":
    sys.exit(main())
