import pandas as pd


df = pd.read_csv("../final_scored_employees.csv")
quality_df = pd.read_csv("../quality_flags.csv")


df["employee_key"] = df["employee_key"].astype(str)
quality_df["id"] = quality_df["id"].astype(str)



df = df.merge(
    quality_df[["id", "quality_status"]],
    left_on="employee_key",
    right_on="id",
    how="left"
)

df = df.drop(columns=["id"])


domains = [
    "contactability_subscore",
    "technical_targeting_subscore",
    "external_exposure_subscore",
    "pretextability_subscore",
    "org_sensitivity_subscore",
    "authority_subscore",
    "identity_exposure_subscore",
    "social_reach_subscore"
]



def get_top_drivers(row):
    scores = {
        d: row.get(d, 0) if pd.notna(row.get(d)) else 0
        for d in domains
    }

    sorted_scores = sorted(scores.items(), key=lambda x: x[1], reverse=True)

    top_3 = [item[0] for item in sorted_scores[:3]]

    return top_3


df["top_drivers_list"] = df.apply(get_top_drivers, axis=1)


driver_text_map = {
    "contactability_subscore": "high contactability (easy to reach directly)",
    "technical_targeting_subscore": "strong technical targeting signals",
    "external_exposure_subscore": "significant external exposure (breaches/public data)",
    "pretextability_subscore": "rich narrative enabling social engineering",
    "org_sensitivity_subscore": "sensitive organizational role",
    "authority_subscore": "high authority and trust leverage",
    "identity_exposure_subscore": "high identity exposure",
    "social_reach_subscore": "large social reach and visibility"
}


def generate_explanation(row):
    drivers = row["top_drivers_list"]

    reasons = [driver_text_map.get(d, d) for d in drivers if d is not None]

    if len(reasons) == 0:
        return "No significant exposure drivers detected."

    return "Elevated exposure driven by " + ", ".join(reasons) + "."


df["explanation"] = df.apply(generate_explanation, axis=1)


df["top_risk_drivers"] = df["top_drivers_list"].apply(
    lambda x: ", ".join(x) if isinstance(x, list) else ""
)


def add_quality_note(row):
    if row["quality_status"] == "review":
        return "⚠️ Data quality concerns detected. Review recommended."
    elif row["quality_status"] == "low_quality":
        return "⚠️ Low data quality may affect score reliability."
    else:
        return ""


df["quality_note"] = df.apply(add_quality_note, axis=1)


final_cols = [
    "employee_key",
    "overall_exposure_score",
    "severity_band",
    "confidence_score",
    "top_risk_drivers",
    "explanation",
    "quality_note"
]

output_df = df[final_cols]


output_df.to_csv("../employee_risk_explanations.csv", index=False)

print(" Employee Risk Explanations Generated Successfully!")