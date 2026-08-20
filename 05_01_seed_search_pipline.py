# Author   : Ryan
# Created  : 2026-08-13
# Modified : 2026-08-20
# Version  : v1.2
#
# Purpose  :
# Generate manual review samples by applying category-specific
# include and exclude dictionaries to cleaned ED free-text fields.
#
# v1.2 update:
# Exclude rules no longer automatically remove the whole record.
# A record is retained if at least one include-rule match remains
# outside the span of any exclude-rule match.

import os
import re
import pandas as pd


# ============================================================
# 1. USER SETTINGS
# ============================================================

BASE_FOLDER = (
    r"\\prod.main.ntgov\NTG\DOH\PDH_EPIDEMIOLOGY"
    r"\Injury\DATA\EDdata\EDtext\RYAN\Transform"
    r"\Python_text_pipeline"
)


INPUT_FILE = (
    r"\\prod.main.ntgov\NTG\DOH\PDH_EPIDEMIOLOGY"
    r"\Injury\DATA\EDdata\EDtext\RYAN\Transform"
    r"\Python_text_data"
    r"\ed_text_development_sample_10000.csv"
)


DICTIONARY_FOLDER = os.path.join(
    BASE_FOLDER,
    "dictionaries"
)


OUTPUT_FOLDER = os.path.join(
    BASE_FOLDER,
    "output"
)


RECORD_FOLDER = os.path.join(
    OUTPUT_FOLDER,
    "record"
)


OPERATOR_FOLDER = os.path.join(
    BASE_FOLDER,
    "operator"
)


# ------------------------------------------------------------
# CHANGE THIS BEFORE EACH RUN
# ------------------------------------------------------------

CATEGORY = "fall"


# ------------------------------------------------------------
# REVIEW SETTINGS
# ------------------------------------------------------------

REVIEW_SAMPLE_SIZE = 50

RANDOM_SEED = 2026


# ------------------------------------------------------------
# Fields searched automatically
# ------------------------------------------------------------

TEXT_COLUMNS_CLEAN = [
    "present_complaint_clean",
    "clinical_note_clean",
    "discharge_summary_clean"
]


# ------------------------------------------------------------
# Original fields retained for manual review
# ------------------------------------------------------------

TEXT_COLUMNS_RAW = [
    "present_complaint",
    "clinical_note",
    "discharge_summary"
]


# ------------------------------------------------------------
# Record identifier columns
# ------------------------------------------------------------

RECORD_ID_COLUMNS = [
    "source_row_id",
    "serviceid",
    "edepisodenumber",
    "person_id"
]


# ============================================================
# 2. FILE PATHS
# ============================================================

INCLUDE_DICTIONARY_FILE = os.path.join(
    DICTIONARY_FOLDER,
    f"{CATEGORY}.csv"
)


EXCLUDE_DICTIONARY_FILE = os.path.join(
    DICTIONARY_FOLDER,
    f"{CATEGORY}_exclude.csv"
)


RECORD_FILE = os.path.join(
    RECORD_FOLDER,
    f"{CATEGORY}_record.csv"
)


MANUAL_REVIEW_FILE = os.path.join(
    OPERATOR_FOLDER,
    f"{CATEGORY}_manual_review.csv"
)


# ============================================================
# 3. TEXT FUNCTIONS
# ============================================================

def clean_text(value):
    """
    Apply minimal text standardisation.

    The original text fields remain unchanged.
    """

    if pd.isna(value):
        return ""

    text = str(value).lower()

    text = text.replace(
        "\r",
        " "
    )

    text = text.replace(
        "\n",
        " "
    )

    text = text.replace(
        "\t",
        " "
    )

    text = re.sub(
        r"\s+",
        " ",
        text
    )

    return text.strip()


def combine_text_fields(
    row,
    text_columns
):
    """
    Combine multiple cleaned free-text fields into
    one searchable text field.
    """

    values = []

    for column in text_columns:

        text = clean_text(
            row[column]
        )

        if text:

            values.append(
                text
            )

    return " | ".join(
        values
    )


# ============================================================
# 4. VALIDATION FUNCTIONS
# ============================================================

def validate_input_file():
    """
    Check that the development dataset exists.
    """

    if not os.path.exists(
        INPUT_FILE
    ):

        raise FileNotFoundError(
            "Input data file was not found:\n"
            + INPUT_FILE
        )


