import os
import re
import pandas as pd

from datetime import datetime


# ============================================================
# 1. USER SETTINGS
# ============================================================
BASE_FOLDER = (
    r"\\prod.main.ntgov\NTG\DOH\PDH_EPIDEMIOLOGY"
    r"\Injury\DATA\EDdata\EDtext\RYAN\Transform"
    r"\Python_text_pipeline"
)


OUTPUT_FOLDER = os.path.join(
    BASE_FOLDER,
    "output"
)

RECORD_FOLDER = os.path.join(
    OUTPUT_FOLDER,
    "record"
)

DICTIONARY_FOLDER = os.path.join(
    BASE_FOLDER,
    "dictionaries"
)


OPERATOR_FOLDER = os.path.join(
    BASE_FOLDER,
    "operator"
)

RECORD_FOLDER = os.path.join(

    OUTPUT_FOLDER,

    "record"

)

# ------------------------------------------------------------
# CHANGE THIS BEFORE EACH RUN
# ------------------------------------------------------------

CATEGORY = "fall"


# ============================================================
# 2. REVIEW COLUMN SETTINGS
# ============================================================

MANUAL_STATUS_COLUMN = (
    "manual_status"
)

MANUAL_REVIEW_OUTCOME_COLUMN = (
    "manual_review_outcome"
)

INCLUDE_EXPRESSION_COLUMN = (
    "include_expression_candidates"
)

EXCLUDE_EXPRESSION_COLUMN = (
    "exclude_expression_candidates"
)

NOTE_COLUMN = (
    "note"
)

SOURCE_ROW_ID = (
    "source_row_id"
)

SERVICEID = (
    "serviceid"
)

ED_EPISODE_NUMBER = (
    "edepisodenumber"
)

PERSON_ID = (
    "person_id"
)

# ============================================================
# 3. FILE PATHS
# ============================================================

INCLUDE_DICTIONARY_FILE = os.path.join(
    DICTIONARY_FOLDER,
    f"{CATEGORY}.csv"
)


EXCLUDE_DICTIONARY_FILE = os.path.join(
    DICTIONARY_FOLDER,
    f"{CATEGORY}_exclude.csv"
)


MANUAL_REVIEW_FILE = os.path.join(
    OPERATOR_FOLDER,
    f"{CATEGORY}_manual_review.csv"
)

RECORD_FILE = os.path.join(
    RECORD_FOLDER,
    f"{CATEGORY}_record.csv"
)

# ============================================================
# 4. VALIDATION FUNCTIONS
# ============================================================

def validate_folders():
    """
    Check that required project folders exist.
    """

    if not os.path.isdir(
        DICTIONARY_FOLDER
    ):
        raise FileNotFoundError(
            "Dictionary folder was not found:\n"
            + DICTIONARY_FOLDER
        )

    if not os.path.isdir(
        OPERATOR_FOLDER
    ):
        raise FileNotFoundError(
            "Operator folder was not found:\n"
            + OPERATOR_FOLDER
        )


def validate_manual_review_file():
    """
    Check that the manual review CSV exists.
    """

    if not os.path.exists(
        MANUAL_REVIEW_FILE
    ):
        raise FileNotFoundError(
            "Manual review file was not found:\n"
            + MANUAL_REVIEW_FILE
        )


def validate_review_columns(data):
    """
    Check that required review columns exist.
    """

    required_columns = [
        SOURCE_ROW_ID,
        SERVICEID,
        ED_EPISODE_NUMBER,
        PERSON_ID,
    
        MANUAL_STATUS_COLUMN,
        MANUAL_REVIEW_OUTCOME_COLUMN,
        INCLUDE_EXPRESSION_COLUMN,
        EXCLUDE_EXPRESSION_COLUMN,
        NOTE_COLUMN
    ]

    missing_columns = [
        column
        for column in required_columns
        if column not in data.columns
    ]

    if missing_columns:

        raise ValueError(
            "Required manual review columns "
            "were not found:\n"
            + "\n".join(
                missing_columns
            )
        )


# ============================================================
# 5. EXPRESSION FUNCTIONS
# ============================================================

def split_expressions(value):
    """
    Split expressions entered manually using semicolons.

    Example:

        lost footing; lost balance

    becomes:

        [
            "lost footing",
            "lost balance"
        ]
    """

    if pd.isna(value):
        return []

    text = str(value).strip()

    if not text:
        return []

    expressions = [
        expression.strip()
        for expression in text.split(";")
        if expression.strip()
    ]

    return expressions


