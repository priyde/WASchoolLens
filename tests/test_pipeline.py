"""Run with: python3 -m unittest discover tests"""

import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from config import AVERAGE_ID, AVERAGE_YEARS, DISTRICTS, YEARS  # noqa: E402
from process_data import METRICS, average_school, average_windows, parse_bound, tidy  # noqa: E402

SHARES = [m for m in METRICS if m not in ("enrollment", "ela_sgp", "math_sgp")]


def read(*parts):
    with open(os.path.join(ROOT, "data", *parts), encoding="utf-8") as f:
        return json.load(f)


class Rules(unittest.TestCase):
    def test_parse_bound(self):
        self.assertEqual(parse_bound("<4.3%"), (0.043, "<"))
        self.assertEqual(parse_bound("12.5%"), (0.125, None))
        self.assertEqual(parse_bound("0.5%"), (0.005, None))
        for text in ("N<10", "NULL", "None", None, ""):
            self.assertEqual(parse_bound(text), (None, None))

    def test_windows_skip_unpublished_newest_year(self):
        by_year = {y: {1: {"ela_prof": 0.5, "disc_rate": 0.01}} for y in YEARS}
        del by_year[YEARS[-1]][1]["disc_rate"]
        windows = average_windows(by_year)
        self.assertEqual(windows["ela_prof"], YEARS[-3:])
        self.assertEqual(windows["disc_rate"], YEARS[-4:-1])

    def test_average_school(self):
        a, b, c = AVERAGE_YEARS
        history = {
            a: {"name": "Old", "ela_prof": 0.4, "disc_rate": 0.01, "caps": {"disc_rate": "<"}},
            b: {"name": "Old", "ela_prof": 0.5, "math_prof": 0.3, "disc_rate": 0.03},
            c: {"name": "New", "ela_prof": 0.6, "disc_rate": 0.02},
        }
        out = average_school(history, {m: AVERAGE_YEARS for m in METRICS})
        self.assertEqual(out["name"], "New")
        self.assertEqual((out["ela_prof"], out["math_prof"], out["disc_rate"]), (0.5, 0.3, 0.02))
        self.assertEqual(out["caps"], {"disc_rate": "<"})
        self.assertEqual(out["years"], {"math_prof": 1})
        self.assertNotIn("sci_prof", out)


class PublishedData(unittest.TestCase):
    def test_files_and_ranges(self):
        index = read("index.json")
        self.assertEqual([y["id"] for y in index["years"]], YEARS[::-1])
        for district in index["districts"]:
            for view, count in district["school_counts"].items():
                schools = read(view, f"{district['slug']}.json")["schools"]
                self.assertEqual(len(schools), count)
                self.assertEqual(len({s["school_code"] for s in schools}), count)
                for s in schools:
                    for m in SHARES:
                        self.assertTrue(0 <= s.get(m, 0) <= 1, (view, s["name"], m, s.get(m)))

    def test_average_matches_yearly_files(self):
        index = read("index.json")
        for slug in DISTRICTS:
            years = {y: {s["school_code"]: s for s in read(y, f"{slug}.json")["schools"]} for y in YEARS}
            for s in read(AVERAGE_ID, f"{slug}.json")["schools"]:
                for m in METRICS:
                    window = index["average"]["other_windows"].get(m, AVERAGE_YEARS)
                    values = [years[y][s["school_code"]][m] for y in window
                              if m in years[y].get(s["school_code"], {})]
                    expected = tidy(m, sum(values) / len(values)) if values else None
                    self.assertEqual(s.get(m), expected, (s["name"], m))


if __name__ == "__main__":
    unittest.main()
