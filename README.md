# WASchoolLens

**See every school clearly. Compare what matters.**

WASchoolLens is an independent dashboard for comparing Washington State public schools side by side: test scores, student growth, milestones, discipline, demographics, and a first-of-its-kind **K-12 Pathways** view that maps each child's journey from kindergarten through graduation.

All data comes directly from the [OSPI Washington State Report Card](https://ospi.k12.wa.us/data-reporting/data-portal) (published via [data.wa.gov](https://data.wa.gov)).

> WASchoolLens is not affiliated with OSPI or any school district.

---


## Coverage

12 districts: Lake Washington, Bellevue, Northshore, Issaquah, Seattle, Shoreline, Edmonds, Everett, Snohomish, Riverview, Renton and Mercer Island. School years 2014-15 to 2025-26.

The **Data year** menu switches between single years and the three-year average, which is the default.

**Rank by** picks ELA or Math as the subject that orders schools. Each table has a **Columns** menu; Science and Enrollment start hidden in Test scores, and choices are remembered in the browser.

The Leaderboard ranks only the districts listed here, and leaves out test scores with under 80% participation.

---

## Dashboard tabs

| Tab | What it shows |
|---|---|
| Test scores | ELA / Math / Science proficiency (SBA & WCAS) |
| Growth (SGP) | Median Student Growth Percentile vs. statewide peers |
| Milestones | KG readiness, attendance, 9th on track, dual credit, 4-year graduation |
| Discipline | Exclusionary suspension / expulsion rates |
| Demographics | Enrollment, FRPL (low income), race/ethnicity, ELL, SpEd, HC |
| Score vs. FRPL | Scatter showing which schools out/under-perform their demographics |
| K-12 Pathways | Every feeder chain (Elem to Middle to High) as one comparable row |

Every metric column has a hover tooltip explaining what it means and citing its exact data source. An "Abbreviation guide" panel (collapsed by default) covers all terms used.

---

## Project structure

```
index.html, contact.html    the site (vanilla JS, no build step)
config.py                   districts, years, data.wa.gov dataset ids, notes per year
fetch_data.py               data.wa.gov API -> raw/ (not committed)
process_data.py             raw/ + the two workbooks -> data/
FeederFlow.xlsx             feeder chains, one sheet per district (none for Renton)
HELP_Assessment_Data.xlsx   OSPI school type codes and data notes
data/index.json             years, districts, notes, what each year is missing
data/<year>/<slug>.json     one district in one school year
data/avg3/<slug>.json       the three-year average
tests/                      checks on the pipeline and the committed data
```

## Run and update

```
python3 -m http.server                 # view at http://localhost:8000
python3 fetch_data.py --force          # download again
uv run process_data.py                 # rebuild data/
python3 -m unittest discover tests
```

When OSPI publishes a new year, add it to `YEARS` in `config.py`. Discipline has one dataset per year, so add its id to `SOURCES`; 2025-26 discipline was not out on 2026-12-29.

---

## License

All rights reserved. This repository has no open source license, so no permission is granted to copy, modify, or redistribute this code or its content without permission from the author.

Source data is public information published by Washington State OSPI.

(c) 2026 Priyank A Deshmukh.
