import json
import pandas as pd


REQUIRED_FIELDS = [
    "id",
    "name",
    "first_name",
    "last_name",
    "profile_link",
    "current_position",
    "current_company",
]


def completeness_score(row):
    total = len(row)
    filled = row.count()
    return filled / total if total > 0 else 0


def missing_required(row):
    missing = 0
    for col in REQUIRED_FIELDS:
        if pd.isna(row.get(col)):
            missing += 1
    return missing


def is_headless(row):
    profile_id = str(row.get("profile_id", "")).lower()
    name = str(row.get("name", "")).lower()
    link = str(row.get("profile_link", "")).lower()

    if "headless" in profile_id:
        return True
    if "linkedin member" in name:
        return True
    if "headless" in link:
        return True

    return False


def is_suspected_non_person(row):
    search_term = str(row.get("search_term", "")).lower()
    name = str(row.get("name", "")).lower()
    headline = str(row.get("headline", "")).lower()
    original_name = str(row.get("original_name", "")).lower()

    combined = f"{search_term} {name} {headline} {original_name}"

    suspicious_terms = [
        "analyzing-historical-stock",
        "extracting and visualizing stock data",
        "entirely automated",
        "stock price",
        "some job interview challenges",
        "fleet api pricing",
    ]

    for term in suspicious_terms:
        if term in combined:
            return True

    return False


def possible_duplicate_flags(df):
    duplicate_link = pd.Series(False, index=df.index)
    duplicate_profile_id = pd.Series(False, index=df.index)

    if "profile_link" in df.columns:
        duplicate_link = df["profile_link"].duplicated(keep=False)
        duplicate_link = duplicate_link & df["profile_link"].notna()

    if "profile_id" in df.columns:
        duplicate_profile_id = df["profile_id"].duplicated(keep=False)
        duplicate_profile_id = duplicate_profile_id & df["profile_id"].notna()

    return duplicate_link | duplicate_profile_id


def assign_quality_status(row):
    if row["is_headless"] or row["is_suspected_non_person"]:
        return "review"

    if row["missing_required"] >= 3:
        return "low_quality"

    if row["completeness"] < 0.40:
        return "low_quality"

    if row["is_possible_duplicate"]:
        return "review"

    return "good"


def quality_flags(df):
    df = df.copy()

    df["completeness"] = df.apply(completeness_score, axis=1)
    df["missing_required"] = df.apply(missing_required, axis=1)
    df["is_headless"] = df.apply(is_headless, axis=1)
    df["is_suspected_non_person"] = df.apply(is_suspected_non_person, axis=1)
    df["is_possible_duplicate"] = possible_duplicate_flags(df)
    df["quality_status"] = df.apply(assign_quality_status, axis=1)

    return df


def build_data_quality_report(df):
    report = {
        "total_rows": int(len(df)),
        "good_rows": int((df["quality_status"] == "good").sum()),
        "review_rows": int((df["quality_status"] == "review").sum()),
        "low_quality_rows": int((df["quality_status"] == "low_quality").sum()),
        "headless_rows": int(df["is_headless"].sum()),
        "suspected_non_person_rows": int(df["is_suspected_non_person"].sum()),
        "possible_duplicate_rows": int(df["is_possible_duplicate"].sum()),
        "rows_missing_required_3_or_more": int((df["missing_required"] >= 3).sum()),
        "average_completeness": float(df["completeness"].mean()),
    }

    return report