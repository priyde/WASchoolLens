#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = ["openpyxl==3.1.5"]
# ///
"""Turn raw/*.json (from fetch_data.py) into the JSON files the dashboard reads.

Usage: uv run process_data.py

Output:
  data/index.json           years, districts, notes and what each year is missing
  data/<year>/<slug>.json   one district in one school year
  data/avg3/<slug>.json     the same shape, averaged over the latest three years

All sources are joined on DistrictCode + SchoolCode, not on school names.
"""

import json
import os
import re
import shutil
from collections import defaultdict

from config import (AVERAGE_ID, AVERAGE_YEARS, DISTRICT_NAMES, DISTRICTS, LOW_PARTICIPATION,
                    OUTPUT_DIR, RAW_DIR, SOURCES, YEAR_NOTES, YEARS)

FEEDERS_FILE = "FeederFlow.xlsx"
HELP_FILE = "HELP_Assessment_Data.xlsx"

COUNT_COLUMNS = {
    "frpl_pct": "low_income",
    "asian_pct": "asian",
    "white_pct": "white",
    "hispanic_pct": "hispanic_latino_of_any_race",
    "black_pct": "black_african_american",
    "multirace_pct": "two_or_more_races",
    "ell_pct": "english_language_learners",
    "sped_pct": "students_with_disabilities",
    "hc_pct": "highly_capable",
}
SCORE_METRICS = ["ela_prof", "math_prof", "sci_prof"]
GROWTH_METRICS = ["ela_sgp", "math_sgp"]
SQSS_METRICS = {
    "Regular Attendance": "attendance_pct",
    "Ninth Grade on Track": "ninth_on_track_pct",
    "Dual Credit": "dual_credit_pct",
}
METRICS = (["enrollment", *COUNT_COLUMNS] + SCORE_METRICS + GROWTH_METRICS
           + list(SQSS_METRICS.values()) + ["grad_4yr", "kg_ready_pct", "disc_rate"])
# How much detail to keep; everything else is a 0-1 share with 4 decimals.
DECIMALS = {"enrollment": 0, "ela_sgp": 1, "math_sgp": 1}

BAND_GRADES = {
    "Elementary": {"pre-kindergarten", "transition to kindergarten", "half-day kindergarten",
                   "kindergarten", "1st grade", "2nd grade", "3rd grade", "4th grade", "5th grade"},
    "Middle": {"6th grade", "7th grade", "8th grade"},
    "High": {"9th grade", "10th grade", "11th grade", "12th grade"},
}
# A level with a smaller share of the school's students than this is ignored. OSPI
# sometimes lists one or two students outside a school's real grades, which would
# turn an elementary school into a K-8. In 2024-25 those cases were 0.5% or less,
# and the smallest real level was 4.4%.
MIN_BAND_SHARE = 0.02


# ── helpers ─────────────────────────────────────────────────────────────────

def number(value):
    """Number from an API value; None for blanks, 'NULL', 'N<10' and the like."""
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def integer(value):
    n = number(value)
    return None if n is None else int(n)


def parse_bound(text):
    """'<4.3%' -> (0.043, '<'), '12.5%' -> (0.125, None), 'N<10' -> (None, None)."""
    match = re.fullmatch(r"\s*([<>]?)\s*(\d+(?:\.\d+)?)\s*%\s*", str(text or ""))
    if not match:
        return None, None
    return round(float(match[2]) / 100, 6), match[1] or None


def share_or_bound(share, note):
    """An exact 0-1 share if published, otherwise the privacy bound in `note`."""
    n = number(share)
    return (n, None) if n is not None else parse_bound(note)


def tidy(metric, value):
    digits = DECIMALS.get(metric, 4)
    return int(value + 0.5) if digits == 0 else round(value, digits)


