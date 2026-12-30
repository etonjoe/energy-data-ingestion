from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[2]

RAW_DATA_DIR = BASE_DIR / "data" / "raw"

PROCESSED_DATA_DIR = BASE_DIR / "data" / "processed"

REJECTED_DATA_DIR = BASE_DIR / "data" / "rejected"

LOG_DIR = BASE_DIR / "logs"

INPUT_FILE = (
    RAW_DATA_DIR /
    "synthetic_electricity_meter_readings.csv"
)

OUTPUT_FILE = (
    PROCESSED_DATA_DIR /
    "valid_readings.csv"
)

REJECTED_FILE = (
    REJECTED_DATA_DIR /
    "rejected_readings.csv"
)

REPORT_FILE = (
    PROCESSED_DATA_DIR /
    "processing_report.json"
)

LOG_FILE = LOG_DIR / "application.log"