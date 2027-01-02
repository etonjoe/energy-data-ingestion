from unittest.mock import patch
import pandas as pd
import pytest
from src.ingestion.loader import load_readings


def test_load_valid_csv_succeeds(tmp_path):
    """Baseline check: valid CSV returns expected DataFrame and row count."""
    csv_file = tmp_path / "valid_readings.csv"
    csv_file.write_text(
        "reading_id,customer_id,meter_id,reading_date,reading_value,meter_type,source_system\n"
        "R001,C001,M001,2026-12-01,150.5,ELECTRICITY,SMART_METER_API\n"
        "R002,C002,M002,2026-12-02,82.0,GAS,MANUAL_UPLOAD\n",
        encoding="utf-8",
    )

    df = load_readings(csv_file)

    assert len(df) == 2
    assert list(df["reading_id"]) == ["R001", "R002"]


def test_missing_input_file_raises_file_not_found(tmp_path):
    """Scenario 1: Non-existent file path raises FileNotFoundError."""
    missing_file = tmp_path / "does_not_exist.csv"

    with pytest.raises(FileNotFoundError, match="Input file not found"):
        load_readings(missing_file)


def test_empty_csv_file_raises_empty_data_error(tmp_path):
    """Scenario 2: Completely empty (0-byte) CSV raises pandas EmptyDataError."""
    empty_file = tmp_path / "empty.csv"
    empty_file.write_text("", encoding="utf-8")

    with pytest.raises(pd.errors.EmptyDataError):
        load_readings(empty_file)


def test_malformed_csv_structure_raises_parser_error(tmp_path):
    """Malformed quoting should raise pandas ParserError."""
    malformed_file = tmp_path / "malformed.csv"

    malformed_file.write_text(
        'reading_id,customer_id,meter_id\n'
        'R001,C001,"M001\n'
        'R002,C002,M002\n',
        encoding="utf-8",
    )

    with pytest.raises(pd.errors.ParserError):
        load_readings(malformed_file)

    with pytest.raises(pd.errors.ParserError):
        load_readings(malformed_file)


def test_unexpected_encoding_raises_unicode_decode_error(tmp_path):
    """Scenario 4: Non-UTF-8 binary/Latin-1 bytes trigger UnicodeDecodeError."""
    bad_encoding_file = tmp_path / "windows_1252.csv"
    # 0x80 (€) and 0xff (ÿ) in Windows-1252 are invalid UTF-8 byte sequences
    bad_encoding_file.write_bytes(
        b"reading_id,customer_id,notes\n"
        b"R001,C001,Meter fault \x80\xff\n"
    )

    with pytest.raises(UnicodeDecodeError):
        load_readings(bad_encoding_file)


def test_permission_error_propagates_cleanly(tmp_path):
    """Scenario 5: OS-level read denial raises PermissionError."""
    restricted_file = tmp_path / "restricted.csv"
    restricted_file.write_text("reading_id,reading_value\nR001,100\n", encoding="utf-8")

    # Mock pd.read_csv to simulate OS PermissionError reliably across Windows & Linux
    with patch("src.ingestion.loader.pd.read_csv", side_effect=PermissionError("Access is denied")):
        with pytest.raises(PermissionError, match="Access is denied"):
            load_readings(restricted_file)