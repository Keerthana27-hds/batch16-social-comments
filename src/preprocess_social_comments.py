# COMMENTS: With API - 1 key request with the selected of video key, extracted the 75 comments which is inconsistent format of nested dictionary format
# this preprocessing of overall python execution code, retrieve only the required features, clean the HTML Tags, whitespaces, emoji's and irrelevant information
# count the number of characters, words by tokenization for validation to split in to quarantine and valid records to integrate it in the postfre sql #


# Import all the required libraries #
import configparser
import json
import logging
import re
import html

from pathlib import Path

import pandas as pd
from bs4 import BeautifulSoup


# ==================================================
# STEP 1: DEFINE PROJECT DIRECTORY
# ==================================================

BASE_DIR = Path(__file__).resolve().parent.parent


# ==================================================
# STEP 2: LOAD CONFIGURATION
# ==================================================

config = configparser.ConfigParser()

config_path = BASE_DIR / "config" / "settings.ini"

if not config_path.exists():
    raise FileNotFoundError(
        "settings.ini file not found."
    )

config.read(config_path, encoding="utf-8")

raw_json_path = BASE_DIR / config.get(
    "paths", "raw_json_file"
)

quarantine_path = BASE_DIR / config.get(
    "paths", "quarantine_csv"
)

log_path = BASE_DIR / config.get(
    "paths", "log_file"
)

source_platform = config.get(
    "extraction", "source_platform"
)

min_word_count = config.getint(
    "preprocessing", "min_word_count"
)

flag_keywords = [
    word.strip().lower()
    for word in config.get(
        "preprocessing", "flag_keywords"
    ).split(",")
    if word.strip()
]


# ==================================================
# STEP 3: CREATE OUTPUT DIRECTORIES
# ==================================================

(BASE_DIR / "output").mkdir(
    parents=True,
    exist_ok=True
)

log_path.parent.mkdir(
    parents=True,
    exist_ok=True
)


# ==================================================
# STEP 4: CONFIGURE LOGGING
# ==================================================

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    handlers=[
        logging.FileHandler(
            log_path,
            encoding="utf-8"
        ),
        logging.StreamHandler()
    ],
    force=True
)

logger = logging.getLogger(__name__)


# ==================================================
# STEP 5: LOAD RAW JSON DATA
# ==================================================

def load_raw_comments(file_path):

    logger.info("Loading raw YouTube JSON data.")

    if not file_path.exists():
        raise FileNotFoundError(
            f"Raw JSON file not found: {file_path}"
        )

    with open(
        file_path,
        "r",
        encoding="utf-8"
    ) as file:

        raw_data = json.load(file)

    if not isinstance(raw_data, list):
        raise ValueError(
            "Expected raw JSON to contain a list."
        )

    logger.info(
        f"Loaded {len(raw_data)} raw records."
    )

    return raw_data


# ==================================================
# STEP 6: EXTRACT NESTED JSON FIELDS
# ==================================================

def extract_comment_fields(raw_data):

    records = []

    for item in raw_data:

        thread_snippet = item.get(
            "snippet", {}
        )

        top_comment = thread_snippet.get(
            "topLevelComment", {}
        )

        comment_snippet = top_comment.get(
            "snippet", {}
        )

        record = {
            "comment_id": top_comment.get("id"),

            "source_platform": source_platform,

            "source_target_id": thread_snippet.get(
                "videoId"
            ),

            "author_name": comment_snippet.get(
                "authorDisplayName"
            ),

            "rating": None,

            "comment_date": comment_snippet.get(
                "publishedAt"
            ),

            "raw_text": comment_snippet.get(
                "textOriginal"
            ) or comment_snippet.get(
                "textDisplay"
            )
        }

        records.append(record)

    logger.info(
        f"Extracted {len(records)} comment records."
    )

    return records


# ==================================================
# STEP 7: CLEAN COMMENT TEXT
# ==================================================

def clean_comment_text(text):

    if not isinstance(text, str):
        return ""

    # Decode HTML entities

    text = html.unescape(text)

    # Remove HTML tags

    text = BeautifulSoup(
        text,
        "html.parser"
    ).get_text(separator=" ")

    # Remove URLs

    text = re.sub(
        r"https?://\S+|www\.\S+",
        "",
        text
    )

    # Normalize unnecessary whitespace

    text = re.sub(
        r"\s+",
        " ",
        text
    ).strip()

    return text


# ==================================================
# STEP 8: FEATURE ENGINEERING
# ==================================================

def calculate_features(text):

    # Character count

    char_count = len(text)

    # Word count

    words = re.findall(
        r"\b\w+\b",
        text
    )

    word_count = len(words)

    # Keyword detection

    text_lower = text.lower()

    keyword_flag = any(
        re.search(
            r"\b" + re.escape(keyword) + r"\b",
            text_lower
        )
        for keyword in flag_keywords
    )

    return char_count, word_count, keyword_flag


