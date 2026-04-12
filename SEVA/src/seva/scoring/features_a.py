from __future__ import annotations

import ast
import math
from pathlib import Path
from typing import Any

import pandas as pd


def _is_missing(value: Any) -> bool:
    return pd.isna(value) or value in ("", "[]", "{}", "null", "None")


def _parse_listlike(value: Any) -> list[Any]:
    if _is_missing(value):
        return []
    if isinstance(value, list):
        return value
    if isinstance(value, tuple):
        return list(value)
    if isinstance(value, str):
        text = value.strip()
        if not text:
            return []
        try:
            parsed = ast.literal_eval(text)
            if isinstance(parsed, list):
                return parsed
            if parsed is None:
                return []
            return [parsed]
        except Exception:
            return [text]
    return [value]


def _count_listlike(value: Any) -> int:
    return len(_parse_listlike(value))


def _word_count(value: Any) -> int:
    if _is_missing(value):
        return 0
    return len(str(value).strip().split())


def _normalize_ratio(value: float, max_value: float) -> float:
    if max_value <= 0:
        return 0.0
    value = max(0.0, min(float(value), float(max_value)))
    return round(value / max_value, 4)


def _bucket_count(value: Any, buckets: list[tuple[int | float, str]]) -> str:
    try:
        num = float(value)
    except Exception:
        num = 0.0
    for upper, label in buckets:
        if num <= upper:
            return label
    return buckets[-1][1]


def _location_specificity(location: Any) -> tuple[int, float]:
    if _is_missing(location):
        return 0, 0.0
    parts = [p.strip() for p in str(location).split(",") if p.strip()]
    level = min(len(parts), 4)
    return level, _normalize_ratio(level, 4)


def _bool_flag(value: Any) -> int:
    if isinstance(value, bool):
        return int(value)
    if _is_missing(value):
        return 0
    text = str(value).strip().lower()
    return int(text in {"true", "1", "yes", "y"})


def _build_employee_key(df: pd.DataFrame) -> pd.Series:
    profile_id = (
        df["profile_id"] if "profile_id" in df.columns
        else pd.Series(index=df.index, dtype=object)
    )
    urn = (
        df["urn"] if "urn" in df.columns
        else pd.Series(index=df.index, dtype=object)
    )
    name = (
        df["name"] if "name" in df.columns
        else pd.Series(index=df.index, dtype=object)
    )

    employee_key = (
        profile_id.fillna(urn)
        .fillna(name)
        .astype(str)
        .str.strip()
    )

    return employee_key


def _remove_headless_records(df: pd.DataFrame) -> pd.DataFrame:
    employee_key = _build_employee_key(df)

    mask_missing = employee_key.isna() | (employee_key == "") | (employee_key.str.lower() == "nan")
    mask_headless = employee_key.str.lower() == "headless"

    df = df[~(mask_missing | mask_headless)].copy()
    df = df.reset_index(drop=True)
    return df


def _remove_duplicate_records(df: pd.DataFrame) -> pd.DataFrame:
    employee_key = _build_employee_key(df)
    df = df.copy()
    df["__employee_key_tmp__"] = employee_key

    # remove duplicate employees, keep first occurrence
    df = df.drop_duplicates(subset="__employee_key_tmp__", keep="first").copy()

    df = df.drop(columns="__employee_key_tmp__")
    df = df.reset_index(drop=True)
    return df


def _clean_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    # remove completely empty rows
    df = df.dropna(how="all").copy()

    # remove ugly unnamed columns from CSV exports
    df = df.loc[:, ~df.columns.astype(str).str.startswith("Unnamed")]

    # strip spaces from column names
    df.columns = [str(col).strip() for col in df.columns]

    # remove repeated header rows inside data
    for key_col in ["profile_id", "urn", "name"]:
        if key_col in df.columns:
            df = df[df[key_col].astype(str).str.strip().str.lower() != key_col.lower()]

    # remove rows with no real employee identity
    df = _remove_headless_records(df)

    # remove duplicate employee rows
    df = _remove_duplicate_records(df)

    df = df.reset_index(drop=True)
    return df


