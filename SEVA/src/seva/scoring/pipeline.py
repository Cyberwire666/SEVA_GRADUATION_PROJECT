from __future__ import annotations

import json
import re
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd

from .schema import load_schema, validate_basic_types, validate_required_columns
from .normalization import normalize_dataset
from .quality import build_data_quality_report, quality_flags
from .features_a import build_contact_features, build_identity_features, build_social_features
from .features_role import build_role_features
from .features_narrative import build_narrative_features
from .features_technical import build_technical_features
from .features_external import build_external_exposure_features


@dataclass
class ScoringArtifacts:
    project_root: Path
    config_root: Path
    company_name: str
    company_output_dir: Path
    intermediate_dir: Path
    final_dir: Path


def _project_root() -> Path:
    return Path(__file__).resolve().parents[3]


def _extract_company_name(input_csv: str) -> str:
    stem = Path(input_csv).stem.strip().lower()
    known_suffixes = [
        "_staff_enriched", "_employees_enriched", "_employee_enriched", "_enriched",
        "_employees", "_employee", "_staff", "_dataset", "_profiles",
        "_linkedin_profiles", "_company_profiles",
    ]
    for suffix in known_suffixes:
        if stem.endswith(suffix):
            stem = stem[:-len(suffix)]
            break
    stem = re.sub(r"[^a-zA-Z0-9_-]+", "_", stem).strip("_").lower()
    return stem or "unknown_company"


def _build_employee_key(df: pd.DataFrame) -> pd.Series:
    profile_id = df["profile_id"] if "profile_id" in df.columns else pd.Series(index=df.index, dtype=object)
    urn = df["urn"] if "urn" in df.columns else pd.Series(index=df.index, dtype=object)
    name = df["name"] if "name" in df.columns else pd.Series(index=df.index, dtype=object)
    employee_key = profile_id.fillna(urn).fillna(name).astype(str).str.strip()
    return employee_key.replace({"": None, "nan": None, "None": None})


