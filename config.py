"""Districts, years and data.wa.gov datasets used by the pipeline."""

RAW_DIR = "raw"
OUTPUT_DIR = "data"

# Oldest to newest. When OSPI publishes a new year, add it here, and add any
# per-year dataset (discipline) to SOURCES.
YEARS = [
    "2014-15", "2015-16", "2016-17", "2017-18", "2018-19", "2019-20",
    "2020-21", "2021-22", "2022-23", "2023-24", "2024-25", "2025-26",
]
AVERAGE_ID = "avg3"
AVERAGE_YEARS = YEARS[-3:]

# Proficiency is a share of students tested. Below this participation rate the
# dashboard warns that the score may not represent the school.
LOW_PARTICIPATION = 0.8

# slug -> OSPI DistrictCode
DISTRICTS = {
    "lwsd": 17414, "bsd": 17405, "nsd": 17417, "isd": 17411,
    "sps": 17001, "shsd": 17412, "esd": 31015, "eps": 31002,
    "snosd": 31201, "rvsd": 17407, "rsd": 17403, "misd": 17400,
}

DISTRICT_NAMES = {
    "lwsd": "Lake Washington School District",
    "bsd": "Bellevue School District",
    "nsd": "Northshore School District",
    "isd": "Issaquah School District",
    "sps": "Seattle Public Schools",
    "shsd": "Shoreline School District",
    "esd": "Edmonds School District",
    "eps": "Everett School District",
    "snosd": "Snohomish School District",
    "rvsd": "Riverview School District",
    "rsd": "Renton School District",
    "misd": "Mercer Island School District",
}

_ALL = "studentgroup='All Students' and gradelevel='All Grades' and schoolcode is not null"

_ASSESSMENT = {
    "columns": [
        "schoolyear", "districtcode", "schoolcode", "testadministration", "testsubject",
        "percent_consistent_grade as pct", "percent_participation as participation",
        "dat_for_consistent_grade_level_knowledge_and_above_including_previously_passed_ as dat",
    ],
    "where": f"{_ALL} and testadministration in ('SBAC','WCAS')",
}

_DISCIPLINE = {
    "numeric_codes": True,
    "columns": ["schoolyear", "districtcode", "schoolcode", "disciplinerate"],
    "where": "student_group='All Students' and gradelevel='All' and schoolcode is not null",
}

# Dataset pages: https://data.wa.gov/d/<id>
SOURCES = {
    "enrollment": {
        "id": "rxjk-6ieq",
        "columns": [
            "schoolyear", "districtcode", "schoolcode", "schoolname",
            "districtorganizationid", "schoolorganizationid", "currentschooltype",
            "gradelevel", "all_students", "low_income", "asian", "white",
            "hispanic_latino_of_any_race", "black_african_american", "two_or_more_races",
            "english_language_learners", "students_with_disabilities", "highly_capable",
        ],
        "where": "schoolcode is not null",
    },
    # 2014-15 to 2016-17: older tests and column layout. percentmettestedonly has
    # the same denominator (students tested) as the later files.
    "assessment_2015_2017": {
        "id": "7a92-jdsy",
        "numeric_codes": True,
        "columns": [
            "schoolyear", "districtcode", "schoolcode", "testadministration", "testsubject",
            "percentmettestedonly as pct", "suppression as dat", "percent_no_score as no_score",
        ],
        "where": f"{_ALL} and testadministration in ('SBAC','MSPHSPE','EOC')",
    },
    "assessment_2018_2019": {"id": "6rue-47ak", **_ASSESSMENT},
    "assessment_fall_2021": {"id": "5ch8-ymne", **_ASSESSMENT},
    "assessment_2022_on": {"id": "9fjj-2374", **_ASSESSMENT},
    "growth_2015_2019": {
        "id": "ufi5-ki2f",
        "columns": ["schoolyear", "districtcode", "schoolcode", "subject", "mediansgp"],
        "where": _ALL,
    },
    "growth_2023_on": {
        "id": "xrwi-8mds",
        "columns": ["schoolyear", "districtcode", "schoolcode", "subject", "mediansgp"],
        "where": _ALL,
    },
    "sqss": {
        "id": "a8jp-e4w6",
        "columns": ["schoolyear", "districtcode", "schoolcode", "measure", "percent", "label"],
        "where": _ALL,
    },
    "graduation": {
        "id": "6mem-98mt",
        "columns": ["schoolyear", "districtcode", "schoolcode", "graduationrate", "graddat"],
        "where": "studentgroup='All Students' and cohort='Four Year' and schoolcode is not null",
    },
    # WaKIDS has no DistrictCode or SchoolCode; joined on organization ids instead.
    "wakids": {
        "id": "fmqr-vuub",
        "by_district": False,
        "columns": ["schoolyear", "districtorganizationid", "schoolorganizationid", "percent"],
        "where": "studentgroup='All Students' and measurevalue='6' and "
                 "measure='NumberofDomainsReadyforKindergarten' and schoolorganizationid is not null",
    },
    "discipline_2015_2022": {"id": "fwbr-3ker", **_DISCIPLINE},
    "discipline_2023": {"id": "ixvm-ww8s", **_DISCIPLINE},
    "discipline_2024": {"id": "sm68-769y", **_DISCIPLINE},
    "discipline_2025": {"id": "c9tq-ntbq", **_DISCIPLINE},
    # 2025-26 discipline was not published as of 2026-12-29.
}

# Caveats shown under the controls when a year is selected.
_OLD_SCIENCE = ("Science comes from the tests used before WCAS (MSP/HSPE, or the Biology "
                "end-of-course exam for high schools), so don't compare it with 2017-18 or later.")
YEAR_NOTES = {
    "2014-15": [_OLD_SCIENCE],
    "2015-16": [_OLD_SCIENCE],
    "2016-17": [_OLD_SCIENCE],
    "2019-20": ["Spring 2020 state tests were cancelled because of COVID-19. Attendance was also affected by the closures."],
    "2020-21": ["Scores are from tests delayed to fall 2021 and covered fewer students. Attendance reflects pandemic schooling."],
}
