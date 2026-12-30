import json
import pandas as pd

from pathlib import Path
from datetime import datetime, timezone


def save_results(
    valid: pd.DataFrame,
    rejected: pd.DataFrame,
    output_file: Path,
    rejected_file: Path,
    report_file: Path
):

    output_file.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    rejected_file.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    report_file.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    valid.to_csv(output_file, index=False)

    rejected.to_csv(rejected_file, index=False)

    report = {
        "execution_time": datetime.now(
            timezone.utc
        ).isoformat(),

        "total_records": len(valid) + len(rejected),

        "valid_records": len(valid),

        "rejected_records": len(rejected),

        "rejection_percentage": round(
            len(rejected) /
            (len(valid) + len(rejected)) * 100,
            2
        ) if len(valid) + len(rejected) else 0
    }

    with open(
        report_file,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            report,
            file,
            indent=4
        )

    return report