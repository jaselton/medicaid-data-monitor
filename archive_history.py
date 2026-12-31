"""Read public catalog capture metadata without changing the monitor baseline."""
import argparse
import json
import os
from datetime import datetime, timezone
from itertools import islice
from pathlib import Path

CATALOGS = {
    "cms": "https://data.medicaid.gov/api/1/metastore/schemas/dataset/items",
    "hhs": "https://opendata.hhs.gov/api/v1/datasets",
}


def lookup(catalog):
    from wayback import WaybackClient, WaybackSession

    target = CATALOGS[catalog]
    with WaybackSession(timeout=20, retries=1) as session:
        session.trust_env = False
        with WaybackClient(session=session) as client:
            records = client.search(target, match_type="exact", filter_field="statuscode:200",
                                    limit=-10)
            captures = [
                {"timestamp": r.timestamp.isoformat(), "archive_url": r.view_url,
                 "original": r.original, "index_digest": r.digest}
                for r in islice(records, 10)
                if r.statuscode == 200 and r.original == target
            ]
    captures.sort(key=lambda r: r["timestamp"], reverse=True)
    return {"catalog": catalog, "url": target,
            "checked_at": datetime.now(timezone.utc).isoformat(),
            "status": "captures_found" if captures else "no_exact_captures",
            "captures": captures}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("catalog", choices=CATALOGS)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.out.exists():
        parser.error("Choose a new output path")
    try:
        result = lookup(args.catalog)
    except ImportError:
        parser.error("Install requirements-archive.txt in a separate environment")
    except Exception as exc:
        parser.exit(1, f"Archive lookup failed ({type(exc).__name__}). No report written.\n")
    os.umask(0o077)
    try:
        with args.out.open("x", encoding="utf-8") as out:
            print(json.dumps(result, indent=2), file=out)
    except OSError as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