def validate_folders():
    """
    Check required folders and create folders that may
    legitimately not exist yet.
    """

    if not os.path.isdir(
        DICTIONARY_FOLDER
    ):

        raise FileNotFoundError(
            "Dictionary folder was not found:\n"
            + DICTIONARY_FOLDER
        )

    os.makedirs(
        OPERATOR_FOLDER,
        exist_ok=True
    )

    os.makedirs(
        RECORD_FOLDER,
        exist_ok=True
    )


def validate_columns(
    data,
    required_columns
):
    """
    Check that required columns exist in the dataset.
    """

    missing_columns = [
        column
        for column in required_columns
        if column not in data.columns
    ]

    if missing_columns:

        raise ValueError(
            "Required data columns were not found:\n"
            + "\n".join(
                missing_columns
            )
        )


# ============================================================
# 5. DICTIONARY FUNCTIONS
# ============================================================

def parse_enabled(value):
    """
    Convert dictionary enabled values into Boolean values.
    """

    if pd.isna(value):
        return True

    value_text = (
        str(value)
        .strip()
        .lower()
    )

    return value_text not in {
        "false",
        "f",
        "0",
        "no",
        "n",
        "disabled"
    }


def load_dictionary(
    file_path,
    required=True
):
    """
    Load and compile one dictionary CSV.

    The include dictionary must exist.

    The exclude dictionary may not exist during the first
    review round. In that case an empty rule list is returned.
    """

    if not os.path.exists(
        file_path
    ):

        if required:

            raise FileNotFoundError(
                "Dictionary file was not found:\n"
                + file_path
            )

        return []

    dictionary_data = pd.read_csv(
        file_path,
        dtype=str,
        keep_default_na=False
    )

    required_columns = [
        "rule_name",
        "regex_pattern"
    ]

    missing_columns = [
        column
        for column in required_columns
        if column not in dictionary_data.columns
    ]

    if missing_columns:

        raise ValueError(
            f"Dictionary file {file_path} "
            "is missing columns:\n"
            + "\n".join(
                missing_columns
            )
        )

    if "enabled" not in dictionary_data.columns:

        dictionary_data[
            "enabled"
        ] = True

    if "notes" not in dictionary_data.columns:

        dictionary_data[
            "notes"
        ] = ""

    dictionary_data[
        "enabled_boolean"
    ] = (
        dictionary_data[
            "enabled"
        ]
        .apply(
            parse_enabled
        )
    )

    dictionary_data = dictionary_data.loc[
        dictionary_data[
            "enabled_boolean"
        ]
    ].copy()

    dictionary_data[
        "rule_name"
    ] = (
        dictionary_data[
            "rule_name"
        ]
        .astype(str)
        .str.strip()
    )

    dictionary_data[
        "regex_pattern"
    ] = (
        dictionary_data[
            "regex_pattern"
        ]
        .astype(str)
        .str.strip()
    )

    dictionary_data = dictionary_data.loc[
        dictionary_data[
            "rule_name"
        ].ne("")
        &
        dictionary_data[
            "regex_pattern"
        ].ne("")
    ].copy()

    duplicated_rules = (
        dictionary_data.loc[
            dictionary_data[
                "rule_name"
            ].duplicated(),
            "rule_name"
        ]
        .tolist()
    )

    if duplicated_rules:

        raise ValueError(
            f"Duplicate rule names in {file_path}:\n"
            + "\n".join(
                duplicated_rules
            )
        )

    compiled_rules = []

    for _, row in dictionary_data.iterrows():

        rule_name = (
            row[
                "rule_name"
            ]
        )

        regex_pattern = (
            row[
                "regex_pattern"
            ]
        )

        notes = (
            row[
                "notes"
            ]
        )

        try:

            compiled_pattern = re.compile(
                regex_pattern,
                flags=re.IGNORECASE
            )

        except re.error as error:

            raise ValueError(
                f"Invalid regex in {file_path}\n"
                f"Rule: {rule_name}\n"
                f"Pattern: {regex_pattern}\n"
                f"Error: {error}"
            ) from error

        compiled_rules.append({
            "rule_name": rule_name,
            "regex_pattern": regex_pattern,
            "compiled_pattern": compiled_pattern,
            "notes": notes
        })

    return compiled_rules


