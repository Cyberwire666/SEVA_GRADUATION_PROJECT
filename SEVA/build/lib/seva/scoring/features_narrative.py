import pandas as pd
import ast
import json
import re


# ==============================
# 1. Load Data
# ==============================

def load_data(input_file):
    return pd.read_csv(input_file)


# ==============================
# 2. Safe Parsing Helpers
# ==============================

def safe_parse_list(value):
    """
    Convert JSON-like string/list cell into Python list safely.
    Returns [] if parsing fails.
    """
    if pd.isna(value):
        return []

    if isinstance(value, list):
        return value

    if isinstance(value, str):
        text = value.strip()

        if not text or text.lower() in ["nan", "none", "null"]:
            return []

        try:
            return json.loads(text)
        except Exception:
            try:
                return ast.literal_eval(text)
            except Exception:
                return []

    return []


def count_non_empty_text_fields(*values):
    count = 0
    for v in values:
        if pd.notna(v) and str(v).strip() and str(v).strip().lower() not in ["nan", "none", "null", "[]", "{}"]:
            count += 1
    return count


def text_length_score(*values):
    total_length = 0
    for v in values:
        if pd.notna(v):
            s = str(v).strip()
            if s.lower() not in ["nan", "none", "null"]:
                total_length += len(s)
    return total_length


# ==============================
# 3. Feature Functions
# ==============================

def get_experience_count(experiences):
    parsed = safe_parse_list(experiences)
    return len(parsed)


def get_prior_company_count(row):
    count = 0

    for col in ["past_company_1", "past_company_2"]:
        if col in row.index:
            val = row[col]
            if pd.notna(val) and str(val).strip():
                count += 1

    # fallback using experiences if past_company columns are weak
    exp_list = safe_parse_list(row.get("experiences", None))
    company_names = set()

    for item in exp_list:
        if isinstance(item, dict):
            company = item.get("company") or item.get("company_name") or item.get("companyTitle")
            if company and str(company).strip():
                company_names.add(str(company).strip().lower())

    count = max(count, max(0, len(company_names) - 1))  # exclude current company approximately
    return count


def detect_recent_job_change(experiences):
    """
    Heuristic:
    If there are 2+ experiences, assume job mobility exists.
    If there is one current role only, not a recent change.
    """
    parsed = safe_parse_list(experiences)

    if len(parsed) >= 2:
        return 1

    return 0


def get_education_richness(row):
    score = 0

    for col in ["school_1", "school_2"]:
        if col in row.index:
            val = row[col]
            if pd.notna(val) and str(val).strip():
                score += 1

    schools = safe_parse_list(row.get("schools", None))
    score = max(score, len(schools))

    return score


def get_certification_count(certifications):
    parsed = safe_parse_list(certifications)
    return len(parsed)


def get_language_count(languages):
    parsed = safe_parse_list(languages)
    return len(parsed)


def get_multilingual_flag(languages):
    return 1 if get_language_count(languages) >= 2 else 0


def get_personal_site_flag(connection_websites):
    websites = safe_parse_list(connection_websites)
    return 1 if len(websites) > 0 else 0


def get_project_reference_flag(bio, headline, skills):
    combined = " ".join([
        str(bio) if pd.notna(bio) else "",
        str(headline) if pd.notna(headline) else "",
        str(skills) if pd.notna(skills) else ""
    ]).lower()

    project_keywords = [
        "project", "projects", "portfolio", "github", "stack overflow",
        "open source", "research", "publication", "paper", "built", "developed"
    ]

    return 1 if any(k in combined for k in project_keywords) else 0


def get_narrative_richness_score(row):
    """
    Weighted heuristic score for how much public narrative material exists.
    """
    score = 0

    experience_count = get_experience_count(row.get("experiences"))
    education_richness = get_education_richness(row)
    certification_count = get_certification_count(row.get("certifications"))
    language_count = get_language_count(row.get("languages"))
    personal_site_flag = get_personal_site_flag(row.get("connection_websites"))
    project_flag = get_project_reference_flag(
        row.get("bio"),
        row.get("headline"),
        row.get("skills")
    )

    # bio richness
    bio_len = text_length_score(row.get("bio"))
    if bio_len >= 40:
        score += 2
    elif bio_len > 0:
        score += 1

    # headline richness
    headline_len = text_length_score(row.get("headline"))
    if headline_len >= 20:
        score += 1

    # experiences
    if experience_count >= 4:
        score += 3
    elif experience_count >= 2:
        score += 2
    elif experience_count == 1:
        score += 1

    # education
    if education_richness >= 2:
        score += 2
    elif education_richness == 1:
        score += 1

    # certifications
    if certification_count >= 3:
        score += 2
    elif certification_count >= 1:
        score += 1

    # languages
    if language_count >= 3:
        score += 2
    elif language_count >= 2:
        score += 1

    # websites / project refs
    score += personal_site_flag
    score += project_flag

    return score


def get_pretextability_score(row):
    """
    Approximate attacker usefulness score based on narrative detail.
    """
    score = 0

    score += min(get_prior_company_count(row), 3)
    score += min(get_experience_count(row.get("experiences")), 3)
    score += min(get_education_richness(row), 2)
    score += min(get_certification_count(row.get("certifications")), 2)
    score += get_multilingual_flag(row.get("languages"))
    score += get_personal_site_flag(row.get("connection_websites"))
    score += get_project_reference_flag(
        row.get("bio"),
        row.get("headline"),
        row.get("skills")
    )
    score += detect_recent_job_change(row.get("experiences"))

    return score


# ==============================
# 4. Build Narrative Features
# ==============================

def build_narrative_features(input_file):
    df = load_data(input_file)

    df["experience_count"] = df["experiences"].apply(get_experience_count)
    df["prior_company_count"] = df.apply(get_prior_company_count, axis=1)
    df["recent_job_change_flag"] = df["experiences"].apply(detect_recent_job_change)
    df["education_richness_score"] = df.apply(get_education_richness, axis=1)
    df["certification_count"] = df["certifications"].apply(get_certification_count)
    df["language_count"] = df["languages"].apply(get_language_count)
    df["multilingual_flag"] = df["languages"].apply(get_multilingual_flag)
    df["personal_site_flag"] = df["connection_websites"].apply(get_personal_site_flag)

    df["project_reference_flag"] = df.apply(
        lambda row: get_project_reference_flag(
            row.get("bio"),
            row.get("headline"),
            row.get("skills")
        ),
        axis=1
    )

    df["narrative_richness_score"] = df.apply(get_narrative_richness_score, axis=1)
    df["pretextability_score"] = df.apply(get_pretextability_score, axis=1)

    return df


# ==============================
# 5. Main
# ==============================

if __name__ == "__main__":
    input_file = "role_features_output.csv"

    result = build_narrative_features(input_file)
    result.to_csv("narrative_features_output.csv", index=False)

    print("Task 4.2 completed successfully.")
    print(result[[
        "name",
        "headline",
        "experience_count",
        "prior_company_count",
        "recent_job_change_flag",
        "education_richness_score",
        "certification_count",
        "language_count",
        "multilingual_flag",
        "personal_site_flag",
        "project_reference_flag",
        "narrative_richness_score",
        "pretextability_score"
    ]].head(10))