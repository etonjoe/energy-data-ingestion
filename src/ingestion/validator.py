import pandas as pd


REQUIRED_COLUMNS = [
    "reading_id",
    "customer_id",
    "meter_id",
    "reading_date",
    "reading_value",
    "meter_type",
    "source_system"
]


def validate_readings(
    df: pd.DataFrame
) -> tuple[pd.DataFrame, pd.DataFrame]:

    data = df.copy()

    # 1. Check required columns
    missing_columns = [
        col for col in REQUIRED_COLUMNS
        if col not in data.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing required columns: {missing_columns}"
        )

    # 2. Convert reading values to numbers
    data["reading_value"] = pd.to_numeric(
        data["reading_value"],
        errors="coerce"
    )

    # 3. Validate dates
    data["reading_date"] = pd.to_datetime(
        data["reading_date"],
        format="%Y-%m-%d",
        errors="coerce"
    )

    # 4. Prepare rejection reasons
    reasons = [[] for _ in range(len(data))]

    def add_error(mask, message):

        for position in range(len(data)):
            if bool(mask.iloc[position]):
                reasons[position].append(message)

    # 5. Check missing required fields
    for column in [
        "reading_id",
        "customer_id",
        "meter_id"
    ]:

        missing = (
            data[column]
            .isna()
            | data[column].astype(str).str.strip().eq("")
        )

        add_error(
            missing,
            f"Missing {column}"
        )

    # 6. Check invalid reading values
    invalid_value = data["reading_value"].isna()

    add_error(
        invalid_value,
        "Invalid or missing reading value"
    )

    # 7. Check negative readings
    negative_value = data["reading_value"] < 0

    add_error(
        negative_value,
        "Negative meter reading"
    )

    # 8. Check invalid dates
    invalid_date = data["reading_date"].isna()

    add_error(
        invalid_date,
        "Invalid reading date"
    )

    # 9. Check duplicate reading IDs
    duplicate_ids = data["reading_id"].duplicated(
        keep=False
    )

    add_error(
        duplicate_ids,
        "Duplicate reading ID"
    )

    # 10. Separate valid and rejected records
    data["rejection_reason"] = [
        "; ".join(row_reasons)
        for row_reasons in reasons
    ]

    rejected = data[
        data["rejection_reason"] != ""
    ].copy()

    valid = data[
        data["rejection_reason"] == ""
    ].copy()

    # Standardise dates in accepted records
    valid["reading_date"] = (
        valid["reading_date"].dt.strftime("%Y-%m-%d")
    )

    rejected["reading_date"] = (
        rejected["reading_date"].dt.strftime("%Y-%m-%d")
    )

    return valid, rejected
