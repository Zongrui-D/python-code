import os
import re
import pandas as pd

from collections import Counter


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

OUTPUT_FOLDER = os.path.join(
    BASE_FOLDER,
    "vocabulary_output_1000"
)


# Free-text fields explored
TEXT_COLUMNS_CLEAN = [
    "present_complaint_clean",
    "clinical_note_clean",
    "discharge_summary_clean"
]


# ============================================================
# 2. TEXT FUNCTIONS
# ============================================================
"""
    这部分只进行非常保守的清理：

        1. 缺失值 -> ""

        2. 转成小写

        3. 换行/Tab -> 空格

        4. 连续多个空格 -> 一个空格

        5. 删除首尾空格
"""
def clean_text(value):
    """
    Apply minimal text standardisation.

    This follows the same general approach used in the
    dictionary search pipeline.
    """

    if pd.isna(value):
        return ""

    text = str(value).lower()

    text = text.replace("\r", " ")
    text = text.replace("\n", " ")
    text = text.replace("\t", " ")

    text = re.sub(
        r"\s+",
        " ",
        text
    )

    return text.strip()

"""
作用：

        将一条 ED presentation 的多个 free-text 字段

        合并成一个完整文本。

"""
def combine_text_fields(row, text_columns):
    """
    Combine multiple free-text fields into one searchable text.
    """

    values = []

    for column in text_columns:

        text = clean_text(
            row[column]
        )

        if text:
            values.append(text)

    return " ".join(values)


"""
"patient fell at home, self-harm suspected." 
=>
        [

            "patient",

            "fell",

            "at",

            "home",

            "self-harm",

            "suspected"

        ]
"""
def tokenize_text(text):
    """
    Split cleaned English clinical text into word tokens.

    Examples retained:
        fall
        fell
        patient's
        self-harm

    Punctuation outside words is removed.
    """

    if not text:
        return []

    tokens = re.findall(
        r"\b[a-zA-Z][a-zA-Z'-]*\b",
        text.lower()
    )

    return tokens


"""
    作用：

        根据 token list 创建连续的 n-gram。
"""
def create_ngrams(tokens, n):
    """
    Create n-grams from a list of tokens.

    n = 1 -> unigram
    n = 2 -> bigram
    n = 3 -> trigram
    """

    if len(tokens) < n:
        return []

    if n == 1:
        return tokens

    ngrams = []

    for index in range(
        len(tokens) - n + 1
    ):

        gram = tokens[
            index:index + n
        ]

        phrase = " ".join(
            gram
        )

        ngrams.append(
            phrase
        )

    return ngrams


# ============================================================
# 3. VALIDATION FUNCTIONS
# ============================================================

def validate_input_file():

    if not os.path.exists(INPUT_FILE):

        raise FileNotFoundError(
            "Input data file was not found:\n"
            + INPUT_FILE
        )


def validate_columns(
    data,
    required_columns
):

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
# 4. BASIC TEXT SUMMARY
# ============================================================

def create_text_field_summary(data):
    """
    Summarise availability of each free-text field.
    """

    summary_rows = []

    total_records = len(data)

    for column in TEXT_COLUMNS_CLEAN:

        cleaned_values = (
            data[column]
            .fillna("")
            .astype(str)
            .apply(clean_text)
        )

        non_empty_count = (
            cleaned_values
            .ne("")
            .sum()
        )

        percentage = (
            non_empty_count
            / total_records
            * 100
            if total_records > 0
            else 0
        )

        summary_rows.append({
            "text_field": column,
            "total_records": total_records,
            "non_empty_records": int(
                non_empty_count
            ),
            "percent_non_empty": percentage
        })

    return pd.DataFrame(
        summary_rows
    )


# ============================================================
# 5. N-GRAM FREQUENCY FUNCTIONS
# ============================================================