def grade_types(grades, name):
    """(bands served, display label) from {grade: number of enrolled students}."""
    total = sum(grades.values())

    def served(wanted):
        count = sum(n for grade, n in grades.items() if grade in wanted)
        return count > 0 and count >= MIN_BAND_SHARE * total

    bands = [b for b, wanted in BAND_GRADES.items() if served(wanted)]
    if not bands:  # everything suppressed: guess from the name
        n = name.lower()
        bands = ["High" if "high" in n else "Middle" if "middle" in n else "Elementary"]
    if len(bands) == 1:
        return bands, bands[0]
    if bands == ["Elementary", "Middle"]:
        # Some districts keep 6th grade in elementary school.
        return bands, "K-8" if served({"7th grade", "8th grade"}) else "K-6"
    if bands == ["Middle", "High"]:
        return bands, "6-12"
    return ["Elementary", "Middle", "High"], "K-12"


# ── extraction: every function fills records[(year, district, school)] ───────

def load(name):
    with open(os.path.join(RAW_DIR, f"{name}.json"), encoding="utf-8") as f:
        return json.load(f)


def rows_of(prefix):
    for name in SOURCES:
        if name.startswith(prefix):
            yield from load(name)


def key_of(row):
    return row["schoolyear"], integer(row.get("districtcode")), integer(row.get("schoolcode"))


def put(records, key, metric, value, cap=None):
    """Store a metric for a school that is in that year's enrollment file."""
    rec = records.get(key)
    if rec is None or value is None:
        return
    rec[metric] = tidy(metric, value)
    if cap:
        rec.setdefault("caps", {})[metric] = cap


def read_enrollment(type_names):
    records, org_ids, grades = {}, {}, defaultdict(dict)
    for row in load("enrollment"):
        key = key_of(row)
        if None in key:
            continue
        total = number(row.get("all_students"))
        if not total:
            continue
        grade = row["gradelevel"].strip().lower()
        if grade != "all grades":
            grades[key][grade] = total
            continue
        if key in records:
            raise SystemExit(f"duplicate enrollment row for {key}")
        code = (row.get("currentschooltype") or "").strip()
        is_alt = bool(code) and code.upper() != "P"
        rec = {
            "school_code": key[2],
            "name": " ".join(row["schoolname"].split()),
            "is_alt": is_alt,
            "school_type_code": code if is_alt else None,
            "school_type_desc": type_names.get(code, "") if is_alt else None,
            "enrollment": int(total),
        }
        for metric, column in COUNT_COLUMNS.items():
            count = number(row.get(column))
            if count is not None:
                rec[metric] = tidy(metric, count / total)
        records[key] = rec
        org_ids[key[0], row["districtorganizationid"], row["schoolorganizationid"]] = key
    for key, rec in records.items():
        rec["types"], rec["type_label"] = grade_types(grades[key], rec["name"])
    return records, org_ids


def add_assessment(records):
    # Before WCAS (2017-18), science was MSP/HSPE, plus an end-of-course biology
    # exam in high school. Lower number wins when a school has both.
    tests = {("SBAC", "ELA"): ("ela_prof", 0), ("SBAC", "Math"): ("math_prof", 0),
             ("WCAS", "Science"): ("sci_prof", 0), ("MSPHSPE", "Science"): ("sci_prof", 1),
             ("EOC", "Biology"): ("sci_prof", 2)}
    best = {}
    for row in rows_of("assessment"):
        metric, priority = tests.get((row["testadministration"], row["testsubject"]), (None, 0))
        value, cap = share_or_bound(row.get("pct"), row.get("dat"))
        if metric is None or value is None:
            continue
        tested = number(row.get("participation"))
        if tested is None and number(row.get("no_score")) is not None:
            tested = 1 - number(row["no_score"])
        slot = (key_of(row), metric)
        if slot not in best or priority < best[slot][0]:
            best[slot] = (priority, value, cap, tested)
    for (key, metric), (_, value, cap, tested) in best.items():
        put(records, key, metric, value, cap)
        if key in records and tested is not None:
            records[key].setdefault("tested", {})[metric] = round(tested, 4)


