import pandas as pd
import ast
import json


# ==============================
# 1) Load Data
# ==============================

def load_data(file_path):
    return pd.read_csv(file_path)


# ==============================
# 2) Safe Helpers
# ==============================

def safe_parse_list(value):
    """
    Safely parse list-like values from CSV cells.
    Supports:
    - actual Python lists
    - JSON strings
    - Python literal strings
    - plain text fallback
    """
    if pd.isna(value):
        return []

    if isinstance(value, list):
        return value

    if isinstance(value, str):
        text = value.strip()

        if text.lower() in ["", "nan", "none", "null", "[]", "{}"]:
            return []

        try:
            parsed = json.loads(text)
            if isinstance(parsed, list):
                return parsed
            return [parsed]
        except Exception:
            try:
                parsed = ast.literal_eval(text)
                if isinstance(parsed, list):
                    return parsed
                return [parsed]
            except Exception:
                return [text]

    return []


def safe_int(value, default=0):
    if pd.isna(value):
        return default

    try:
        if isinstance(value, str):
            value = value.replace(",", "").strip()
            if value == "":
                return default
        return int(float(value))
    except Exception:
        return default


def binary_from_value(value):
    """
    Convert mixed values to 0/1.
    """
    if pd.isna(value):
        return 0

    text = str(value).strip().lower()

    if text in ["1", "true", "yes", "y", "present", "found"]:
        return 1

    if text in ["0", "false", "no", "n", "", "nan", "none", "null", "absent", "not found"]:
        return 0

    # any other non-empty value counts as present
    return 1


def row_text(row, columns):
    """
    Join text from multiple columns into one lowercase searchable string.
    """
    parts = []

    for col in columns:
        if col in row.index and pd.notna(row[col]):
            parts.append(str(row[col]).lower())

    return " ".join(parts)


# ==============================
# 3) Breach Features
# ==============================

def normalize_breach_count(value):
    """
    Map breach count into a normalized bucket 0-4.
    """
    count = safe_int(value, 0)

    if count <= 0:
        return 0
    if count == 1:
        return 1
    if count <= 3:
        return 2
    if count <= 5:
        return 3
    return 4


def detect_password_exposed(row):
    possible_cols = [
        "password_exposed",
        "exposed_password",
        "has_password_exposed",
        "passwords_exposed"
    ]

    for col in possible_cols:
        if col in row.index:
            return binary_from_value(row[col])

    return 0


def detect_email_exposed(row):
    possible_cols = [
        "email_exposed",
        "exposed_email",
        "has_email_exposed",
        "emails_exposed"
    ]

    for col in possible_cols:
        if col in row.index:
            return binary_from_value(row[col])

    return 0


def detect_phone_exposed(row):
    possible_cols = [
        "phone_exposed",
        "exposed_phone",
        "has_phone_exposed",
        "phones_exposed"
    ]

    for col in possible_cols:
        if col in row.index:
            return binary_from_value(row[col])

    return 0


# ==============================
# 4) External Platform Detection
# ==============================

def detect_github_flag(row):
    """
    Detect GitHub presence from all likely columns.
    """
    text = row_text(row, [
        "profile_link",
        "connection_websites",
        "bio",
        "headline",
        "skills",
        "search_term",
        "github",
        "github_url",
        "github_profile"
    ])

    return 1 if "github" in text else 0


def detect_twitter_flag(row):
    """
    Detect Twitter / X presence from all likely columns.
    """
    text = row_text(row, [
        "profile_link",
        "connection_websites",
        "bio",
        "headline",
        "skills",
        "search_term",
        "twitter",
        "twitter_url",
        "twitter_profile",
        "x_profile",
        "x_url"
    ])

    if "twitter.com" in text or "x.com" in text or "twitter" in text:
        return 1

    return 0


def detect_linkedin_flag(row):
    """
    Detect LinkedIn presence.
    This is intentionally strict on profile_link because your dataset already has LinkedIn profile URLs there.
    """
    if "profile_link" in row.index and pd.notna(row["profile_link"]):
        if "linkedin.com" in str(row["profile_link"]).lower():
            return 1

    text = row_text(row, [
        "urn",
        "connection_websites",
        "search_term",
        "linkedin",
        "linkedin_url",
        "linkedin_profile"
    ])

    if "linkedin.com" in text or "linkedin" in text:
        return 1

    return 0


def count_external_profiles(row):
    """
    Count social/public platform exposure.
    Counts:
    - GitHub
    - Twitter/X
    - LinkedIn
    - up to 3 extra websites from connection_websites
    """
    count = 0

    count += row["github_flag"]
    count += row["twitter_flag"]
    count += row["linkedin_flag"]

    if "connection_websites" in row.index:
        websites = safe_parse_list(row["connection_websites"])

        clean_sites = []
        for w in websites:
            w = str(w).strip().lower()
            if w and w not in clean_sites:
                clean_sites.append(w)

        count += min(len(clean_sites), 3)

    return count


# ==============================
# 5) Exposure Score
# ==============================

def compute_total_external_exposure_score(row):
    """
    Weighted exposure score.
    """
    score = 0

    score += row["breach_count_normalized"]
    score += row["password_exposed_flag"] * 3
    score += row["email_exposed_flag"] * 2
    score += row["phone_exposed_flag"] * 2
    score += min(row["external_profiles_count"], 4)

    return score


# ==============================
# 6) Build External Exposure Features
# ==============================

def build_external_exposure_features(file_path):
    df = load_data(file_path)

    # detect which breach count column exists
    breach_col = None
    for col in ["breach_count", "breaches", "num_breaches"]:
        if col in df.columns:
            breach_col = col
            break

    if breach_col is None:
        df["breach_count_normalized"] = 0
    else:
        df["breach_count_normalized"] = df[breach_col].apply(normalize_breach_count)

    df["password_exposed_flag"] = df.apply(detect_password_exposed, axis=1)
    df["email_exposed_flag"] = df.apply(detect_email_exposed, axis=1)
    df["phone_exposed_flag"] = df.apply(detect_phone_exposed, axis=1)

    df["github_flag"] = df.apply(detect_github_flag, axis=1)
    df["twitter_flag"] = df.apply(detect_twitter_flag, axis=1)
    df["linkedin_flag"] = df.apply(detect_linkedin_flag, axis=1)

    df["external_profiles_count"] = df.apply(count_external_profiles, axis=1)

    df["total_external_exposure_score"] = df.apply(
        compute_total_external_exposure_score,
        axis=1
    )

    return df


# ==============================
# 7) Main
# ==============================

if __name__ == "__main__":
    input_file = "technical_features_output.csv"

    result = build_external_exposure_features(input_file)
    result.to_csv("external_exposure_features_output.csv", index=False)

    print("Task 4.4 completed successfully.\n")

    preview_cols = [
        "profile_link",
        "breach_count_normalized",
        "password_exposed_flag",
        "email_exposed_flag",
        "phone_exposed_flag",
        "github_flag",
        "twitter_flag",
        "linkedin_flag",
        "external_profiles_count",
        "total_external_exposure_score"
    ]

    existing_preview_cols = [c for c in preview_cols if c in result.columns]
    print(result[existing_preview_cols].head(10))

    print("\nValue counts summary:")
    for col in ["github_flag", "twitter_flag", "linkedin_flag"]:
        if col in result.columns:
            print(f"\n{col}:")
            print(result[col].value_counts(dropna=False))