def count_ngrams_for_series(
    text_series,
    n
):
    """
    Count both:

    1. total occurrences of each n-gram
    2. number of records containing each n-gram

    This distinction is important because a phrase may occur
    several times within a single ED presentation.
    """

    total_counter = Counter()
    record_counter = Counter()

    total_records = len(
        text_series
    )

    for value in text_series:

        text = clean_text(
            value
        )

        tokens = tokenize_text(
            text
        )

        ngrams = create_ngrams(
            tokens,
            n
        )

        # Total number of occurrences
        total_counter.update(
            ngrams
        )

        # Number of presentations containing the n-gram
        unique_ngrams = set(
            ngrams
        )

        record_counter.update(
            unique_ngrams
        )

    all_terms = set(
        total_counter.keys()
    )

    all_terms.update(
        record_counter.keys()
    )

    summary_rows = []

    for term in all_terms:

        total_occurrences = (
            total_counter[
                term
            ]
        )

        records_containing = (
            record_counter[
                term
            ]
        )

        percent_records = (
            records_containing
            / total_records
            * 100
            if total_records > 0
            else 0
        )

        summary_rows.append({
            "term": term,
            "total_occurrences": int(
                total_occurrences
            ),
            "records_containing": int(
                records_containing
            ),
            "percent_records": (
                percent_records
            )
        })

    result = pd.DataFrame(
        summary_rows
    )

    if len(result) > 0:

        result = result.sort_values(
            by=[
                "records_containing",
                "total_occurrences",
                "term"
            ],
            ascending=[
                False,
                False,
                True
            ]
        )

        result = result.reset_index(
            drop=True
        )

    return result


# ============================================================
# 6. FIELD-SPECIFIC FREQUENCY FUNCTIONS
# ============================================================

def create_field_specific_frequency(
    data,
    n
):
    """
    Count how many presentations contain each n-gram
    in each individual free-text field.

    Example output:

        term
        present_complaint_clean_records
        clinical_note_clean_records
        discharge_summary_clean_records
        any_text_records
    """

    field_counters = {}

    for column in TEXT_COLUMNS_CLEAN:

        counter = Counter()

        for value in data[column]:

            text = clean_text(
                value
            )

            tokens = tokenize_text(
                text
            )

            ngrams = create_ngrams(
                tokens,
                n
            )

            unique_ngrams = set(
                ngrams
            )

            counter.update(
                unique_ngrams
            )

        field_counters[column] = (
            counter
        )

    all_terms = set()

    for counter in field_counters.values():

        all_terms.update(
            counter.keys()
        )

    summary_rows = []

    for term in all_terms:

        row = {
            "term": term
        }

        any_text_records = 0

        for column in TEXT_COLUMNS_CLEAN:

            count = field_counters[
                column
            ][term]

            row[
                f"{column}_records"
            ] = int(
                count
            )

        summary_rows.append(
            row
        )

    result = pd.DataFrame(
        summary_rows
    )

    return result


# ============================================================
# 7. MERGE OVERALL AND FIELD-SPECIFIC RESULTS
# ============================================================

def create_complete_ngram_table(
    data,
    n
):
    """
    Create the final n-gram output table.
    """

    overall_table = (
        count_ngrams_for_series(
            data[
                "combined_text_clean"
            ],
            n
        )
    )

    field_table = (
        create_field_specific_frequency(
            data,
            n
        )
    )

    result = overall_table.merge(
        field_table,
        on="term",
        how="left"
    )

    return result


# ============================================================
# 8. SAVE OUTPUT FUNCTIONS
# ============================================================

def save_ngram_output(
    table,
    n
):
    """
    Save unigram, bigram or trigram table.
    """

    if n == 1:
        name = "unigram"

    elif n == 2:
        name = "bigram"

    elif n == 3:
        name = "trigram"

    else:
        name = f"{n}gram"

    output_file = os.path.join(
        OUTPUT_FOLDER,
        f"{name}_frequency.csv"
    )

    table.to_csv(
        output_file,
        index=False,
        encoding="utf-8-sig"
    )

    print(
        f"Saved {name}: "
        f"{len(table):,} unique terms"
    )


# ============================================================
# 9. MAIN PIPELINE
# ============================================================

