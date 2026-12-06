import pandas as pd
import re
import html
from langdetect import detect, LangDetectException


# ==========================================
# 1. LOAD DATA
# ==========================================

df = pd.read_csv(
    "data/processed/arbeitsagentur_jobs_processed.csv"
)


# ==========================================
# 2. TEXT CLEANING
# ==========================================

def clean_html(text):

    if pd.isna(text):
        return ""

    text = re.sub(r"<[^>]+>", " ", str(text))
    text = html.unescape(text)

    return re.sub(r"\s+", " ", text).strip()


# ==========================================
# 3. LANGUAGE DETECTION
# ==========================================

def detect_language(description):

    text = clean_html(description)

    if len(text) < 50:
        return "unknown"

    try:
        return detect(text[:5000])

    except LangDetectException:
        return "unknown"


df["detected_language"] = df["description"].apply(
    detect_language
)


# ==========================================
# 4. DATASET OVERVIEW
# ==========================================

print("\n========== DATASET OVERVIEW ==========")

print("Total jobs:", len(df))

print("Unique companies:", df["company"].nunique())

print("Unique job IDs:", df["job_id"].nunique())


# ==========================================
# 5. DATA QUALITY
# ==========================================

print("\n========== DATA QUALITY ==========")

print("\nMissing values:")
print(df.isnull().sum())

print("\nEmpty descriptions:")

empty_descriptions = (
    df["description"]
    .fillna("")
    .str.strip()
    .eq("")
    .sum()
)

print(empty_descriptions)

print("\nDuplicate job IDs:")
print(df["job_id"].duplicated().sum())

print("\nMissing company names:")
print(df["company"].isnull().sum())

print("\nMissing locations:")
print(df["location"].isnull().sum())


# ==========================================
# 6. LANGUAGES
# ==========================================

print("\n========== LANGUAGES ==========")

print(df["detected_language"].value_counts())


# ==========================================
# 7. LOCATIONS
# ==========================================

print("\n========== LOCATIONS ==========")

print(
    df["location"]
    .value_counts()
    .head(20)
)


# ==========================================
# 8. HOME OFFICE
# ==========================================

print("\n========== HOME OFFICE ==========")

print(
    df["home_office_possible"]
    .value_counts(dropna=False)
)


# ==========================================
# 9. CONTRACT DURATION
# ==========================================

print("\n========== CONTRACT DURATION ==========")

print(
    df["contract_duration"]
    .value_counts(dropna=False)
    .head(15)
)


# ==========================================
# 10. WORK SCHEDULES
# ==========================================

print("\n========== WORK SCHEDULES ==========")

print(
    df["work_schedules"]
    .value_counts()
    .head(15)
)


# ==========================================
# 11. TECHNICAL KEYWORDS
# ==========================================

print("\n========== TECHNICAL KEYWORDS ==========")

keywords = [
    "python",
    "machine learning",
    "deep learning",
    "artificial intelligence",
    "computer vision",
    "data science",
    "software engineer",
    "automation",
    "robotics",
    "NLP",
    "SQL",
    "cloud",
    "TensorFlow",
    "PyTorch",
    "Java",
    "C++",
    "Docker",
    "Kubernetes"
]

for keyword in keywords:

    matches = df[
        df["description"]
        .str.contains(
            re.escape(keyword),
            case=False,
            na=False
        )
    ]

    print(f"{keyword}: {len(matches)}")


# ==========================================
# 12. SAMPLE ENGLISH JOBS
# ==========================================

print("\n========== SAMPLE ENGLISH JOBS ==========")

english_jobs = df[
    df["detected_language"] == "en"
]

print(
    english_jobs[
        ["title", "company", "location", "url"]
    ]
    .head(15)
    .to_string(index=False)
)


# ==========================================
# 13. ENGLISH JOBS BY LOCATION
# ==========================================

print("\n========== ENGLISH JOBS BY LOCATION ==========")

print(
    english_jobs["location"]
    .value_counts()
    .to_string()
)
print("\n========== JOBS BY COUNTRY ==========")

import json

country_counts = {}

for countries in df["countries"].dropna():

    parsed_countries = json.loads(countries)

    for country in parsed_countries:
        country_counts[country] = (
            country_counts.get(country, 0) + 1
        )

print(
    pd.Series(country_counts)
    .sort_values(ascending=False)
)

# ==========================================
# GERMANY-ONLY DATASET
# ==========================================

germany_jobs = df[
    df["countries"].apply(
        lambda value: (
            "DEUTSCHLAND" in json.loads(value)
            if pd.notna(value)
            else False
        )
    )
]

print("\nGermany-based jobs:", len(germany_jobs))