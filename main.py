import logging

from src.ingestion.config import (
    INPUT_FILE,
    OUTPUT_FILE,
    REJECTED_FILE,
    REPORT_FILE,
    LOG_DIR,
    LOG_FILE
)

from src.ingestion.loader import load_readings

from src.ingestion.validator import validate_readings

from src.ingestion.reporter import save_results


def main():

    LOG_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    logging.basicConfig(
        filename=LOG_FILE,
        level=logging.INFO,
        format=(
            "%(asctime)s | "
            "%(levelname)s | "
            "%(message)s"
        )
    )

    logger = logging.getLogger(__name__)

    try:

        logger.info("Starting meter ingestion")

        raw_data = load_readings(INPUT_FILE)

        valid, rejected = validate_readings(
            raw_data
        )

        report = save_results(
            valid,
            rejected,
            OUTPUT_FILE,
            REJECTED_FILE,
            REPORT_FILE
        )

        print("\nPROCESSING COMPLETED")

        print(f"Total records: {report['total_records']}")

        print(f"Valid records: {report['valid_records']}")

        print(f"Rejected records: {report['rejected_records']}")

        print(
            f"Rejection percentage: "
            f"{report['rejection_percentage']}%"
        )

        logger.info("Processing completed successfully")

    except Exception:

        logger.exception("Processing failed")

        raise


if __name__ == "__main__":
    main()