def main():

    print("=" * 72)
    print("FREE-TEXT VOCABULARY EXPLORATION PIPELINE")
    print("=" * 72)

    # --------------------------------------------------------
    # Validate input
    # --------------------------------------------------------

    validate_input_file()

    os.makedirs(
        OUTPUT_FOLDER,
        exist_ok=True
    )

    # --------------------------------------------------------
    # Read development sample
    # --------------------------------------------------------

    print(
        "\nReading 1,000-record development sample..."
    )

    data = pd.read_csv(
        INPUT_FILE,
        low_memory=False
    )

    print(
        f"Rows loaded: {len(data):,}"
    )

    print(
        f"Columns loaded: {len(data.columns):,}"
    )

    # --------------------------------------------------------
    # Validate columns
    # --------------------------------------------------------

    validate_columns(
        data,
        TEXT_COLUMNS_CLEAN
    )

    # --------------------------------------------------------
    # Check free-text availability
    # --------------------------------------------------------

    print(
        "\nCreating text field summary..."
    )

    field_summary = (
        create_text_field_summary(
            data
        )
    )

    print(
        field_summary.to_string(
            index=False
        )
    )

    field_summary_file = (
        os.path.join(
            OUTPUT_FOLDER,
            "text_field_summary.csv"
        )
    )

    field_summary.to_csv(
        field_summary_file,
        index=False,
        encoding="utf-8-sig"
    )

    # --------------------------------------------------------
    # Combine clean text
    # --------------------------------------------------------

    print(
        "\nCombining free-text fields..."
    )

    data[
        "combined_text_clean"
    ] = data.apply(
        combine_text_fields,
        axis=1,
        text_columns=TEXT_COLUMNS_CLEAN
    )

    records_with_any_text = (
        data[
            "combined_text_clean"
        ]
        .ne("")
        .sum()
    )

    print(
        "Records with at least one "
        f"free-text field: "
        f"{records_with_any_text:,}"
    )

    # --------------------------------------------------------
    # Create unigrams
    # --------------------------------------------------------

    print(
        "\nCreating unigram frequencies..."
    )

    unigram_table = (
        create_complete_ngram_table(
            data,
            1
        )
    )

    save_ngram_output(
        unigram_table,
        1
    )

    # --------------------------------------------------------
    # Create bigrams
    # --------------------------------------------------------

    print(
        "\nCreating bigram frequencies..."
    )

    bigram_table = (
        create_complete_ngram_table(
            data,
            2
        )
    )

    save_ngram_output(
        bigram_table,
        2
    )

    # --------------------------------------------------------
    # Create trigrams
    # --------------------------------------------------------

    print(
        "\nCreating trigram frequencies..."
    )

    trigram_table = (
        create_complete_ngram_table(
            data,
            3
        )
    )

    save_ngram_output(
        trigram_table,
        3
    )

    # --------------------------------------------------------
    # Print examples
    # --------------------------------------------------------

    print(
        "\nTop 30 unigrams"
    )

    print(
        "-" * 72
    )

    print(
        unigram_table[
            [
                "term",
                "total_occurrences",
                "records_containing",
                "percent_records"
            ]
        ]
        .head(30)
        .to_string(
            index=False
        )
    )

    print(
        "\nTop 30 bigrams"
    )

    print(
        "-" * 72
    )

    print(
        bigram_table[
            [
                "term",
                "total_occurrences",
                "records_containing",
                "percent_records"
            ]
        ]
        .head(30)
        .to_string(
            index=False
        )
    )

    print(
        "\nTop 30 trigrams"
    )

    print(
        "-" * 72
    )

    print(
        trigram_table[
            [
                "term",
                "total_occurrences",
                "records_containing",
                "percent_records"
            ]
        ]
        .head(30)
        .to_string(
            index=False
        )
    )

    # --------------------------------------------------------
    # Finish
    # --------------------------------------------------------

    print(
        "\nFiles saved to:"
    )

    print(
        OUTPUT_FOLDER
    )

    print(
        "\nVocabulary exploration "
        "completed successfully."
    )


if __name__ == "__main__":
    main()