# src/ingestion/reporter.py
from datetime import datetime, timezone
import json
from pathlib import Path
import uuid


def generate_run_id() -> str:
    """Create a sortable, collision-resistant execution identifier."""
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    short_uuid = uuid.uuid4().hex[:8].upper()
    return f"RUN-{timestamp}-{short_uuid}"


def build_processing_report(
    total_records: int,
    valid_records: int,
    rejected_records: int,
    run_id: str | None = None
) -> dict:
    execution_id = run_id or generate_run_id()
    rejection_percentage = (
        round((rejected_records / total_records) * 100, 2)
        if total_records > 0
        else 0.0
    )

    return {
        "run_id": execution_id,
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "total_records": total_records,
        "valid_records": valid_records,
        "rejected_records": rejected_records,
        "rejection_percentage": rejection_percentage,
    }


def save_processing_report(report: dict, output_path: Path | str) -> None:
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        json.dump(report, f, indent=4)