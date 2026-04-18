import pandas as pd


df = pd.read_csv("../final_scored_employees.csv")



remediation_map = {
    "contactability_subscore": "Limit public contact details (remove email/phone).",
    "technical_targeting_subscore": "Reduce technical detail exposure in profile.",
    "external_exposure_subscore": "Monitor breached data and remove sensitive info.",
    "pretextability_subscore": "Simplify profile narrative to reduce social engineering risk.",
    "org_sensitivity_subscore": "Apply stricter access controls and monitoring.",
    "authority_subscore": "Provide phishing awareness training (high authority target).",
    "identity_exposure_subscore": "Reduce personal identifiable information exposure.",
    "social_reach_subscore": "Limit public visibility and audience exposure."
}


domains = list(remediation_map.keys())



def get_top_drivers(row):
    scores = {
        d: row.get(d, 0) if pd.notna(row.get(d)) else 0
        for d in domains
    }

    sorted_scores = sorted(scores.items(), key=lambda x: x[1], reverse=True)

    return [item[0] for item in sorted_scores[:3]]


df["top_drivers"] = df.apply(get_top_drivers, axis=1)



def generate_recommendations(row):
    drivers = row["top_drivers"]

    actions = [remediation_map.get(d, "") for d in drivers if d in remediation_map]

    return " | ".join(actions)


df["recommended_actions"] = df.apply(generate_recommendations, axis=1)


output_df = df[[
    "employee_key",
    "overall_exposure_score",
    "severity_band",
    "recommended_actions"
]]



output_df.to_csv("../remediation_actions.csv", index=False)

print(" Remediation Actions Generated Successfully!")