def add_growth(records):
    metrics = {"English Language Arts": "ela_sgp", "Math": "math_sgp"}
    for row in rows_of("growth"):
        if row["subject"] in metrics:
            put(records, key_of(row), metrics[row["subject"]], number(row.get("mediansgp")))


def add_sqss(records):
    for row in rows_of("sqss"):
        metric = SQSS_METRICS.get(row["measure"])
        if metric:
            # For top/bottom ranges the label ('<4.3%') carries the bound.
            value, cap = parse_bound(row.get("label"))
            if not cap:
                value = number(row.get("percent"))
            put(records, key_of(row), metric, value, cap)


def add_graduation(records):
    for row in rows_of("graduation"):
        value, cap = share_or_bound(row.get("graduationrate"), row.get("graddat"))
        put(records, key_of(row), "grad_4yr", value, cap)


def add_wakids(records, org_ids):
    for row in rows_of("wakids"):
        key = org_ids.get((row["schoolyear"], row.get("districtorganizationid"),
                           row.get("schoolorganizationid")))
        put(records, key, "kg_ready_pct", number(row.get("percent")))


def add_discipline(records):
    for row in rows_of("discipline"):
        value, cap = parse_bound(row.get("disciplinerate"))
        put(records, key_of(row), "disc_rate", value, cap)


# ── averaging ───────────────────────────────────────────────────────────────

def average_windows(by_year):
    """Latest N published years per metric (N = len(AVERAGE_YEARS)).

    A metric OSPI hasn't released yet for the newest year uses the N years before."""
    windows = {}
    for metric in METRICS:
        published = [y for y in YEARS
                     if any(metric in rec for rec in by_year.get(y, {}).values())]
        windows[metric] = published[-len(AVERAGE_YEARS):]
    return windows


def average_school(history, windows):
    """Average one school's yearly records ({year: record}).

    Each year counts equally. Identity fields come from the latest year. 'years'
    lists metrics backed by fewer years than the window. A privacy bound is used
    as the value for its year, and the average is marked as a bound too ('~' when
    both upper and lower bounds went in)."""
    latest = history[max(history)]
    out = {k: v for k, v in latest.items() if k not in METRICS and k not in ("caps", "tested")}
    caps, years, tested = {}, {}, {}
    for metric, window in windows.items():
        used = [history[y] for y in window if metric in history.get(y, {})]
        if not used:
            continue
        out[metric] = tidy(metric, sum(rec[metric] for rec in used) / len(used))
        signs = {rec["caps"][metric] for rec in used if metric in rec.get("caps", {})}
        if signs:
            caps[metric] = signs.pop() if len(signs) == 1 else "~"
        if len(used) < len(window):
            years[metric] = len(used)
        rates = [rec["tested"][metric] for rec in used if metric in rec.get("tested", {})]
        if rates:
            tested[metric] = round(sum(rates) / len(rates), 4)
    for key, value in (("caps", caps), ("years", years), ("tested", tested)):
        if value:
            out[key] = value
    return out


def for_output(rec):
    """Keep the participation rate only where the dashboard warns about it."""
    out = {k: v for k, v in rec.items() if k != "tested"}
    low = {m: v for m, v in rec.get("tested", {}).items() if v < LOW_PARTICIPATION}
    if low:
        out["low_tested"] = low
    return out


# ── reference workbooks and output ──────────────────────────────────────────

def read_workbooks():
    import openpyxl
    book = openpyxl.load_workbook(HELP_FILE, read_only=True, data_only=True)
    type_names = {str(r[0]).strip(): str(r[1]).strip()
                  for r in book["SchoolTypeCodes"].iter_rows(min_row=2, values_only=True) if r[0]}
    feeders = {}
    book = openpyxl.load_workbook(FEEDERS_FILE, read_only=True, data_only=True)
    for slug in DISTRICTS:
        feeders[slug] = []
        if slug.upper() not in book.sheetnames:
            print(f"{slug}: no feeder sheet")
            continue
        rows = book[slug.upper()].iter_rows(values_only=True)
        header = next(rows)
        chains = []
        for values in rows:
            row = dict(zip(header, values))
            if not any(v is not None for v in values):
                continue
            chain = {}
            for part, code, title in (("elem", "ElemSchoolCode", "Elementary School"),
                                      ("ms", "MSSchoolCode", "Middle School"),
                                      ("hs", "HSSchoolCode", "High School")):
                chain[f"{part}_code"] = integer(row.get(code))
                chain[part] = str(row.get(title) or "").strip()
            chain["note"] = str(row.get("Notes") or "").strip() or None
            chains.append(chain)
        feeders[slug] = chains
    return type_names, feeders