def create_rule_name(expression):
    """
    Create a simple rule name from an expression.

    Example:

        lost footing
            ->
        lost_footing
    """

    rule_name = (
        expression
        .strip()
        .lower()
    )

    rule_name = re.sub(
        r"[^a-z0-9]+",
        "_",
        rule_name
    )

    rule_name = rule_name.strip(
        "_"
    )

    return rule_name


def create_regex_pattern(expression):
    """
    Convert a manually entered literal expression into
    a safe regex pattern.

    Example:

        falling asleep

    becomes approximately:

        \\bfalling\\ asleep\\b

    re.escape() prevents characters such as brackets,
    question marks or plus signs from accidentally becoming
    regex syntax.
    """

    expression = (
        str(expression)
        .strip()
        .lower()
    )

    escaped_expression = re.escape(
        expression
    )

    pattern = (
        r"\b"
        + escaped_expression
        + r"\b"
    )

    return pattern


# ============================================================
# 6. DICTIONARY FUNCTIONS
# ============================================================

def create_empty_dictionary():
    """
    Create an empty dictionary table using the same structure
    as the existing dictionary CSV files.
    """

    return pd.DataFrame(
        columns=[
            "rule_name",
            "regex_pattern",
            "enabled",
            "notes"
        ]
    )


def load_dictionary(file_path):
    """
    Load an existing dictionary.

    If the file does not yet exist, create an empty table.
    """

    if not os.path.exists(
        file_path
    ):

        return create_empty_dictionary()

    dictionary_data = pd.read_csv(
        file_path,
        dtype=str,
        keep_default_na=False
    )

    required_columns = [
        "rule_name",
        "regex_pattern",
        "enabled",
        "notes"
    ]

    for column in required_columns:

        if column not in dictionary_data.columns:

            dictionary_data[column] = ""

    return dictionary_data[
        required_columns
    ].copy()


def expression_already_exists(
    dictionary_data,
    regex_pattern
):
    """
    Check whether the same regex pattern already exists.
    """

    if len(dictionary_data) == 0:
        return False

    existing_patterns = (
        dictionary_data[
            "regex_pattern"
        ]
        .astype(str)
        .str.strip()
    )

    return regex_pattern in set(
        existing_patterns
    )


def make_unique_rule_name(
    base_rule_name,
    dictionary_data
):
    """
    Prevent duplicate rule names.

    Example:

        lost_footing
        lost_footing_2
        lost_footing_3
    """

    existing_names = set(
        dictionary_data[
            "rule_name"
        ]
        .astype(str)
        .str.strip()
    )

    if base_rule_name not in existing_names:
        return base_rule_name

    number = 2

    while True:

        candidate_name = (
            f"{base_rule_name}_{number}"
        )

        if candidate_name not in existing_names:
            return candidate_name

        number += 1


def add_expression_to_dictionary(
    dictionary_data,
    expression,
    source_type,
    review_note=""
):
    """
    Add one reviewed expression to a dictionary.

    Returns:
        updated dictionary
        whether a new rule was added
    """

    regex_pattern = (
        create_regex_pattern(
            expression
        )
    )

    if expression_already_exists(
        dictionary_data,
        regex_pattern
    ):

        return (
            dictionary_data,
            False
        )

    base_rule_name = (
        create_rule_name(
            expression
        )
    )

    rule_name = make_unique_rule_name(
        base_rule_name,
        dictionary_data
    )

    date_added = datetime.now().strftime(
        "%Y-%m-%d"
    )

    notes = (
        f"Added from manual review "
        f"on {date_added}; "
        f"type={source_type}"
    )

    if review_note:

        notes = (
            notes
            + "; "
            + review_note
        )

    new_row = pd.DataFrame(
        [
            {
                "rule_name": rule_name,
                "regex_pattern": regex_pattern,
                "enabled": "TRUE",
                "notes": notes
            }
        ]
    )

    dictionary_data = pd.concat(
        [
            dictionary_data,
            new_row
        ],
        ignore_index=True
    )

    return (
        dictionary_data,
        True
    )


# ============================================================
# 7. PROCESS MANUAL REVIEW
# ============================================================

