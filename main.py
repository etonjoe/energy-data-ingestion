from datetime import datetime, timezone
import logging
from src.ingestion.config import (
    INPUT_FILE,
    OUTPUT_FILE,
    REJECTED_FILE,
    REPORT_FILE,
    LOG_FILE,
)
from src.ingestion.loader import load_readings
from src.ingestion.validator import validate_readings
from src.ingestion.reporter import (
    generate_run_id,
    build_processing_report,
    save_processing_report,
)


def configure_logging() -> None:
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        handlers=[
            logging.FileHandler(LOG_FILE, encoding="utf-8"),
            logging.StreamHandler(),
        ],
    )


def main() -> None:
    configure_logging()
    logger = logging.getLogger(__name__)

    run_id = generate_run_id()
    ingestion_ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    logger.info("Starting ingestion run %s", run_id)

    raw_df = load_readings(INPUT_FILE)
    valid_df, rejected_df = validate_readings(raw_df, ingestion_timestamp=ingestion_ts)

    # Tag output records with the execution run_id for end-to-end lineage
    valid_df["run_id"] = run_id
    rejected_df["run_id"] = run_id

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    REJECTED_FILE.parent.mkdir(parents=True, exist_ok=True)

    valid_df.to_csv(OUTPUT_FILE, index=False)
    rejected_df.to_csv(REJECTED_FILE, index=False)

    report = build_processing_report(
        total_records=len(raw_df),
        valid_records=len(valid_df),
        rejected_records=len(rejected_df),
        run_id=run_id,
    )
    save_processing_report(report, REPORT_FILE)

    logger.info("Completed ingestion run %s", run_id)

    print("\nPROCESSING COMPLETED")
    print(f"Run ID: {run_id}")
    print(f"Total records: {report['total_records']}")
    print(f"Valid records: {report['valid_records']}")
    print(f"Rejected records: {report['rejected_records']}")
    print(f"Rejection percentage: {report['rejection_percentage']}%")


if __name__ == "__main__":
    main()