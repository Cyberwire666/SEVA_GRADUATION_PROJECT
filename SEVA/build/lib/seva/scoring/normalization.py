import pandas as pd
import ast
import json
import re


def clean_text(value):
    if pd.isna(value):
        return None
    if not isinstance(value, str):
        return value

    value = value.strip()

    # fix common encoding issues
    value = value.replace("Â·", "·")
    value = value.replace("â€™", "'")
    value = value.replace("â€", '"')
    value = value.replace("â€œ", '"')
    value = value.replace("â€\x9d", '"')
    value = value.replace("Ã¤", "ä")
    value = value.replace("Ã¶", "ö")
    value = value.replace("Ã¼", "ü")
    value = value.replace("ÃŸ", "ß")

    if value == "":
        return None

    return value


def to_int(value):
    if pd.isna(value):
        return None

    if isinstance(value, int):
        return value

    if isinstance(value, float):
        return int(value)

    if isinstance(value, str):
        value = value.strip()
        if value == "":
            return None
        value = re.sub(r"[^\d]", "", value)
        return int(value) if value else None

    return None


def to_bool(value):
    if pd.isna(value):
        return None

    if isinstance(value, bool):
        return value

    if isinstance(value, str):
        v = value.lower().strip()

        if v in ["true", "yes", "1"]:
            return True
        if v in ["false", "no", "0"]:
            return False

    return None


def parse_list(value):
    if pd.isna(value):
        return None

    if isinstance(value, list):
        return value

    if isinstance(value, str):
        value = value.strip()

        if value == "":
            return None

        try:
            parsed = ast.literal_eval(value)
            return parsed
        except Exception:
            return None

    return None


def normalize_dataset(df):
    df = df.copy()

    text_cols = [
        "search_term",
        "urn",
        "profile_link",
        "profile_id",
        "name",
        "first_name",
        "last_name",
        "location",
        "headline",
        "current_position",
        "current_company",
        "past_company_1",
        "past_company_2",
        "school_1",
        "school_2",
        "top_skill_1",
        "top_skill_2",
        "top_skill_3",
        "bio",
        "profile_photo",
        "banner_photo",
        "connection_email",
        "connection_street_address",
        "connection_birthday",
        "original_name",
        "original_email_guess",
    ]

    num_cols = [
        "id",
        "estimated_age",
        "followers",
        "connections",
        "mutuals",
    ]

    bool_cols = [
        "premium",
        "creator",
        "influencer",
        "open_to_work",
        "is_hiring",
        "is_connection",
    ]

    list_cols = [
        "experiences",
        "schools",
        "skills",
        "certifications",
        "languages",
        "emails_in_bio",
        "potential_emails",
        "connection_phone_numbers",
        "connection_websites",
    ]

    for col in text_cols:
        if col in df.columns:
            df[col] = df[col].apply(clean_text)

    for col in num_cols:
        if col in df.columns:
            df[col] = df[col].apply(to_int)

    for col in bool_cols:
        if col in df.columns:
            df[col] = df[col].apply(to_bool)

    for col in list_cols:
        if col in df.columns:
            df[col] = df[col].apply(parse_list)

    if "connection_created_at" in df.columns:
        df["connection_created_at"] = pd.to_datetime(
            df["connection_created_at"], errors="coerce"
        )

    # convert parsed lists/dicts to JSON strings so they save cleanly in CSV
    for col in list_cols:
        if col in df.columns:
            df[col] = df[col].apply(
                lambda x: json.dumps(x, ensure_ascii=False) if x is not None else None
            )

    return df