def name_chains(chains, district, records):
    """Use OSPI's most recent name for each school in a feeder chain."""
    names = {key[2]: records[key]["name"] for key in sorted(records) if key[1] == district}
    for chain in chains:
        for part in ("elem", "ms", "hs"):
            chain[part] = names.get(chain[f"{part}_code"], chain[part])


def write_json(path, payload, list_keys=()):
    """Compact JSON with one list item per line, so data updates diff well."""
    os.makedirs(os.path.dirname(path), exist_ok=True)

    def dump(value):
        return json.dumps(value, ensure_ascii=False, separators=(",", ":"))

    parts = []
    for key, value in payload.items():
        if key in list_keys and value:
            body = "[\n" + ",\n".join(dump(v) for v in value) + "\n]"
        else:
            body = dump(value)
        parts.append(f"{dump(key)}:{body}")
    with open(path, "w", encoding="utf-8") as f:
        f.write("{\n" + ",\n".join(parts) + "\n}\n")


def main():
    type_names, feeders = read_workbooks()
    records, org_ids = read_enrollment(type_names)
    add_assessment(records)
    add_growth(records)
    add_sqss(records)
    add_graduation(records)
    add_wakids(records, org_ids)
    add_discipline(records)

    by_year, history = defaultdict(dict), defaultdict(dict)
    for (year, district, school), rec in records.items():
        by_year[year][district, school] = rec
        history[district, school][year] = rec
    if set(by_year) != set(YEARS):
        raise SystemExit(f"years in the data {sorted(by_year)} differ from config.py")

    windows = average_windows(by_year)
    # Only schools still open in the newest year are averaged.
    views = {**by_year, AVERAGE_ID: {k: average_school(history[k], windows)
                                     for k in by_year[YEARS[-1]]}}

    shutil.rmtree(OUTPUT_DIR, ignore_errors=True)
    counts = {slug: {} for slug in DISTRICTS}
    for slug, district in DISTRICTS.items():
        name_chains(feeders[slug], district, records)
        for view, schools in views.items():
            listed = sorted((for_output(r) for (d, _), r in schools.items() if d == district),
                            key=lambda r: (r["name"], r["school_code"]))
            counts[slug][view] = len(listed)
            write_json(os.path.join(OUTPUT_DIR, view, f"{slug}.json"), {
                "district": DISTRICT_NAMES[slug], "slug": slug, "year": view,
                "schools": listed, "feeder_chains": feeders[slug],
            }, ("schools", "feeder_chains"))

    write_json(os.path.join(OUTPUT_DIR, "index.json"), {
        "average": {
            "id": AVERAGE_ID, "years": AVERAGE_YEARS,
            # Metrics whose latest three published years are not AVERAGE_YEARS.
            "other_windows": {m: w for m, w in windows.items() if w != AVERAGE_YEARS},
        },
        "years": [{
            "id": y, "notes": YEAR_NOTES.get(y, []),
            "missing": [m for m in METRICS if not any(m in r for r in by_year[y].values())],
        } for y in reversed(YEARS)],
        "districts": [{"slug": s, "district": DISTRICT_NAMES[s], "district_code": c,
                       "school_counts": counts[s]} for s, c in DISTRICTS.items()],
    }, ("years", "districts"))
    for y in YEARS + [AVERAGE_ID]:
        print(y, len(views[y]), "schools")


if __name__ == "__main__":
    main()
