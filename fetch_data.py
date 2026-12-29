#!/usr/bin/env python3
"""Download the OSPI Report Card rows the dashboard needs from data.wa.gov.

Usage: python3 fetch_data.py [--force] [source ...]

Uses the public Socrata API (no key, standard library only). Rows are filtered on
the server to the districts in config.py and to the "All Students" group, so this
takes minutes instead of downloading several GB. Output: raw/<source>.json
(gitignored); process_data.py turns it into data/. Existing files are kept unless
--force is given.
"""

import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

from config import DISTRICTS, RAW_DIR, SOURCES

PAGE = 50000


def get(url, tries=5):
    for attempt in range(tries):
        try:
            with urllib.request.urlopen(url, timeout=180) as res:
                return json.load(res)
        except urllib.error.HTTPError as err:
            if err.code < 500 and err.code != 429:
                raise RuntimeError(f"{err.code} {err.read().decode()[:500]}") from err
            if attempt == tries - 1:
                raise
        except (urllib.error.URLError, TimeoutError):
            if attempt == tries - 1:
                raise
        time.sleep(2 ** attempt)


def fetch(source):
    codes = DISTRICTS.values()
    # Some datasets store DistrictCode as a number, others as text.
    listed = ",".join(str(c) if source.get("numeric_codes") else f"'{c}'" for c in codes)
    where = source["where"]
    if source.get("by_district", True):
        where = f"districtcode in ({listed}) and {where}"
    rows = []
    while True:
        query = urllib.parse.urlencode({
            "$select": ",".join(source["columns"]),
            "$where": where,
            "$order": ":id",
            "$limit": PAGE,
            "$offset": len(rows),
        })
        page = get(f"https://data.wa.gov/resource/{source['id']}.json?{query}")
        rows += page
        if len(page) < PAGE:
            return rows


def main(args):
    force = "--force" in args
    wanted = [a for a in args if a != "--force"] or list(SOURCES)
    os.makedirs(RAW_DIR, exist_ok=True)
    for name in wanted:
        path = os.path.join(RAW_DIR, f"{name}.json")
        if os.path.exists(path) and not force:
            print(f"{name}: kept {path}")
            continue
        rows = fetch(SOURCES[name])
        if not rows:
            raise SystemExit(f"{name}: no rows returned, check config.py")
        with open(path + ".tmp", "w", encoding="utf-8") as f:
            json.dump(rows, f)
        os.replace(path + ".tmp", path)
        print(f"{name}: {len(rows)} rows")


if __name__ == "__main__":
    main(sys.argv[1:])
