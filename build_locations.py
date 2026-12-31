#!/usr/bin/env python3
"""Build locations.json (the Map tab's school positions) from OSPI's school map file.

Usage: python3 build_locations.py WashingtonStatePublicSchools.csv

Download the CSV from "Washington State Public Schools" (OSPI) on geo.wa.gov.
Run this after process_data.py. Schools are matched on SchoolCode. Schools that are
in data/ but not in the CSV are listed so they can be checked.
"""

import csv
import json
import os
import sys

from config import DISTRICTS, OUTPUT_DIR, YEARS

OUTPUT_FILE = "locations.json"

# OSPI gives two positions: the building, and one looked up from the address. They
# were over 1 km apart for these schools on 2026-12-31, so each was checked by hand.
# code: (position to use, address to show)
CHECKED = {
    5308: ("address", None),   # Jing Mei: moved to 12300 Main St in August 2023
    3224: ("address", None),   # Puesta del Sol: now at 301 151st Pl NE
    5735: ("address", None),   # Everett Virtual Academy: online school, office address
    2462: ("building", "7735 25th Ave NW, Seattle, WA 98117"),             # Loyal Heights
    3122: ("building", "19030 72nd Ave W, Lynnwood, WA 98036"),            # Lynndale
    3185: ("building", "2000 200th Pl SW, Lynnwood, WA 98036"),            # Early Childhood Center
    5958: ("building", "11605 132nd Ave NE, Kirkland, WA 98034"),          # WANIC
    1547: ("building", "More than one campus. Check with the school."),    # Middle College
}


def distance_km(a, b):
    return (((a[0] - b[0]) * 111.2) ** 2 + ((a[1] - b[1]) * 75.0) ** 2) ** 0.5


def main(path):
    ours = {}
    for year in YEARS:
        for slug in DISTRICTS:
            with open(os.path.join(OUTPUT_DIR, year, f"{slug}.json"), encoding="utf-8") as f:
                for school in json.load(f)["schools"]:
                    ours[school["school_code"]] = (school["name"], year)

    out = {}
    with open(path, encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            code = int(row["SchoolCode"]) if row["SchoolCode"].strip().isdigit() else None
            if code not in ours:
                continue
            points = {}
            for kind, lat, lon in (("building", "BldgLatitude", "BldgLongitude"),
                                   ("address", "GeoCoded_Y", "GeoCoded_X")):
                try:
                    point = (round(float(row[lat]), 6), round(float(row[lon]), 6))
                except ValueError:
                    continue
                if 45 < point[0] < 49.1 and -125 < point[1] < -116:  # inside Washington
                    points[kind] = point
            use, address = CHECKED.get(code, ("building", None))
            point = points.get(use) or points.get("building") or points.get("address")
            if not point:
                continue
            if code not in CHECKED and len(points) == 2 and distance_km(*points.values()) > 1:
                print(f"CHECK: {ours[code][0]} ({code}) has two positions over 1 km apart")
            out[code] = [*point, address or " ".join(row["PhysicalAddress"].split())]

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        f.write("{\n" + ",\n".join(
            f'"{code}":{json.dumps(out[code], ensure_ascii=False, separators=(",", ":"))}'
            for code in sorted(out)) + "\n}\n")

    newest = [name for code, (name, year) in ours.items() if year == YEARS[-1] and code not in out]
    older = [name for code, (name, year) in ours.items() if year != YEARS[-1] and code not in out]
    print(f"{len(out)} schools written to {OUTPUT_FILE}")
    print(f"{len(newest)} current schools without a position: {newest}")
    print(f"{len(older)} closed or older schools without a position")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    main(sys.argv[1])
