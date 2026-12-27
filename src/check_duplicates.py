# COMMENTS: This script checks for the duplicates comment from the access of youtube video ID thorug API KEY #

# Installing the libraries #
import json
from pathlib import Path
from collections import Counter

# STEP 1: Define the JSON file path
BASE_DIR = Path(__file__).resolve().parent.parent
JSON_FILE = BASE_DIR / "output" / "raw_comments.json"

# STEP 2: Read the raw JSON file
with open(JSON_FILE, "r", encoding="utf-8") as file:
    raw_data = json.load(file)

# STEP 3: Extract comment IDs from nested JSON
comment_ids = []

def extract_comment_ids(data, parent_key=None):

    if isinstance(data, dict):

        # Identify actual YouTube comment objects
        if (
            data.get("kind") == "youtube#comment"
            or parent_key == "topLevelComment"
        ):
            comment_id = data.get("id")

            if comment_id:
                comment_ids.append(comment_id)

        # Recursively inspect nested dictionaries
        for key, value in data.items():
            extract_comment_ids(value, key)

    elif isinstance(data, list):

        # Inspect every item in a list
        for item in data:
            extract_comment_ids(item)


# STEP 4: Execute extraction
extract_comment_ids(raw_data)

# STEP 5: Calculate duplicate records
total_ids = len(comment_ids)
unique_ids = len(set(comment_ids))
duplicate_count = total_ids - unique_ids

# STEP 6: Display verification results
print("\n========== DUPLICATE VERIFICATION ==========")

print("Total raw JSON records:", total_ids)
print("Comment IDs identified:", total_ids)
print("Unique comment IDs:", unique_ids)
print("Duplicate comment IDs:", duplicate_count)

print("============================================")

# STEP 7: Display verification status
if duplicate_count == 0:
    print("Status: No duplicate comment IDs found.")
else:
    print("Status: Duplicate comment IDs detected.")

print("\nVerification completed successfully.")