# ============================================================
# 6. REVIEWED RECORD FUNCTIONS
# ============================================================

def normalise_id_value(value):
    """
    Standardise identifier values before comparison.

    This helps make IDs read from different CSV files
    comparable as strings.
    """

    if pd.isna(value):
        return ""

    value_text = (
        str(value)
        .strip()
    )

    # Handle values such as 12345.0 produced by numeric
    # interpretation in some CSV workflows.
    if re.fullmatch(
        r"\d+\.0",
        value_text
    ):

        value_text = (
            value_text[:-2]
        )

    return value_text


def remove_previously_reviewed_records(
    data
):
    """
    Remove presentations already stored in the category
    record file.

    Matching uses all four record identifiers:

        source_row_id
        serviceid
        edepisodenumber
        person_id
    """

    if not os.path.exists(
        RECORD_FILE
    ):

        print(
            "\nNo previous reviewed-record file found."
        )

        print(
            "No records removed."
        )

        return data.copy(), 0

    reviewed_data = pd.read_csv(
        RECORD_FILE,
        dtype=str,
        keep_default_na=False
    )

    validate_columns(
        reviewed_data,
        RECORD_ID_COLUMNS
    )

    working_data = data.copy()

    # --------------------------------------------------------
    # Create temporary normalised ID columns
    # --------------------------------------------------------

    temporary_columns = []

    for column in RECORD_ID_COLUMNS:

        temporary_column = (
            f"__id_{column}"
        )

        temporary_columns.append(
            temporary_column
        )

        working_data[
            temporary_column
        ] = (
            working_data[
                column
            ]
            .apply(
                normalise_id_value
            )
        )

        reviewed_data[
            temporary_column
        ] = (
            reviewed_data[
                column
            ]
            .apply(
                normalise_id_value
            )
        )

    # --------------------------------------------------------
    # Create reviewed record keys
    # --------------------------------------------------------

    reviewed_keys = set(
        reviewed_data[
            temporary_columns
        ]
        .apply(
            tuple,
            axis=1
        )
    )

    data_keys = (
        working_data[
            temporary_columns
        ]
        .apply(
            tuple,
            axis=1
        )
    )

    already_reviewed_mask = (
        data_keys.isin(
            reviewed_keys
        )
    )

    records_removed = int(
        already_reviewed_mask.sum()
    )

    working_data = (
        working_data.loc[
            ~already_reviewed_mask
        ]
        .copy()
    )

    working_data = (
        working_data.drop(
            columns=temporary_columns
        )
    )

    return (
        working_data,
        records_removed
    )


# ============================================================
# 7. MATCHING FUNCTIONS
# ============================================================

def find_rule_matches(
    text,
    compiled_rules
):
    """
    Return all rule names matched in one text value.
    """

    matched_rules = []

    for rule in compiled_rules:

        if rule[
            "compiled_pattern"
        ].search(
            text
        ):

            matched_rules.append(
                rule[
                    "rule_name"
                ]
            )

    return matched_rules


def contains_any_rule_match(
    text,
    compiled_rules
):
    """
    Return True if at least one dictionary rule matches.
    """

    for rule in compiled_rules:

        if rule[
            "compiled_pattern"
        ].search(
            text
        ):

            return True

    return False


def find_matching_fields(
    row,
    compiled_rules
):
    """
    Return free-text fields containing at least one
    include dictionary match.
    """

    matched_fields = []

    for column in TEXT_COLUMNS_CLEAN:

        field_text = clean_text(
            row[
                column
            ]
        )

        field_matches = (
            find_rule_matches(
                field_text,
                compiled_rules
            )
        )

        if field_matches:

            matched_fields.append(
                column
            )

    return matched_fields


def find_matched_text(
    row,
    compiled_rules
):
    """
    Return the actual text matched by include rules.
    """

    matched_text_values = []

    for column in TEXT_COLUMNS_CLEAN:

        field_text = clean_text(
            row[
                column
            ]
        )

        if not field_text:

            continue

        for rule in compiled_rules:

            matches = (
                rule[
                    "compiled_pattern"
                ]
                .finditer(
                    field_text
                )
            )

            for match in matches:

                matched_value = (
                    match.group()
                    .strip()
                )

                if (
                    matched_value
                    and
                    matched_value
                    not in matched_text_values
                ):

                    matched_text_values.append(
                        matched_value
                    )

    return "; ".join(
        matched_text_values
    )


