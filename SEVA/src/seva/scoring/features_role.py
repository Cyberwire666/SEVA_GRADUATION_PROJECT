import pandas as pd
import re

# ==============================
# 1. Load Data
# ==============================

def load_data(employee_file, taxonomy_file):

    employees = pd.read_csv(employee_file)
    taxonomy = pd.read_csv(taxonomy_file)

    return employees, taxonomy


# ==============================
# 2. Prepare title text
# ==============================

def prepare_title_text(df):

    df["headline"] = df["headline"].fillna("")
    df["current_position"] = df["current_position"].fillna("")

    df["title_text"] = (
        df["headline"].astype(str) + " " +
        df["current_position"].astype(str)
    ).str.lower()

    return df


# ==============================
# 3. Detect Role Family
# ==============================

def detect_role_family(title, taxonomy):

    for _, row in taxonomy.iterrows():
        keyword = str(row["keyword"]).lower()

        if keyword in title:
            return row["role_family"]

    return "Other"


# ==============================
# 4. Detect Seniority
# ==============================

def detect_seniority(title, taxonomy):

    # 1. Try taxonomy first
    for _, row in taxonomy.iterrows():
        keyword = str(row["keyword"]).lower()

        if keyword in title:
            return row["seniority_level"]

    # 2. Fallback rule-based detection

    title = title.lower()

    if "intern" in title:
        return "Intern"

    if "junior" in title or "jr" in title or "associate" in title:
        return "Junior"

    if "senior" in title or "sr" in title:
        return "Senior"

    if "lead" in title:
        return "Lead"

    if "manager" in title or "head" in title:
        return "Manager"

    if "director" in title:
        return "Director"

    if "vp" in title or "vice president" in title:
        return "VP"

    if "chief" in title or "ceo" in title or "cto" in title or "cfo" in title:
        return "C-Level"

    # 3. Default fallback
    return "Mid"


# ==============================
# 5. Executive Detection
# ==============================

def detect_executive(title):

    executive_keywords = [
        "ceo", "cto", "cfo", "chief", "vp",
        "vice president", "president", "director"
    ]

    for word in executive_keywords:
        if word in title:
            return 1

    return 0


# ==============================
# 6. Management Detection
# ==============================

def detect_management(title):

    management_keywords = [
        "manager", "head", "lead", "supervisor", "director"
    ]

    for word in management_keywords:
        if word in title:
            return 1

    return 0


# ==============================
# 7. Department Detection
# ==============================

def detect_department(title):

    dept_keywords = {
        "HR": ["hr", "recruiter", "talent"],
        "Finance": ["finance", "accounting", "cfo", "financial"],
        "IT": ["it", "infrastructure", "system", "administrator"],
        "Security": ["security", "cybersecurity", "infosec"],
        "Engineering": ["engineer", "developer", "software", "devops"],
        "Legal": ["legal", "law", "compliance"],
        "Operations": ["operations", "ops"]
    }

    for dept, words in dept_keywords.items():

        for word in words:

            if word in title:
                return dept

    return "Other"


# ==============================
# 8. Role Sensitivity Score
# ==============================

def compute_role_sensitivity(role_family, department):

    role_weights = {
        "Executive": 5,
        "Finance": 4,
        "IT": 4,
        "Security": 4,
        "HR": 3,
        "Engineering": 3,
        "Operations": 2,
        "Other": 1
    }

    if role_family in role_weights:
        return role_weights[role_family]

    if department in role_weights:
        return role_weights[department]

    return 1


# ==============================
# 9. Build Role Features
# ==============================

def build_role_features(employee_file, taxonomy_file):

    df, taxonomy = load_data(employee_file, taxonomy_file)

    df = prepare_title_text(df)

    # role family
    df["role_family"] = df["title_text"].apply(
        lambda x: detect_role_family(x, taxonomy)
    )

    # seniority
    df["seniority_level"] = df["title_text"].apply(
        lambda x: detect_seniority(x, taxonomy)
    )

    # executive flag
    df["executive_flag"] = df["title_text"].apply(detect_executive)

    # management flag
    df["management_flag"] = df["title_text"].apply(detect_management)

    # department
    df["department_category"] = df["title_text"].apply(detect_department)

    # role sensitivity score
    df["role_sensitivity_score"] = df.apply(
        lambda row: compute_role_sensitivity(
            row["role_family"],
            row["department_category"]
        ),
        axis=1
    )

    return df


# ==============================
# 10. Run Script
# ==============================

if __name__ == "__main__":

    employee_file = "normalized_employees.csv"
    taxonomy_file = "role_taxonomy.csv"
    result = build_role_features(employee_file, taxonomy_file)

    result.to_csv("role_features_output.csv", index=False)

    print("Role feature engineering completed.")
    print(result[
        [
            "name",
            "headline",
            "role_family",
            "seniority_level",
            "executive_flag",
            "management_flag",
            "department_category",
            "role_sensitivity_score"
        ]
    ].head())