# COMMENTS: By configuring the API KEY, and the selected AI- Video, ID in the config of settings.ini file. So, the overall python script
# will extract the required comments- ID, Author name, comments and the date of comment for further cleaning, processing of text to split into quarantine and valid records 
# to integrate it in the postfre sql #

# Initial, import all the required libraries and modules #

import configparser
import json
import logging
import random
import time

from pathlib import Path
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError


# ==================================================
# STEP 1: DEFINE PROJECT DIRECTORY
# ==================================================

BASE_DIR = Path(__file__).resolve().parent.parent


# ==================================================
# STEP 2: LOAD CONFIGURATION FILE
# ==================================================

config = configparser.ConfigParser()

config_path = BASE_DIR / "config" / "settings.ini"

if not config_path.exists():
    raise FileNotFoundError(
        f"Configuration file not found: {config_path}"
    )

config.read(config_path, encoding="utf-8")


# Read YouTube API configuration

api_key = config.get(
    "extraction",
    "youtube_api_key"
).strip()

video_id = config.get(
    "extraction",
    "target_id"
).strip()

source_platform = config.get(
    "extraction",
    "source_platform"
).strip()

max_records = config.getint(
    "extraction",
    "max_records"
)

min_delay = config.getfloat(
    "extraction",
    "min_delay_sec"
)

max_delay = config.getfloat(
    "extraction",
    "max_delay_sec"
)


# Read output paths

raw_json_path = BASE_DIR / config.get(
    "paths",
    "raw_json_file"
)

log_path = BASE_DIR / config.get(
    "paths",
    "log_file"
)


# ==================================================
# STEP 3: VALIDATE CONFIGURATION
# ==================================================

if not api_key or "YOUR_" in api_key or "REPLACE_WITH" in api_key:
    raise ValueError(
        "Please configure a valid YouTube API key."
    )

if not video_id or "YOUR_" in video_id or "REPLACE_WITH" in video_id:
    raise ValueError(
        "Please configure a valid YouTube video ID."
    )

if not 50 <= max_records <= 100:
    raise ValueError(
        "Maximum records must be between 50 and 100."
    )

if min_delay < 0 or max_delay < min_delay:
    raise ValueError(
        "Invalid delay configuration."
    )


# ==================================================
# STEP 4: CREATE OUTPUT DIRECTORIES
# ==================================================

raw_json_path.parent.mkdir(
    parents=True,
    exist_ok=True
)

log_path.parent.mkdir(
    parents=True,
    exist_ok=True
)


# ==================================================
# STEP 5: CONFIGURE LOGGING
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

logger.info("YouTube ingestion pipeline initialized.")
logger.info("Configuration loaded successfully.")


# ==================================================
# STEP 6: CREATE YOUTUBE API CLIENT
# ==================================================

def create_youtube_client(api_key):

    try:

        youtube = build(
            "youtube",
            "v3",
            developerKey=api_key,
            cache_discovery=False
        )

        logger.info(
            "YouTube API client initialized successfully."
        )

        return youtube

    except Exception:

        logger.exception(
            "Failed to initialize YouTube API client."
        )

        raise


# ==================================================
# STEP 7: EXTRACT YOUTUBE COMMENTS
# ==================================================

def extract_youtube_comments(
    youtube,
    video_id,
    max_records,
    min_delay,
    max_delay
):

    all_comments = []

    page_token = None

    request_count = 0

    logger.info(
        f"Starting extraction for video: {video_id}"
    )

    logger.info(
        f"Maximum comment limit: {max_records}"
    )

    while len(all_comments) < max_records:

        remaining_records = (
            max_records - len(all_comments)
        )

        request_parameters = {
            "part": "snippet",
            "videoId": video_id,
            "maxResults": min(100, remaining_records)
        }

        if page_token:
            request_parameters["pageToken"] = page_token

        try:

            logger.info(
                "Sending YouTube API request..."
            )

            response = youtube.commentThreads().list(
                **request_parameters
            ).execute()

            request_count += 1

        except HttpError as error:

            logger.error(
                f"YouTube API request failed: {error}"
            )

            raise

        items = response.get("items", [])

        if not items:

            logger.warning(
                "No comments returned by the API."
            )

            break

        for item in items:

            if len(all_comments) >= max_records:
                break

            # Preserve original API response
            all_comments.append(item)

        logger.info(
            f"Comments collected: {len(all_comments)}"
        )

        # Check whether another page exists

        page_token = response.get(
            "nextPageToken"
        )

        if not page_token:

            logger.info(
                "No additional comment pages available."
            )

            break

        # Introduce randomized delay between requests

        if len(all_comments) < max_records:

            delay = random.uniform(
                min_delay,
                max_delay
            )

            logger.info(
                f"Waiting {delay:.2f} seconds..."
            )

            time.sleep(delay)

    logger.info(
        f"Extraction completed. Total comments: "
        f"{len(all_comments)}"
    )

    logger.info(
        f"Total API requests: {request_count}"
    )

    # IMPORTANT: Return extracted comments

    return all_comments


# ==================================================
# STEP 8: SAVE RAW COMMENTS AS JSON
# ==================================================

def save_raw_comments(
    comments,
    output_path
):

    try:

        with open(
            output_path,
            "w",
            encoding="utf-8"
        ) as file:

            json.dump(
                comments,
                file,
                indent=4,
                ensure_ascii=False
            )

        logger.info(
            f"Raw JSON successfully saved: {output_path}"
        )

        logger.info(
            f"Total records saved: {len(comments)}"
        )

    except (OSError, TypeError) :

        logger.exception(
            "Failed to save raw JSON file."
        )

        raise


# ==================================================
# STEP 9: MAIN PIPELINE EXECUTION
# ==================================================

def run_pipeline():

    try:

        logger.info(
            "========== PIPELINE STARTED =========="
        )

        # Create YouTube API client

        youtube = create_youtube_client(
            api_key
        )

        # Extract comments

        comments = extract_youtube_comments(
            youtube,
            video_id,
            max_records,
            min_delay,
            max_delay
        )

        print(
            "\nTotal comments extracted:",
            len(comments)
        )

        # Save original API responses

        save_raw_comments(
            comments,
            raw_json_path
        )

        # Verify output file

        with open(
            raw_json_path,
            "r",
            encoding="utf-8"
        ) as file:

            saved_data = json.load(file)

        if not isinstance(saved_data, list):

            raise ValueError(
                "JSON output is not a list."
            )

        if len(saved_data) != len(comments):

            raise ValueError(
                "Saved record count does not match extracted count."
            )

        logger.info(
            "JSON verification successful."
        )

        logger.info(
            "========== PIPELINE COMPLETED =========="
        )

        print("\nExtraction successful!")
        print("Output file:", raw_json_path)
        print("Records saved:", len(saved_data))

    except Exception:

        logger.exception(
            "Pipeline execution failed."
        )

        raise


# ==================================================
# STEP 10: PROGRAM ENTRY POINT
# ==================================================

if __name__ == "__main__":

    run_pipeline()