def _ensure_employee_key(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    if "employee_key" not in out.columns:
        out["employee_key"] = _build_employee_key(out)
    return out


def _dedupe_on_employee_key(df: pd.DataFrame) -> pd.DataFrame:
    out = _ensure_employee_key(df)
    out = out.dropna(subset=["employee_key"]).copy()
    out = out.drop_duplicates(subset=["employee_key"], keep="first").copy()
    return out


def _numeric_series(df: pd.DataFrame, col: str) -> pd.Series:
    if col not in df.columns:
        return pd.Series(0, index=df.index, dtype=float)
    return pd.to_numeric(df[col], errors="coerce").fillna(0.0)


def _boolish_series(df: pd.DataFrame, col: str) -> pd.Series:
    if col not in df.columns:
        return pd.Series(0, index=df.index, dtype=int)
    raw = df[col]
    mapped = raw.astype(str).str.strip().str.lower().map({
        "true": 1, "1": 1, "yes": 1, "y": 1,
        "false": 0, "0": 0, "no": 0, "n": 0,
        "nan": 0, "none": 0,
    })
    return mapped.fillna(0).astype(int)


def _reorder_columns(df: pd.DataFrame, priority_cols: list[str]) -> pd.DataFrame:
    existing_priority = [c for c in priority_cols if c in df.columns]
    remaining = [c for c in df.columns if c not in existing_priority]
    return df[existing_priority + remaining]


def _prettify_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    for col in out.columns:
        if pd.api.types.is_float_dtype(out[col]):
            out[col] = out[col].round(2)
    for col in out.columns:
        sample_non_null = out[col].dropna()
        if not sample_non_null.empty:
            first_value = sample_non_null.iloc[0]
            if isinstance(first_value, list):
                out[col] = out[col].apply(lambda x: " | ".join(map(str, x)) if isinstance(x, list) else x)
            elif isinstance(first_value, dict):
                out[col] = out[col].apply(lambda x: json.dumps(x, ensure_ascii=False) if isinstance(x, dict) else x)
    priority = [
        "company_name", "employee_key", "name", "full_name", "profile_id", "headline",
        "job_title", "current_company", "overall_exposure_score", "severity_band",
        "operational_severity", "confidence_score", "confidence_band", "top_risk_driver",
    ]
    return _reorder_columns(out, priority)


def _save_csv(df: pd.DataFrame, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    _prettify_dataframe(df).to_csv(path, index=False, encoding="utf-8-sig")


def _save_json(payload: dict[str, Any], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)


def _company_file(artifacts: ScoringArtifacts, folder: str, artifact_name: str, ext: str = "csv") -> Path:
    base_dir = artifacts.intermediate_dir if folder == "intermediate" else artifacts.final_dir
    return base_dir / f"{artifacts.company_name}_{artifact_name}.{ext}"


def _compute_subscores(identity_df, contact_df, social_df, role_df, narrative_df, technical_df, external_df, quality_df):
    merged = identity_df[["employee_key", "identity_exposure_score"]].merge(
        contact_df[["employee_key", "contact_surface_score"]], on="employee_key", how="outer"
    )
    merged = merged.merge(social_df[["employee_key", "social_reach_score"]], on="employee_key", how="outer")
    role_cols = [c for c in ["employee_key", "role_sensitivity_score", "executive_flag", "management_flag"] if c in role_df.columns]
    merged = merged.merge(role_df[role_cols], on="employee_key", how="outer")
    narrative_cols = [c for c in ["employee_key", "pretextability_score", "narrative_richness_score"] if c in narrative_df.columns]
    merged = merged.merge(narrative_df[narrative_cols], on="employee_key", how="outer")
    technical_cols = [c for c in ["employee_key", "technical_targeting_score", "technical_density_score"] if c in technical_df.columns]
    merged = merged.merge(technical_df[technical_cols], on="employee_key", how="outer")
    external_score_col = "total_external_exposure_score" if "total_external_exposure_score" in external_df.columns else "external_exposure_score"
    external_cols = [c for c in ["employee_key", external_score_col, "breach_count_normalized", "password_exposed_flag"] if c in external_df.columns]
    merged = merged.merge(external_df[external_cols], on="employee_key", how="outer")

    subscores = pd.DataFrame()
    subscores["employee_key"] = merged["employee_key"]
    subscores["identity_exposure_subscore"] = _numeric_series(merged, "identity_exposure_score") * 100
    subscores["contactability_subscore"] = _numeric_series(merged, "contact_surface_score") * 100
    subscores["social_reach_subscore"] = _numeric_series(merged, "social_reach_score") * 100
    subscores["org_sensitivity_subscore"] = (_numeric_series(merged, "role_sensitivity_score").clip(upper=5) / 5) * 100
    authority = (_numeric_series(merged, "executive_flag") + _numeric_series(merged, "management_flag"))
    subscores["authority_subscore"] = authority.clip(upper=2) / 2 * 100
    subscores["pretextability_subscore"] = (_numeric_series(merged, "pretextability_score").clip(upper=10) / 10) * 100
    subscores["technical_targeting_subscore"] = (_numeric_series(merged, "technical_targeting_score").clip(upper=6) / 6) * 100
    subscores["external_exposure_subscore"] = (_numeric_series(merged, external_score_col).clip(upper=12) / 12) * 100

    q = _dedupe_on_employee_key(quality_df)
    q = q[[c for c in ["employee_key", "completeness"] if c in q.columns]]
    subscores = subscores.merge(q, on="employee_key", how="left")
    subscore_cols = [c for c in subscores.columns if c.endswith("_subscore")]
    subscores[subscore_cols] = subscores[subscore_cols].fillna(0)
    subscores.loc[subscores["completeness"].fillna(0) <= 0, subscore_cols] = 0
    return subscores.drop(columns=["completeness"], errors="ignore")


DOMAIN_WEIGHTS = {
    "contactability": 0.25,
    "technical_targeting": 0.20,
    "external_exposure": 0.20,
    "pretextability": 0.15,
    "org_sensitivity": 0.05,
    "authority": 0.05,
    "identity_exposure": 0.05,
    "social_reach": 0.05,
}


def _compute_overall(subscores: pd.DataFrame) -> pd.DataFrame:
    final = subscores.copy()
    final["overall_exposure_score"] = sum(final[f"{domain}_subscore"] * weight for domain, weight in DOMAIN_WEIGHTS.items())
    ordered_cols = [f"{domain}_subscore" for domain in DOMAIN_WEIGHTS]
    final["top_risk_driver"] = final[ordered_cols].idxmax(axis=1).str.replace("_subscore", "", regex=False)
    return final


def _compute_confidence(final_df: pd.DataFrame, quality_df: pd.DataFrame) -> pd.DataFrame:
    q = _dedupe_on_employee_key(quality_df)
    q = q[[c for c in ["employee_key", "completeness", "is_suspected_non_person", "is_headless", "quality_status"] if c in q.columns]]
    merged = final_df.merge(q, on="employee_key", how="left")
    conf = merged["completeness"].fillna(0) * 100
    conf -= _boolish_series(merged, "is_suspected_non_person") * 30
    conf -= _boolish_series(merged, "is_headless") * 20
    merged["confidence_score"] = conf.clip(0, 100)
    merged["confidence_band"] = pd.cut(merged["confidence_score"], bins=[-1, 49, 79, 101], labels=["Low", "Medium", "High"])
    feature_cols = [c for c in merged.columns if c.endswith("_subscore")]
    merged["features_found"] = (merged[feature_cols].fillna(0) > 0).sum(axis=1)
    merged["feature_coverage_pct"] = (merged["features_found"] / max(len(feature_cols), 1) * 100).round(2)
    merged["severity_band"] = pd.cut(merged["overall_exposure_score"], bins=[-1, 24, 49, 74, 101], labels=["Low", "Moderate", "High", "Critical"])
    merged["caution_flag"] = (merged["overall_exposure_score"] >= 50) & (merged["confidence_score"] < 50)
    merged["operational_severity"] = merged["severity_band"].astype(str)
    merged.loc[merged["caution_flag"], "operational_severity"] += " (Review Required)"
    return merged


def _build_explanations(final_df: pd.DataFrame) -> pd.DataFrame:
    domains = [
        "contactability_subscore", "technical_targeting_subscore", "external_exposure_subscore",
        "pretextability_subscore", "org_sensitivity_subscore", "authority_subscore",
        "identity_exposure_subscore", "social_reach_subscore",
    ]
    driver_text_map = {
        "contactability_subscore": "high contactability (easy to reach directly)",
        "technical_targeting_subscore": "strong technical targeting signals",
        "external_exposure_subscore": "significant external exposure (breaches/public data)",
        "pretextability_subscore": "rich narrative enabling social engineering",
        "org_sensitivity_subscore": "sensitive organizational role",
        "authority_subscore": "high authority and trust leverage",
        "identity_exposure_subscore": "high identity exposure",
        "social_reach_subscore": "large social reach and visibility",
    }
    df = final_df.copy()
    def top_drivers(row):
        scores = {d: float(row.get(d, 0) or 0) for d in domains}
        return [name for name, _ in sorted(scores.items(), key=lambda x: x[1], reverse=True)[:3]]
    df["top_drivers_list"] = df.apply(top_drivers, axis=1)
    df["top_risk_drivers"] = df["top_drivers_list"].apply(lambda x: " | ".join(x))
    df["explanation"] = df["top_drivers_list"].apply(lambda drivers: "Elevated exposure driven by " + ", ".join(driver_text_map.get(d, d) for d in drivers) + "." if drivers else "No significant exposure drivers detected.")
    df["quality_note"] = df["quality_status"].fillna("").map({
        "review": "Data quality concerns detected. Review recommended.",
        "low_quality": "Low data quality may affect score reliability.",
    }).fillna("")
    return df[["employee_key", "overall_exposure_score", "severity_band", "confidence_score", "top_risk_drivers", "explanation", "quality_note"]]


def _build_remediation(final_df: pd.DataFrame) -> pd.DataFrame:
    remediation_map = {
        "contactability_subscore": "Limit public contact details (remove email/phone).",
        "technical_targeting_subscore": "Reduce technical detail exposure in profile.",
        "external_exposure_subscore": "Monitor breached data and remove sensitive info.",
        "pretextability_subscore": "Simplify profile narrative to reduce social engineering risk.",
        "org_sensitivity_subscore": "Apply stricter access controls and monitoring.",
        "authority_subscore": "Provide phishing awareness training (high authority target).",
        "identity_exposure_subscore": "Reduce personal identifiable information exposure.",
        "social_reach_subscore": "Limit public visibility and audience exposure.",
    }
    domains = list(remediation_map.keys())
    df = final_df.copy()
    def top_drivers(row):
        scores = {d: float(row.get(d, 0) or 0) for d in domains}
        return [name for name, _ in sorted(scores.items(), key=lambda x: x[1], reverse=True)[:3]]
    df["top_drivers"] = df.apply(top_drivers, axis=1)
    df["recommended_actions"] = df["top_drivers"].apply(lambda drivers: " | ".join(remediation_map[d] for d in drivers if d in remediation_map))
    return df[["employee_key", "overall_exposure_score", "severity_band", "recommended_actions"]]


def _build_analytics(final_df: pd.DataFrame) -> dict[str, Any]:
    if final_df.empty:
        return {"total_employees": 0}
    severity_dist = final_df["severity_band"].astype(str).value_counts(dropna=False).to_dict()
    p90 = float(final_df["overall_exposure_score"].quantile(0.90))
    p75 = float(final_df["overall_exposure_score"].quantile(0.75))
    p50 = float(final_df["overall_exposure_score"].quantile(0.50))
    return {
        "total_employees": int(len(final_df)),
        "average_score": round(float(final_df["overall_exposure_score"].mean()), 2),
        "max_score": round(float(final_df["overall_exposure_score"].max()), 2),
        "min_score": round(float(final_df["overall_exposure_score"].min()), 2),
        "severity_distribution": severity_dist,
        "percentiles": {"p90": round(p90, 2), "p75": round(p75, 2), "p50": round(p50, 2)},
    }


def run_scoring_pipeline(input_csv: str, output_dir: str | None = None) -> dict[str, Any]:
    project_root = _project_root()
    config_root = project_root / "config" / "scoring"
    if not config_root.exists():
        raise FileNotFoundError(f"Scoring config folder not found: {config_root}")

    company_name = _extract_company_name(input_csv)
    base_output_root = Path(output_dir) if output_dir else project_root / "Scoring_System" / "output"
    company_output_dir = base_output_root / company_name
    artifacts = ScoringArtifacts(
        project_root=project_root,
        config_root=config_root,
        company_name=company_name,
        company_output_dir=company_output_dir,
        intermediate_dir=company_output_dir / "intermediate",
        final_dir=company_output_dir / "final",
    )
    artifacts.company_output_dir.mkdir(parents=True, exist_ok=True)
    artifacts.intermediate_dir.mkdir(parents=True, exist_ok=True)
    artifacts.final_dir.mkdir(parents=True, exist_ok=True)

    input_path = Path(input_csv)
    if not input_path.is_absolute():
        input_path = project_root / input_csv
    raw_df = pd.read_csv(input_path)
    raw_df["company_name"] = company_name

    input_schema = load_schema(config_root / "canonical_input_schema.json")
    validation_report = {
        "company_name": company_name,
        "input_file": str(input_path),
        "validation": validate_required_columns(raw_df, input_schema),
        "types": validate_basic_types(raw_df, input_schema),
    }

    normalized_df = normalize_dataset(raw_df)
    normalized_df = _ensure_employee_key(normalized_df)
    normalized_df["company_name"] = company_name

    quality_df = quality_flags(normalized_df)
    quality_df = _ensure_employee_key(quality_df)
    quality_df["company_name"] = company_name
    quality_report = build_data_quality_report(quality_df)

    identity_df = _ensure_employee_key(build_identity_features(normalized_df))
    identity_df["company_name"] = company_name
    contact_df = _ensure_employee_key(build_contact_features(normalized_df))
    contact_df["company_name"] = company_name
    social_df = _ensure_employee_key(build_social_features(normalized_df))
    social_df["company_name"] = company_name

    normalized_path = _company_file(artifacts, "intermediate", "normalized_employees")
    _save_csv(normalized_df, normalized_path)

    role_df = _ensure_employee_key(build_role_features(str(normalized_path), str(config_root / "role_taxonomy.csv")))
    role_df["company_name"] = company_name
    role_path = _company_file(artifacts, "intermediate", "role_features_output")
    _save_csv(role_df, role_path)

    narrative_df = _ensure_employee_key(build_narrative_features(str(role_path)))
    narrative_df["company_name"] = company_name
    narrative_path = _company_file(artifacts, "intermediate", "narrative_features_output")
    _save_csv(narrative_df, narrative_path)

    technical_df = _ensure_employee_key(build_technical_features(str(narrative_path)))
    technical_df["company_name"] = company_name
    technical_path = _company_file(artifacts, "intermediate", "technical_features_output")
    _save_csv(technical_df, technical_path)

    external_df = _ensure_employee_key(build_external_exposure_features(str(technical_path)))
    external_df["company_name"] = company_name

    identity_df = _dedupe_on_employee_key(identity_df)
    contact_df = _dedupe_on_employee_key(contact_df)
    social_df = _dedupe_on_employee_key(social_df)
    role_df = _dedupe_on_employee_key(role_df)
    narrative_df = _dedupe_on_employee_key(narrative_df)
    technical_df = _dedupe_on_employee_key(technical_df)
    external_df = _dedupe_on_employee_key(external_df)
    quality_df = _dedupe_on_employee_key(quality_df)

    subscores_df = _compute_subscores(identity_df, contact_df, social_df, role_df, narrative_df, technical_df, external_df, quality_df)
    subscores_df["company_name"] = company_name
    final_df = _compute_overall(subscores_df)
    final_df = _compute_confidence(final_df, quality_df)
    final_df["company_name"] = company_name

    explanations_df = _build_explanations(final_df)
    explanations_df["company_name"] = company_name
    remediation_df = _build_remediation(final_df)
    remediation_df["company_name"] = company_name
    analytics = _build_analytics(final_df)
    analytics["company_name"] = company_name

    _save_csv(normalized_df, _company_file(artifacts, "intermediate", "normalized_employees"))
    _save_csv(quality_df, _company_file(artifacts, "intermediate", "quality_flags"))
    _save_csv(identity_df, _company_file(artifacts, "intermediate", "identity_features"))
    _save_csv(contact_df, _company_file(artifacts, "intermediate", "contact_features"))
    _save_csv(social_df, _company_file(artifacts, "intermediate", "social_features"))
    _save_csv(role_df, _company_file(artifacts, "intermediate", "role_features_output"))
    _save_csv(narrative_df, _company_file(artifacts, "intermediate", "narrative_features_output"))
    _save_csv(technical_df, _company_file(artifacts, "intermediate", "technical_features_output"))
    _save_csv(external_df, _company_file(artifacts, "intermediate", "external_exposure_features_output"))
    _save_csv(subscores_df, _company_file(artifacts, "intermediate", "subscores_dataset"))

    _save_csv(final_df, _company_file(artifacts, "final", "final_scored_employees"))
    _save_csv(explanations_df, _company_file(artifacts, "final", "employee_risk_explanations"))
    _save_csv(remediation_df, _company_file(artifacts, "final", "remediation_actions"))
    _save_json(validation_report, _company_file(artifacts, "final", "validation_report", "json"))
    _save_json(quality_report, _company_file(artifacts, "final", "data_quality_report", "json"))
    _save_json(analytics, _company_file(artifacts, "final", "population_analytics", "json"))
    _save_json({
        "company_name": company_name,
        "schema_version": "task1-canonical-input-schema",
        "scoring_version": "refactored-v1",
        "feature_version": "refactored-v1",
        "run_timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "input_source": str(input_path),
        "company_output_dir": str(artifacts.company_output_dir),
        "intermediate_dir": str(artifacts.intermediate_dir),
        "final_dir": str(artifacts.final_dir),
        "execution_status": "success",
    }, _company_file(artifacts, "final", "run_metadata", "json"))

    return {
        "company_name": company_name,
        "output_dir": str(artifacts.company_output_dir),
        "company_output_dir": str(artifacts.company_output_dir),
        "intermediate_dir": str(artifacts.intermediate_dir),
        "final_dir": str(artifacts.final_dir),
        "final_scored_file": str(_company_file(artifacts, "final", "final_scored_employees")),
        "analytics_file": str(_company_file(artifacts, "final", "population_analytics", "json")),
        "rows_scored": int(len(final_df)),
    }
