from datetime import datetime
import pandas as pd
import pytest
from src.ingestion.validator import validate_readings
from src.ingestion.reporter import generate_run_id, build_processing_report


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
            "meter_type": "electricity",
            "source_system": "MANUAL_UPLOAD"
        }
    ])


# --- Existing Validation Rules ---

def test_valid_readings_are_accepted(base_valid_df):
    valid, rejected = validate_readings(base_valid_df)

    assert len(valid) == 3
    assert len(rejected) == 0
    assert list(valid["meter_type"]) == ["ELECTRICITY", "GAS", "ELECTRICITY"]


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
    df.loc[1, "reading_date"] = "2026-02-30"

    valid, rejected = validate_readings(df)

    assert len(valid) == 1
    assert len(rejected) == 2
    assert valid.iloc[0]["reading_id"] == "R003"
    assert "Invalid reading date" in rejected.iloc[0]["rejection_reason"]
    assert "Invalid reading date" in rejected.iloc[1]["rejection_reason"]


def test_duplicate_ids_are_rejected(base_valid_df):
    df = base_valid_df.copy()
    df.loc[2, "reading_id"] = "R001"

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


# --- Challenge 1: Unsupported Meter Types ---

def test_unsupported_meter_types_are_rejected(base_valid_df):
    df = base_valid_df.copy()
    df.loc[0, "meter_type"] = "WATER"
    df.loc[1, "meter_type"] = ""
    df.loc[2, "meter_type"] = None

    valid, rejected = validate_readings(df)

    assert len(valid) == 0
    assert len(rejected) == 3
    for idx in range(3):
        assert "Unsupported meter_type" in rejected.iloc[idx]["rejection_reason"]


# --- Challenge 2: Missing Source Systems ---

def test_missing_source_systems_are_rejected(base_valid_df):
    df = base_valid_df.copy()
    df.loc[0, "source_system"] = None
    df.loc[1, "source_system"] = ""
    df.loc[2, "source_system"] = "   "

    valid, rejected = validate_readings(df)

    assert len(valid) == 0
    assert len(rejected) == 3
    for idx in range(3):
        assert "Missing source_system" in rejected.iloc[idx]["rejection_reason"]


# --- Challenge 4: Record-Level Ingestion Timestamp vs. Reading Date ---

def test_ingestion_timestamp_added_and_distinct_from_reading_date(base_valid_df):
    df = base_valid_df.copy()
    df.loc[1, "meter_type"] = "SOLAR"  # Force one rejected record as well

    fixed_ingestion_ts = "2026-12-30T12:00:00Z"
    valid, rejected = validate_readings(df, ingestion_timestamp=fixed_ingestion_ts)

    assert "ingestion_timestamp" in valid.columns
    assert "ingestion_timestamp" in rejected.columns
    assert (valid["ingestion_timestamp"] == fixed_ingestion_ts).all()
    assert (rejected["ingestion_timestamp"] == fixed_ingestion_ts).all()
    # Ensure ingestion_timestamp records application receipt time, distinct from historical reading_date
    assert valid.iloc[0]["reading_date"] == "2026-11-01"
    assert valid.iloc[0]["ingestion_timestamp"] != valid.iloc[0]["reading_date"]


def test_default_ingestion_timestamp_is_valid_iso_utc(base_valid_df):
    valid, _ = validate_readings(base_valid_df)
    ts_str = valid.iloc[0]["ingestion_timestamp"]

    parsed = datetime.strptime(ts_str, "%Y-%m-%dT%H:%M:%SZ")
    assert isinstance(parsed, datetime)


# --- Challenge 3: Unique Processing Run ID ---

def test_generate_run_id_is_unique_per_execution():
    run_id_1 = generate_run_id()
    run_id_2 = generate_run_id()

    assert run_id_1.startswith("RUN-")
    assert run_id_2.startswith("RUN-")
    assert run_id_1 != run_id_2


def test_processing_report_includes_run_id():
    report = build_processing_report(total_records=100, valid_records=95, rejected_records=5)

    assert "run_id" in report
    assert report["run_id"].startswith("RUN-")
    assert report["rejection_percentage"] == 5.0