def find_matched_snippets(
    row,
    compiled_rules,
    context_chars=60
):
    """
    Return short text snippets around include-rule matches.
    """

    snippets = []

    for column in TEXT_COLUMNS_CLEAN:

        field_text = clean_text(
            row[
                column
            ]
        )

        if not field_text:

            continue

        for rule in compiled_rules:

            matches = (
                rule[
                    "compiled_pattern"
                ]
                .finditer(
                    field_text
                )
            )

            for match in matches:

                start_position = max(
                    0,
                    match.start()
                    - context_chars
                )

                end_position = min(
                    len(
                        field_text
                    ),
                    match.end()
                    + context_chars
                )

                snippet = (
                    field_text[
                        start_position:
                        end_position
                    ]
                    .strip()
                )

                snippet_with_source = (
                    f"[{column}] "
                    f"{snippet}"
                )

                if (
                    snippet_with_source
                    not in snippets
                ):

                    snippets.append(
                        snippet_with_source
                    )

    return " || ".join(
        snippets
    )

def has_unexcluded_include_match(
    text,
    include_rules,
    exclude_rules
):
    """
    Return True if the text contains at least one include-rule
    match that is not covered by an exclude-rule match.

    An include match is considered excluded only when its text
    span overlaps with an exclude-rule match.

    Examples:

        "falling asleep"

        include:
            falling

        exclude:
            falling asleep

        Result:
            False


        "assaulted by husband tonight.
         husband recently released from prison for dv assault"

        include:
            assaulted by husband

        exclude:
            released from prison for dv assault

        Result:
            True
    """

    # --------------------------------------------------------
    # Find all include-match spans
    # --------------------------------------------------------

    include_spans = []

    for rule in include_rules:

        for match in (
            rule["compiled_pattern"]
            .finditer(text)
        ):

            include_spans.append(
                (
                    match.start(),
                    match.end()
                )
            )

    if not include_spans:

        return False

    # --------------------------------------------------------
    # No exclude dictionary = include survives
    # --------------------------------------------------------

    if not exclude_rules:

        return True

    # --------------------------------------------------------
    # Find all exclude-match spans
    # --------------------------------------------------------

    exclude_spans = []

    for rule in exclude_rules:

        for match in (
            rule["compiled_pattern"]
            .finditer(text)
        ):

            exclude_spans.append(
                (
                    match.start(),
                    match.end()
                )
            )

    if not exclude_spans:

        return True

    # --------------------------------------------------------
    # Check each include match
    # --------------------------------------------------------

    for (
        include_start,
        include_end
    ) in include_spans:

        include_is_excluded = False

        for (
            exclude_start,
            exclude_end
        ) in exclude_spans:

            # Check whether the include span overlaps
            # with the exclude span
            overlap = (
                include_start < exclude_end
                and
                include_end > exclude_start
            )

            if overlap:

                include_is_excluded = True
                break

        # At least one include survives exclusion
        if not include_is_excluded:

            return True

    # Every include match was covered by an exclude match
    return False

# ============================================================
# 8. CREATE CATEGORY CANDIDATES
# ============================================================

