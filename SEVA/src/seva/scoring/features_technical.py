import pandas as pd


# ==============================
# 1 Load Data
# ==============================

def load_data(file):
    return pd.read_csv(file)


# ==============================
# 2 Keyword Detection
# ==============================

def keyword_flag(text, keywords):

    if pd.isna(text):
        return 0

    text = str(text).lower()

    for k in keywords:
        if k in text:
            return 1

    return 0


# ==============================
# 3 Technical Role Detection
# ==============================

def detect_technical_role(headline):

    technical_roles = [
        "engineer",
        "developer",
        "software",
        "devops",
        "sre",
        "data engineer",
        "cloud engineer",
        "architect"
    ]

    return keyword_flag(headline, technical_roles)


# ==============================
# 4 Cloud Skills
# ==============================

def detect_cloud_skills(text):

    cloud_keywords = [
        "aws",
        "azure",
        "gcp",
        "google cloud",
        "cloud computing",
        "kubernetes",
        "docker"
    ]

    return keyword_flag(text, cloud_keywords)


# ==============================
# 5 Security Skills
# ==============================

def detect_security_skills(text):

    security_keywords = [
        "security",
        "cybersecurity",
        "penetration testing",
        "ethical hacking",
        "infosec",
        "soc analyst"
    ]

    return keyword_flag(text, security_keywords)


# ==============================
# 6 DevOps Skills
# ==============================

def detect_devops_skills(text):

    devops_keywords = [
        "devops",
        "ci/cd",
        "jenkins",
        "terraform",
        "ansible",
        "kubernetes"
    ]

    return keyword_flag(text, devops_keywords)


# ==============================
# 7 Infrastructure Skills
# ==============================

def detect_infrastructure(text):

    infra_keywords = [
        "infrastructure",
        "system admin",
        "network",
        "linux",
        "windows server"
    ]

    return keyword_flag(text, infra_keywords)


# ==============================
# 8 GitHub Detection
# ==============================

def detect_github(websites):

    if pd.isna(websites):
        return 0

    text = str(websites).lower()

    if "github" in text:
        return 1

    return 0


# ==============================
# 9 Technical Density Score
# ==============================

def technical_density(row):

    score = 0

    score += row["technical_role_flag"]
    score += row["cloud_skill_flag"]
    score += row["security_skill_flag"]
    score += row["devops_flag"]
    score += row["infrastructure_flag"]
    score += row["github_presence_flag"]

    return score


# ==============================
# 10 Build Technical Features
# ==============================

def build_technical_features(file):

    df = load_data(file)

    df["technical_role_flag"] = df["headline"].apply(detect_technical_role)

    df["cloud_skill_flag"] = df["skills"].apply(detect_cloud_skills)

    df["security_skill_flag"] = df["skills"].apply(detect_security_skills)

    df["devops_flag"] = df["skills"].apply(detect_devops_skills)

    df["infrastructure_flag"] = df["skills"].apply(detect_infrastructure)

    df["github_presence_flag"] = df["connection_websites"].apply(detect_github)

    df["technical_density_score"] = df.apply(technical_density, axis=1)

    df["technical_targeting_score"] = df["technical_density_score"]

    return df


# ==============================
# 11 Run Script
# ==============================

if __name__ == "__main__":

    input_file = "narrative_features_output.csv"

    result = build_technical_features(input_file)

    result.to_csv("technical_features_output.csv", index=False)

    print("Task 4.3 completed successfully")

    print(result[[
        "headline",
        "technical_role_flag",
        "cloud_skill_flag",
        "security_skill_flag",
        "devops_flag",
        "infrastructure_flag",
        "github_presence_flag",
        "technical_density_score",
        "technical_targeting_score"
    ]].head())