def _read_clean_csv(path: str | Path) -> pd.DataFrame:
    df = pd.read_csv(path, skip_blank_lines=True)
    return _clean_dataframe(df)


def build_identity_features(df: pd.DataFrame) -> pd.DataFrame:
    identity = pd.DataFrame()
    identity["employee_key"] = _build_employee_key(df)

    identity["has_first_name"] = df["first_name"].apply(lambda x: int(not _is_missing(x)))
    identity["has_last_name"] = df["last_name"].apply(lambda x: int(not _is_missing(x)))
    identity["has_full_name"] = (
        (identity["has_first_name"] == 1) & (identity["has_last_name"] == 1)
    ).astype(int)

    identity["has_profile_photo"] = df["profile_photo"].apply(lambda x: int(not _is_missing(x)))
    identity["has_banner_photo"] = df["banner_photo"].apply(lambda x: int(not _is_missing(x)))

    loc = df["location"].apply(_location_specificity)
    identity["location_specificity_level"] = loc.apply(lambda x: x[0])
    identity["location_specificity_score"] = loc.apply(lambda x: x[1])

    identity["school_count"] = df.apply(
        lambda row: max(
            _count_listlike(row.get("schools")),
            int(not _is_missing(row.get("school_1"))) + int(not _is_missing(row.get("school_2"))),
        ),
        axis=1,
    )
    identity["certification_count"] = df["certifications"].apply(_count_listlike)
    identity["language_count"] = df["languages"].apply(_count_listlike)

    identity["bio_word_count"] = df["bio"].apply(_word_count)
    identity["bio_richness_score"] = identity["bio_word_count"].apply(
        lambda x: _normalize_ratio(x, 200)
    )

    identity["experience_count"] = df["experiences"].apply(_count_listlike)
    identity["experience_richness_score"] = identity["experience_count"].apply(
        lambda x: _normalize_ratio(x, 15)
    )

    identity["has_estimated_age"] = df["estimated_age"].apply(lambda x: int(not pd.isna(x)))

    identity["identity_exposure_raw"] = (
        identity["has_full_name"] * 1.0
        + identity["has_profile_photo"] * 1.0
        + identity["has_banner_photo"] * 0.5
        + identity["location_specificity_score"] * 1.0
        + identity["school_count"].clip(upper=3) * 0.5
        + identity["certification_count"].clip(upper=5) * 0.2
        + identity["language_count"].clip(upper=4) * 0.25
        + identity["bio_richness_score"] * 1.0
        + identity["experience_richness_score"] * 1.0
        + identity["has_estimated_age"] * 0.5
    )

    identity["identity_exposure_score"] = identity["identity_exposure_raw"].apply(
        lambda x: round(min(x / 7.0, 1.0), 4)
    )

    return identity


def build_contact_features(df: pd.DataFrame) -> pd.DataFrame:
    contact = pd.DataFrame()
    contact["employee_key"] = _build_employee_key(df)

    contact["has_direct_email"] = df["connection_email"].apply(lambda x: int(not _is_missing(x)))
    contact["emails_in_bio_count"] = df["emails_in_bio"].apply(_count_listlike)
    contact["potential_email_count"] = df["potential_emails"].apply(_count_listlike)
    contact["has_phone_number"] = df["connection_phone_numbers"].apply(
        lambda x: int(_count_listlike(x) > 0)
    )
    contact["phone_count"] = df["connection_phone_numbers"].apply(_count_listlike)
    contact["has_website"] = df["connection_websites"].apply(
        lambda x: int(_count_listlike(x) > 0)
    )
    contact["website_count"] = df["connection_websites"].apply(_count_listlike)
    contact["has_street_address"] = df["connection_street_address"].apply(
        lambda x: int(not _is_missing(x))
    )
    contact["has_birthday"] = df["connection_birthday"].apply(
        lambda x: int(not _is_missing(x))
    )

    contact["contact_surface_raw"] = (
        contact["has_direct_email"] * 2.0
        + contact["emails_in_bio_count"].clip(upper=3) * 1.0
        + contact["potential_email_count"].clip(upper=5) * 0.3
        + contact["has_phone_number"] * 2.0
        + contact["website_count"].clip(upper=3) * 0.5
        + contact["has_street_address"] * 1.5
        + contact["has_birthday"] * 1.5
    )

    contact["contact_surface_score"] = contact["contact_surface_raw"].apply(
        lambda x: round(min(x / 8.0, 1.0), 4)
    )

    return contact


