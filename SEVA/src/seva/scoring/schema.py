import json
import pandas as pd


def load_schema(schema_path):
    with open(schema_path, "r", encoding="utf-8") as f:
        return json.load(f)


def validate_required_columns(df, schema):
    required_fields = [field["name"] for field in schema.get("required_fields", [])]

    missing_columns = []
    for field in required_fields:
        if field not in df.columns:
            missing_columns.append(field)

    return {
        "required_fields": required_fields,
        "missing_columns": missing_columns,
        "is_valid": len(missing_columns) == 0
    }


def validate_basic_types(df, schema):
    report = []

    all_fields = schema.get("required_fields", []) + schema.get("optional_fields", [])

    for field in all_fields:
        name = field["name"]
        expected_type = field["type"]

        if name in df.columns:
            sample_values = df[name].dropna().head(3).tolist()
        else:
            sample_values = []

        report.append({
            "field": name,
            "expected_type": expected_type,
            "sample_values": sample_values
        })

    return report