def create_category_candidates(
    data,
    category_name,
    include_rules,
    exclude_rules
):
    """
    Identify candidate presentations for one target category.

    Candidate logic:

        INCLUDE rule matched
        AND
        NO EXCLUDE rule matched

    Only records surviving both conditions are returned.
    """

    print(
        f"\nSearching category: "
        f"{category_name}"
    )

    # --------------------------------------------------------
    # Include dictionary
    # --------------------------------------------------------

    include_match_lists = (
        data[
            "combined_text_clean"
        ]
        .apply(
            lambda text:
            find_rule_matches(
                text,
                include_rules
            )
        )
    )

    include_mask = (
        include_match_lists
        .apply(
            lambda values:
            len(values) > 0
        )
    )

    include_candidate_count = int(
        include_mask.sum()
    )

    print(
        f"Records matching include dictionary: "
        f"{include_candidate_count:,}"
    )

    candidates = (
        data.loc[
            include_mask
        ]
        .copy()
    )

    candidates[
        f"{category_name}_seed_matches"
    ] = (
        include_match_lists.loc[
            include_mask
        ]
        .apply(
            lambda values:
            "; ".join(
                values
            )
        )
    )

    candidates[
        f"{category_name}_seed_match_count"
    ] = (
        include_match_lists.loc[
            include_mask
        ]
        .apply(len)
    )

    # --------------------------------------------------------
    # Exclude dictionary
    # --------------------------------------------------------

    if exclude_rules:

        surviving_include_mask = (
            candidates[
                "combined_text_clean"
            ]
            .apply(
                lambda text:
                has_unexcluded_include_match(
                    text,
                    include_rules,
                    exclude_rules
                )
            )
        )

        excluded_count = int(
            (
                ~surviving_include_mask
            ).sum()
        )

        candidates = (
            candidates.loc[
                surviving_include_mask
            ]
            .copy()
        )

    else:

        excluded_count = 0

    print(
        f"Records removed by exclude dictionary: "
        f"{excluded_count:,}"
    )

    print(
        f"Candidates remaining: "
        f"{len(candidates):,}"
    )

    # --------------------------------------------------------
    # Detailed match information for review
    # --------------------------------------------------------

    candidates[
        f"{category_name}_matching_fields"
    ] = candidates.apply(
        lambda row:
        "; ".join(
            find_matching_fields(
                row,
                include_rules
            )
        ),
        axis=1
    )

    candidates[
        f"{category_name}_matched_text"
    ] = candidates.apply(
        lambda row:
        find_matched_text(
            row,
            include_rules
        ),
        axis=1
    )

    candidates[
        f"{category_name}_matched_snippet"
    ] = candidates.apply(
        lambda row:
        find_matched_snippets(
            row,
            include_rules
        ),
        axis=1
    )

    return candidates


# ============================================================
# 9. MANUAL REVIEW OUTPUT
# ============================================================

def get_review_columns(
    data,
    category_name
):
    """
    Select fields useful for manual review.
    """

    preferred_columns = [

        # ----------------------------------------------------
        # Record identifiers
        # ----------------------------------------------------

        "source_row_id",
        "serviceid",
        "edepisodenumber",
        "person_id",

        # ----------------------------------------------------
        # Basic presentation information
        # ----------------------------------------------------

        "hosp",
        "year",
        "attendancedate",

        # ----------------------------------------------------
        # Presenting problem
        # ----------------------------------------------------

        "presentingproblem",
        "presenting_problem_clean",

        # ----------------------------------------------------
        # Free text
        # ----------------------------------------------------

        "present_complaint",
        "present_complaint_clean",

        "clinical_note",
        "clinical_note_clean",

        "discharge_summary",
        "discharge_summary_clean",

        # ----------------------------------------------------
        # ICD information
        # ----------------------------------------------------

        "eddx",
        "eddx_1",
        "eddx_2",

        "eddx_clean",
        "eddx_1_clean",
        "eddx_2_clean",

        "injury_icd_any",

        # ----------------------------------------------------
        # Dictionary match information
        # ----------------------------------------------------

        f"{category_name}_seed_matches",
        f"{category_name}_seed_match_count",
        f"{category_name}_matching_fields",
        f"{category_name}_matched_text",
        f"{category_name}_matched_snippet"
    ]

    return [
        column
        for column in preferred_columns
        if column in data.columns
    ]


def create_manual_review_sample(
    candidates,
    category_name
):
    """
    Randomly select a manual review sample from remaining
    unreviewed candidate presentations.
    """

    review_columns = (
        get_review_columns(
            candidates,
            category_name
        )
    )

    candidates_for_review = (
        candidates[
            review_columns
        ]
        .copy()
    )

    review_size = min(
        REVIEW_SAMPLE_SIZE,
        len(
            candidates_for_review
        )
    )

    if review_size > 0:

        review_sample = (
            candidates_for_review
            .sample(
                n=review_size,
                random_state=RANDOM_SEED
            )
            .copy()
        )

    else:

        review_sample = (
            candidates_for_review
            .copy()
        )

    # --------------------------------------------------------
    # Manual review fields
    # --------------------------------------------------------

    review_sample[
        "manual_status"
    ] = ""

    review_sample[
        "manual_review_outcome"
    ] = ""

    review_sample[
        "include_expression_candidates"
    ] = ""

    review_sample[
        "exclude_expression_candidates"
    ] = ""

    review_sample[
        "note"
    ] = ""

    return review_sample