def build_social_features(df: pd.DataFrame) -> pd.DataFrame:
    social = pd.DataFrame()
    social["employee_key"] = _build_employee_key(df)

    social["followers"] = pd.to_numeric(df["followers"], errors="coerce").fillna(0)
    social["connections"] = pd.to_numeric(df["connections"], errors="coerce").fillna(0)
    social["mutuals"] = pd.to_numeric(df["mutuals"], errors="coerce").fillna(0)

    social["followers_bucket"] = social["followers"].apply(
        lambda x: _bucket_count(
            x,
            [(100, "low"), (500, "medium"), (2000, "high"), (math.inf, "very_high")]
        )
    )

    social["connections_bucket"] = social["connections"].apply(
        lambda x: _bucket_count(
            x,
            [(100, "low"), (500, "medium"), (2000, "high"), (math.inf, "very_high")]
        )
    )

    social["followers_score"] = social["followers"].apply(
        lambda x: _normalize_ratio(math.log1p(x), math.log1p(5000))
    )
    social["connections_score"] = social["connections"].apply(
        lambda x: _normalize_ratio(math.log1p(x), math.log1p(5000))
    )
    social["mutuals_score"] = social["mutuals"].apply(
        lambda x: _normalize_ratio(math.log1p(x), math.log1p(500))
    )

    social["is_creator"] = df["creator"].apply(_bool_flag)
    social["is_influencer"] = df["influencer"].apply(_bool_flag)
    social["is_premium"] = df["premium"].apply(_bool_flag)

    social["social_reach_raw"] = (
        social["followers_score"] * 1.5
        + social["connections_score"] * 1.5
        + social["mutuals_score"] * 0.5
        + social["is_creator"] * 0.5
        + social["is_influencer"] * 1.0
        + social["is_premium"] * 0.25
    )

    social["social_reach_score"] = social["social_reach_raw"].apply(
        lambda x: round(min(x / 4.75, 1.0), 4)
    )

    return social


def run_member3_feature_engineering(
    normalized_csv: str | Path,
    quality_csv: str | Path | None = None,
    output_dir: str | Path = "data/outputs/member3",
) -> dict[str, Path]:
    normalized_df = _read_clean_csv(normalized_csv)
    quality_df = _read_clean_csv(quality_csv) if quality_csv else None

    if quality_df is not None and "profile_id" in quality_df.columns:
        quality_df = quality_df.drop_duplicates(subset="profile_id", keep="first")

        normalized_df = normalized_df.merge(
            quality_df[["profile_id", "completeness", "quality_status"]],
            on="profile_id",
            how="left",
            suffixes=("", "_quality"),
        )

    # clean again after merge just in case
    normalized_df = _clean_dataframe(normalized_df)

    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    identity = build_identity_features(normalized_df).drop_duplicates(subset="employee_key", keep="first")
    contact = build_contact_features(normalized_df).drop_duplicates(subset="employee_key", keep="first")
    social = build_social_features(normalized_df).drop_duplicates(subset="employee_key", keep="first")

    identity_path = output_path / "identity_features.csv"
    contact_path = output_path / "contact_features.csv"
    social_path = output_path / "social_features.csv"

    identity.to_csv(identity_path, index=False)
    contact.to_csv(contact_path, index=False)
    social.to_csv(social_path, index=False)

    return {
        "identity_features": identity_path,
        "contact_features": contact_path,
        "social_features": social_path,
    }


if __name__ == "__main__":
    run_member3_feature_engineering(
        normalized_csv="normalized_employees.csv",
        quality_csv="quality_flags.csv",
        output_dir="member3_outputs",
    )