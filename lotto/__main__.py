"""Command line: python -m lotto [--days N | --from DATE --to DATE | --html FILE]"""
import argparse
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from . import fetcher, parser, storage

PH_TIME = timezone(timedelta(hours=8))


def main(argv=None):
    cli = argparse.ArgumentParser(prog="lotto", description="Collect PCSO lotto results.")
    cli.add_argument("--days", type=int, default=7, help="look back N days (default 7)")
    cli.add_argument("--from", dest="start", type=date.fromisoformat, help="YYYY-MM-DD")
    cli.add_argument("--to", dest="end", type=date.fromisoformat, help="YYYY-MM-DD")
    cli.add_argument("--html", help="import a results page saved from your browser")
    cli.add_argument("--out", default=".", help="folder to write into")
    args = cli.parse_args(argv)

    try:
        if args.html:
            html = Path(args.html).read_text(encoding="utf-8", errors="replace")
        else:
            end = args.end or datetime.now(PH_TIME).date()
            start = args.start or end - timedelta(days=args.days)
            if start > end:
                cli.error("start date is after end date")
            html = fetcher.fetch_html(start, end)
        records, rejected = parser.parse_html(html)
    except Exception as error:  # report cleanly and fail the scheduled run
        print(f"ERROR: {error}", file=sys.stderr)
        return 1

    for row in rejected:
        print(f"Skipped unreadable or unfinished row: {row}")
    if not records:
        print("ERROR: no results found; nothing was changed.", file=sys.stderr)
        return 1

    path = Path(args.out) / "data" / "results.csv"
    merged, changed = storage.merge(storage.load(path), records)
    storage.save(args.out, merged)
    print(f"{changed} new or updated draws; {len(merged)} stored in total.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