# ==================================================
# STEP 9: VALIDATE AND TRANSFORM RECORDS
# ==================================================

def preprocess_comments(records):

    valid_records = []

    quarantined_records = []

    seen_ids = set()

    for record in records:

        reason = None

        comment_id = record.get("comment_id")

        author_name = record.get("author_name")

        raw_text = record.get("raw_text")

        # Validate comment ID

        if not comment_id:

            reason = "Missing comment ID"

        elif comment_id in seen_ids:

            reason = "Duplicate comment ID"

        else:

            seen_ids.add(comment_id)

        # Validate author

        if reason is None and not author_name:

            reason = "Missing author name"

        # Clean comment text

        cleaned_text = clean_comment_text(
            raw_text
        )

        # Validate comment text

        if reason is None and not cleaned_text:

            reason = "Empty comment text"

        # Calculate features

        char_count, word_count, keyword_flag = (
            calculate_features(cleaned_text)
        )

        # Validate minimum word count

        if (
            reason is None
            and word_count < min_word_count
        ):

            reason = (
                f"Comment contains fewer than "
                f"{min_word_count} words"
            )

        # Send invalid records to quarantine

        if reason:

            quarantine_record = record.copy()

            quarantine_record["cleaned_text"] = (
                cleaned_text
            )

            quarantine_record["quarantine_reason"] = (
                reason
            )

            quarantined_records.append(
                quarantine_record
            )

            continue

        # Convert publication date

        published_date = record.get(
            "comment_date"
        )

        if published_date:

            published_date = pd.to_datetime(
                published_date,
                utc=True,
                errors="coerce"
            )

            if pd.isna(published_date):
                published_date = None

            else:
                published_date = (
                    published_date.date()
                )

        # Construct final clean record

        clean_record = {
            "comment_id": comment_id,

            "source_platform": record.get(
                "source_platform"
            ),

            "source_target_id": record.get(
                "source_target_id"
            ),

            "author_name": author_name,

            "rating": None,

            "comment_date": published_date,

            "cleaned_text": cleaned_text,

            "char_count": char_count,

            "word_count": word_count,

            "keyword_flag": keyword_flag
        }

        valid_records.append(
            clean_record
        )

    logger.info(
        f"Valid records: {len(valid_records)}"
    )

    logger.info(
        f"Quarantined records: {len(quarantined_records)}"
    )

    return valid_records, quarantined_records


# ==================================================
# STEP 10: SAVE PROCESSED DATA
# ==================================================

def save_processed_data(
    valid_records,
    quarantined_records
):

    # Convert valid records into DataFrame

    clean_df = pd.DataFrame(
        valid_records,
        columns=[
            "comment_id",
            "source_platform",
            "source_target_id",
            "author_name",
            "rating",
            "comment_date",
            "cleaned_text",
            "char_count",
            "word_count",
            "keyword_flag"
        ]
    )

    # Convert quarantined records into DataFrame

    quarantine_df = pd.DataFrame(
        quarantined_records
    )

    # Save clean records

    clean_output_path = (
        BASE_DIR / "output" / "cleaned_comments.csv"
    )

    clean_df.to_csv(
        clean_output_path,
        index=False,
        encoding="utf-8-sig"
    )

    # Save quarantined records

    quarantine_df.to_csv(
        quarantine_path,
        index=False,
        encoding="utf-8-sig"
    )

    logger.info(
        f"Clean data saved: {clean_output_path}"
    )

    logger.info(
        f"Quarantine data saved: {quarantine_path}"
    )

    return clean_df, quarantine_df


# ==================================================
# STEP 11: MAIN PIPELINE
# ==================================================

def run_preprocessing():

    logger.info(
        "========== PREPROCESSING STARTED =========="
    )

    raw_data = load_raw_comments(
        raw_json_path
    )

    records = extract_comment_fields(
        raw_data
    )

    valid_records, quarantined_records = (
        preprocess_comments(records)
    )

    clean_df, quarantine_df = save_processed_data(
        valid_records,
        quarantined_records
    )

    print("\n========== PREPROCESSING SUMMARY ==========")

    print("Total raw records:", len(raw_data))

    print("Valid records:", len(clean_df))

    print("Quarantined records:", len(quarantine_df))

    print(
        "Total processed records:",
        len(clean_df) + len(quarantine_df)
    )

    print("\nClean DataFrame preview:")

    print(
        clean_df.head()
    )

    logger.info(
        "========== PREPROCESSING COMPLETED =========="
    )


# ==================================================
# STEP 12: PROGRAM ENTRY POINT
# ==================================================

if __name__ == "__main__":

    run_preprocessing()
