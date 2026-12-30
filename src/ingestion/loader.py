import pandas as pd
import logging
from pathlib import Path


logger = logging.getLogger(__name__)


def load_readings(file_path: Path) -> pd.DataFrame:

    if not file_path.exists():
        raise FileNotFoundError(
            f"Input file not found: {file_path}"
        )

    logger.info("Loading meter readings from %s", file_path)

    df = pd.read_csv(file_path)

    logger.info(
        "Successfully loaded %s records",
        len(df)
    )

    return df