import pandas as pd


df = pd.read_csv("../final_scored_employees.csv")


avg_score = df["overall_exposure_score"].mean()
max_score = df["overall_exposure_score"].max()
min_score = df["overall_exposure_score"].min()

print("\n=== Basic Statistics ===")
print(f"Average Score: {avg_score:.2f}")
print(f"Max Score: {max_score:.2f}")
print(f"Min Score: {min_score:.2f}")


severity_dist = df["severity_band"].value_counts()

print("\n=== Severity Distribution ===")
print(severity_dist)


top_risky = df.sort_values(by="overall_exposure_score", ascending=False).head(10)

print("\n=== Top 10 High Risk Employees ===")
print(top_risky[["employee_key", "overall_exposure_score", "severity_band"]])


p90 = df["overall_exposure_score"].quantile(0.90)
p75 = df["overall_exposure_score"].quantile(0.75)
p50 = df["overall_exposure_score"].quantile(0.50)

print("\n=== Percentiles ===")
print(f"90th percentile: {p90:.2f}")
print(f"75th percentile: {p75:.2f}")
print(f"Median: {p50:.2f}")


outliers = df[df["overall_exposure_score"] >= p90]

print("\n=== High Risk Outliers ===")
print(outliers[["employee_key", "overall_exposure_score"]])


severity_dist.to_csv("../severity_distribution.csv")

top_risky.to_csv("../top_risky_employees.csv", index=False)

outliers.to_csv("../high_risk_outliers.csv", index=False)

print("\n Analytics Completed Successfully!")