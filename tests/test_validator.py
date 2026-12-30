import pandas as pd
import pytest
from src.ingestion.validator import validate_readings


@pytest.fixture
def base_valid_df():
    """Baseline valid energy ingestion records matching all 7 required columns."""
    return pd.DataFrame([
        {
            "reading_id": "R001",
            "customer_id": "C001",
            "meter_id": "M001",
            "reading_date": "2026-11-01",
            "reading_value": 12500.50,
            "meter_type": "ELECTRICITY",
            "source_system": "SMART_METER_API"
        },
        {
            "reading_id": "R002",
            "customer_id": "C002",
            "meter_id": "M002",
            "reading_date": "2026-11-02",
            "reading_value": 840.25,
            "meter_type": "GAS",
            "source_system": "SMART_METER_API"
        },
        {
            "reading_id": "R003",
            "customer_id": "C003",
            "meter_id": "M003",
            "reading_date": "2026-11-03",
            "reading_value": 310.00,
            "meter_type": "ELECTRICITY",
            "source_system": "MANUAL_UPLOAD"
        }
    ])


def test_valid_readings_are_accepted(base_valid_df):
    valid, rejected = validate_readings(base_valid_df)

    assert len(valid) == 3
    assert len(rejected) == 0


def test_missing_ids_are_rejected(base_valid_df):
    df = base_valid_df.copy()
    df.loc[0, "reading_id"] = None
    df.loc[1, "customer_id"] = ""
    df.loc[2, "meter_id"] = "   "

    valid, rejected = validate_readings(df)

    assert len(valid) == 0
    assert len(rejected) == 3
    assert "Missing reading_id" in rejected.iloc[0]["rejection_reason"]
    assert "Missing customer_id" in rejected.iloc[1]["rejection_reason"]
    assert "Missing meter_id" in rejected.iloc[2]["rejection_reason"]


def test_invalid_dates_are_rejected(base_valid_df):
    df = base_valid_df.copy()
    df.loc[0, "reading_date"] = "not-a-date"
    df.loc[1, "reading_date"] = "2026-02-30"  # Non-existent calendar date

    valid, rejected = validate_readings(df)

    assert len(valid) == 1
    assert len(rejected) == 2
    assert valid.iloc[0]["reading_id"] == "R003"
    assert "Invalid reading date" in rejected.iloc[0]["rejection_reason"]
    assert "Invalid reading date" in rejected.iloc[1]["rejection_reason"]


def test_duplicate_ids_are_rejected(base_valid_df):
    df = base_valid_df.copy()
    df.loc[2, "reading_id"] = "R001"  # Matches row 0; keep=False rejects both

    valid, rejected = validate_readings(df)

    assert len(valid) == 1
    assert len(rejected) == 2
    assert valid.iloc[0]["reading_id"] == "R002"
    assert "Duplicate reading ID" in rejected.iloc[0]["rejection_reason"]
    assert "Duplicate reading ID" in rejected.iloc[1]["rejection_reason"]


def test_invalid_and_negative_numeric_values_are_rejected(base_valid_df):
    df = base_valid_df.copy()
    df["reading_value"] = df["reading_value"].astype(object)
    df.loc[0, "reading_value"] = "abc"
    df.loc[1, "reading_value"] = -100
    df.loc[2, "reading_value"] = None

    valid, rejected = validate_readings(df)

    assert len(valid) == 0
    assert len(rejected) == 3
    assert "Invalid or missing reading value" in rejected.iloc[0]["rejection_reason"]
    assert "Negative meter reading" in rejected.iloc[1]["rejection_reason"]
    assert "Invalid or missing reading value" in rejected.iloc[2]["rejection_reason"]


def test_missing_required_columns_raises_value_error(base_valid_df):
    df_missing_col = base_valid_df.drop(columns=["meter_type", "source_system"])

    with pytest.raises(ValueError, match="Missing required columns"):
        validate_readings(df_missing_col)