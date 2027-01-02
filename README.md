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

The Leaderboard ranks only the districts listed here. Test scores with under 80% participation are left out of the Leaderboard, and get no rank number or Top/Lowest card in the other tabs.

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
| Leaderboard | Top and bottom schools across all covered districts |
| Map | Where each school is, colored by a chosen metric, with details and directions |

Every metric column has a hover tooltip explaining what it means and citing its exact data source. An "Abbreviation guide" panel (collapsed by default) covers all terms used.

---

## Project structure

```
index.html, contact.html    the site (vanilla JS, no build step)
config.py                   districts, years, data.wa.gov dataset ids, notes per year
fetch_data.py               data.wa.gov API -> raw/ (not committed)
process_data.py             raw/ + the two workbooks -> data/
build_locations.py          OSPI school map CSV -> locations.json
locations.json              latitude, longitude and address by school code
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
python3 build_locations.py WashingtonStatePublicSchools.csv   # only when schools open or move
```

When OSPI publishes a new year, add it to `YEARS` in `config.py`. Discipline has one dataset per year, so add its id to `SOURCES`; 2025-26 discipline was not out on 2026-12-29.

---

## Data notes & methodology

- **Proficiency**: the share of students *tested* who met grade-level standard on the Smarter Balanced Assessment (ELA/Math, grades 3-8 and 10) and WCAS (Science, grades 5, 8 and 11). WA-AIM alternate assessment results are excluded. Versions of this dashboard before December 2026 showed the share of students *expected* to test, so scores can differ, most of all in high school science.
- **Participation**: scores where fewer than 80% of expected students took the test are marked with a warning sign and are not ranked, because the students who tested may not represent the whole school.
- **Three-year average**: each year counts equally. A mark such as "2y" means fewer years were available. A metric not yet published for the newest year uses the latest three published years.
- **Older years**: science before 2017-18 comes from earlier tests (MSP/HSPE and the Biology end-of-course exam), so it should not be compared with later years. Spring 2020 tests were cancelled, and 2020-21 scores are from tests delayed to fall 2021.
- **SGP**: median Student Growth Percentile, grades 4-8. 1-33 = low growth, 34-66 = typical, 67-99 = high growth.
- **KG Ready%**: WaKIDS, percent of kindergartners ready in all 6 developmental domains. Reporting the language and literacy domains is optional for districts, which can affect this number.
- **Attendance%**: SQSS Regular Attendance, percent of students with fewer than 2 absences per month.
- **Graduation**: Four-Year adjusted cohort rate.
- **Grade levels**: taken from OSPI enrollment by grade. A level with under 2% of a school's students is ignored, because OSPI sometimes lists one or two students outside a school's real grades. K-6 schools count as both Elementary and Middle in the filters.
- **Join key**: sources are joined on `DistrictCode` and `SchoolCode`, not school names. WaKIDS has neither, so it is joined through the organization ids in the enrollment data.
- **Map locations**: OSPI's Washington State Public Schools file (geo.wa.gov), matched on `SchoolCode`. A few positions that OSPI lists inconsistently were checked by hand; see `build_locations.py`. The map uses [Leaflet](https://leafletjs.com) and [OpenStreetMap](https://www.openstreetmap.org/copyright) and does not show attendance boundaries.
- **Privacy suppression**: OSPI hides small student groups (N<10) and caps very high or low values. These appear as dashes or as limits (≤ / ≥) in the dashboard.
- **Feeder chains**: sourced from official district feeder pattern documents and boundary maps. Where an elementary school's boundary is split between two middle or high schools, each path is a separate row with a note. K-12 Pathways always use the current patterns, whichever year is selected.

---

## License

All rights reserved. This repository has no open source license, so no permission is granted to copy, modify, or redistribute this code or its content without permission from the author.

Source data is public information published by Washington State OSPI.

(c) 2026 Priyank A Deshmukh.