def process_manual_review(
    review_data,
    include_dictionary,
    exclude_dictionary
):
    """
    Read manually reviewed expressions and update the
    include and exclude dictionaries.
    """

    include_added = []
    include_skipped = []

    exclude_added = []
    exclude_skipped = []

    for _, row in review_data.iterrows():

        review_note = str(
            row.get(
                NOTE_COLUMN,
                ""
            )
        ).strip()

        # ----------------------------------------------------
        # Include expressions
        # ----------------------------------------------------

        include_expressions = (
            split_expressions(
                row[
                    INCLUDE_EXPRESSION_COLUMN
                ]
            )
        )

        for expression in include_expressions:

            (
                include_dictionary,
                added
            ) = add_expression_to_dictionary(
                include_dictionary,
                expression,
                source_type="include",
                review_note=review_note
            )

            if added:

                include_added.append(
                    expression
                )

            else:

                include_skipped.append(
                    expression
                )

        # ----------------------------------------------------
        # Exclude expressions
        # ----------------------------------------------------

        exclude_expressions = (
            split_expressions(
                row[
                    EXCLUDE_EXPRESSION_COLUMN
                ]
            )
        )

        for expression in exclude_expressions:

            (
                exclude_dictionary,
                added
            ) = add_expression_to_dictionary(
                exclude_dictionary,
                expression,
                source_type="exclude",
                review_note=review_note
            )

            if added:

                exclude_added.append(
                    expression
                )

            else:

                exclude_skipped.append(
                    expression
                )

    return {
        "include_dictionary": include_dictionary,
        "exclude_dictionary": exclude_dictionary,

        "include_added": include_added,
        "include_skipped": include_skipped,

        "exclude_added": exclude_added,
        "exclude_skipped": exclude_skipped
    }

# ============================================================
# 8. REVIEWED RECORD FUNCTIONS
# ============================================================

def save_reviewed_records(reviewed_records):
    """
    Save identifiers for presentations that have completed
    manual review.

    Only four identifier columns are retained:

        source_row_id
        serviceid
        edepisodenumber
        person_id

    If the category record file already exists, new reviewed
    records are appended and duplicate rows are removed.
    """

    record_columns = [
        "source_row_id",
        "serviceid",
        "edepisodenumber",
        "person_id"
    ]

    # --------------------------------------------------------
    # Select reviewed record identifiers
    # --------------------------------------------------------

    new_records = reviewed_records[
        record_columns
    ].copy()

    # Convert to strings for stable comparison
    for column in record_columns:

        new_records[column] = (
            new_records[column]
            .fillna("")
            .astype(str)
            .str.strip()
        )

    # --------------------------------------------------------
    # Create record folder if required
    # --------------------------------------------------------

    os.makedirs(
        RECORD_FOLDER,
        exist_ok=True
    )

    # --------------------------------------------------------
    # Load existing record file if present
    # --------------------------------------------------------

    if os.path.exists(
        RECORD_FILE
    ):

        existing_records = pd.read_csv(
            RECORD_FILE,
            dtype=str,
            keep_default_na=False
        )

        # Ensure the existing file contains the expected columns
        missing_columns = [
            column
            for column in record_columns
            if column not in existing_records.columns
        ]

        if missing_columns:

            raise ValueError(
                "Existing reviewed record file is missing columns:\n"
                + "\n".join(
                    missing_columns
                )
            )

        existing_records = existing_records[
            record_columns
        ].copy()

        combined_records = pd.concat(
            [
                existing_records,
                new_records
            ],
            ignore_index=True
        )

    else:

        combined_records = (
            new_records.copy()
        )

    # --------------------------------------------------------
    # Remove duplicate reviewed records
    # --------------------------------------------------------

    before_deduplication = len(
        combined_records
    )

    combined_records = (
        combined_records
        .drop_duplicates(
            subset=record_columns
        )
        .reset_index(
            drop=True
        )
    )

    after_deduplication = len(
        combined_records
    )

    # --------------------------------------------------------
    # Save reviewed record history
    # --------------------------------------------------------

    combined_records.to_csv(
        RECORD_FILE,
        index=False,
        encoding="utf-8-sig"
    )

    return {
        "new_reviewed_records": len(
            new_records
        ),

        "total_reviewed_records": len(
            combined_records
        ),

        "duplicate_records_removed": (
            before_deduplication
            - after_deduplication
        )
    }

# ============================================================
# 9. MAIN PIPELINE
# ============================================================

