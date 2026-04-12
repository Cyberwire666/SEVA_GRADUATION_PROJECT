from pathlib import Path

import pandas as pd

from seva.scoring import run_scoring_pipeline


def test_scoring_pipeline_smoke(tmp_path: Path):
    result = run_scoring_pipeline(
        input_csv="data/outputs/tesla_staff_enriched.csv",
        output_dir=str(tmp_path / "scoring_output"),
    )

    final_path = Path(result["final_scored_file"])
    assert final_path.exists()

    df = pd.read_csv(final_path)
    assert not df.empty

    required_cols = {
        "employee_key",
        "overall_exposure_score",
        "confidence_score",
        "severity_band",
        "contactability_subscore",
        "technical_targeting_subscore",
        "external_exposure_subscore",
    }
    assert required_cols.issubset(df.columns)
    assert df["overall_exposure_score"].between(0, 100).all()
    assert df["confidence_score"].between(0, 100).all()