def save_manual_review(
    review_sample
):
    """
    Save the manual review CSV.

    This is the only CSV generated by this pipeline.
    """

    review_sample.to_csv(
        MANUAL_REVIEW_FILE,
        index=False,
        encoding="utf-8-sig"
    )


# ============================================================
# 10. MAIN PIPELINE
# ============================================================

def main():

    print("=" * 72)
    print("MANUAL REVIEW SAMPLE GENERATOR")
    print("=" * 72)

    print(
        f"\nCategory: {CATEGORY}"
    )

    print(
        f"Review sample size: "
        f"{REVIEW_SAMPLE_SIZE}"
    )

    # --------------------------------------------------------
    # Validate project structure
    # --------------------------------------------------------

    validate_input_file()

    validate_folders()

    # --------------------------------------------------------
    # Load include dictionary
    # --------------------------------------------------------

    print(
        "\nLoading include dictionary..."
    )

    include_rules = load_dictionary(
        INCLUDE_DICTIONARY_FILE,
        required=True
    )

    print(
        f"Include rules loaded: "
        f"{len(include_rules):,}"
    )

    # --------------------------------------------------------
    # Load exclude dictionary
    # --------------------------------------------------------

    print(
        "\nLoading exclude dictionary..."
    )

    exclude_rules = load_dictionary(
        EXCLUDE_DICTIONARY_FILE,
        required=False
    )

    if exclude_rules:

        print(
            f"Exclude rules loaded: "
            f"{len(exclude_rules):,}"
        )

    else:

        print(
            "No exclude rules currently available."
        )

    # --------------------------------------------------------
    # Read development data
    # --------------------------------------------------------

    print(
        "\nReading development data..."
    )

    data = pd.read_csv(
        INPUT_FILE,
        low_memory=False
    )

    print(
        f"Rows loaded: "
        f"{len(data):,}"
    )

    print(
        f"Columns loaded: "
        f"{len(data.columns):,}"
    )

    # --------------------------------------------------------
    # Validate required dataset columns
    # --------------------------------------------------------

    validate_columns(
        data,
        TEXT_COLUMNS_CLEAN
        +
        TEXT_COLUMNS_RAW
        +
        RECORD_ID_COLUMNS
    )

    # --------------------------------------------------------
    # Remove records already manually reviewed
    # --------------------------------------------------------

    print(
        "\nChecking previously reviewed records..."
    )

    (
        data,
        reviewed_records_removed
    ) = remove_previously_reviewed_records(
        data
    )

    print(
        f"Previously reviewed records removed: "
        f"{reviewed_records_removed:,}"
    )

    print(
        f"Records remaining for search: "
        f"{len(data):,}"
    )

    # --------------------------------------------------------
    # Combine cleaned free-text fields
    # --------------------------------------------------------

    print(
        "\nCombining cleaned text fields..."
    )

    data[
        "combined_text_clean"
    ] = data.apply(
        combine_text_fields,
        axis=1,
        text_columns=TEXT_COLUMNS_CLEAN
    )

    # --------------------------------------------------------
    # Apply include and exclude dictionaries
    # --------------------------------------------------------

    candidates = (
        create_category_candidates(
            data,
            CATEGORY,
            include_rules,
            exclude_rules
        )
    )

    # --------------------------------------------------------
    # Create manual review sample
    # --------------------------------------------------------

    print(
        "\nCreating manual review sample..."
    )

    review_sample = (
        create_manual_review_sample(
            candidates,
            CATEGORY
        )
    )

    print(
        f"Manual review records selected: "
        f"{len(review_sample):,}"
    )

    # --------------------------------------------------------
    # Save manual review file
    # --------------------------------------------------------

    print(
        "\nSaving manual review file..."
    )

    save_manual_review(
        review_sample
    )

    print(
        "\nManual review file saved to:"
    )

    print(
        MANUAL_REVIEW_FILE
    )

    # --------------------------------------------------------
    # Finish
    # --------------------------------------------------------

    print(
        "\nPipeline completed successfully."
    )


if __name__ == "__main__":
    main()