def main():

    print("=" * 72)
    print("MANUAL REVIEW DICTIONARY REFINEMENT")
    print("=" * 72)

    print(
        f"\nCategory: {CATEGORY}"
    )

    # --------------------------------------------------------
    # Validate files and folders
    # --------------------------------------------------------

    validate_folders()

    validate_manual_review_file()

    # --------------------------------------------------------
    # Read manual review
    # --------------------------------------------------------

    print(
        "\nReading manual review file..."
    )

    print(
        MANUAL_REVIEW_FILE
    )

    review_data = pd.read_csv(
        MANUAL_REVIEW_FILE,
        low_memory=False
    )

    print(
        f"Rows loaded: {len(review_data):,}"
    )

    validate_review_columns(
        review_data
    )

    # --------------------------------------------------------
    # Check completed review records
    # ------------------------------------------------------

    reviewed_records = review_data.loc[

    (
        review_data[
            MANUAL_STATUS_COLUMN
        ]
        .fillna("")
        .astype(str)
        .str.strip()
        .ne("")
    )

    &

    (
        review_data[
            MANUAL_REVIEW_OUTCOME_COLUMN
        ]
        .fillna("")
        .astype(str)
        .str.strip()
        .ne("")
    )

    ].copy()


    print(
        f"Completed manual reviews: "
        f"{len(reviewed_records):,}"
    )


    # --------------------------------------------------------
    # Load dictionaries
    # --------------------------------------------------------

    print(
        "\nLoading dictionaries..."
    )

    include_dictionary = load_dictionary(
        INCLUDE_DICTIONARY_FILE
    )

    exclude_dictionary = load_dictionary(
        EXCLUDE_DICTIONARY_FILE
    )

    print(
        f"Existing include rules: "
        f"{len(include_dictionary):,}"
    )

    print(
        f"Existing exclude rules: "
        f"{len(exclude_dictionary):,}"
    )

    # --------------------------------------------------------
    # Process manual review
    # --------------------------------------------------------

    print(
        "\nProcessing reviewed expressions..."
    )

    results = process_manual_review(
        reviewed_records,
        include_dictionary,
        exclude_dictionary
    )

    # --------------------------------------------------------
    # Save updated dictionaries
    # --------------------------------------------------------

    results[
        "include_dictionary"
    ].to_csv(
        INCLUDE_DICTIONARY_FILE,
        index=False,
        encoding="utf-8-sig"
    )

    results[
        "exclude_dictionary"
    ].to_csv(
        EXCLUDE_DICTIONARY_FILE,
        index=False,
        encoding="utf-8-sig"
    )

    # --------------------------------------------------------
    # Save completed reviewed record IDs
    # --------------------------------------------------------
    
    print(
        "\nSaving reviewed record IDs..."
    )
    
    record_results = save_reviewed_records(
        reviewed_records
    )
    
    print(
        f"New reviewed records processed: "
        f"{record_results['new_reviewed_records']:,}"
    )
    
    print(
        f"Total unique reviewed records: "
        f"{record_results['total_reviewed_records']:,}"
    )
    
    print(
        f"Duplicate records removed: "
        f"{record_results['duplicate_records_removed']:,}"
    )
    
    print(
        f"Reviewed record file:\n"
        f"{RECORD_FILE}"
    )

    # --------------------------------------------------------
    # Print summary
    # --------------------------------------------------------

    print(
        "\nInclude expressions added:"
    )

    if results["include_added"]:

        for expression in results[
            "include_added"
        ]:

            print(
                f"  + {expression}"
            )

    else:

        print(
            "  None"
        )

    print(
        "\nExclude expressions added:"
    )

    if results["exclude_added"]:

        for expression in results[
            "exclude_added"
        ]:

            print(
                f"  + {expression}"
            )

    else:

        print(
            "  None"
        )

    print(
        "\nExisting expressions skipped:"
    )

    skipped_count = (
        len(
            results[
                "include_skipped"
            ]
        )
        +
        len(
            results[
                "exclude_skipped"
            ]
        )
    )

    print(
        f"  {skipped_count}"
    )

    print(
        "\nUpdated dictionary files:"
    )

    print(
        INCLUDE_DICTIONARY_FILE
    )

    print(
        EXCLUDE_DICTIONARY_FILE
    )

    print(
        "\nManual review processing "
        "completed successfully."
    )


if __name__ == "__main__":
    main()