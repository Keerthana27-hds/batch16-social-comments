# Social Sentiment Ingestion & Text Preprocessing
### Batch 16 – Python Task 9

## 1. Project Overview

This project implements a Python-based Social Sentiment Ingestion and Text Preprocessing pipeline to extract, clean, transform, and store unstructured social media comments and user reviews.

The pipeline focuses on YouTube comments using the YouTube Data API and processes unstructured text into a structured format suitable for downstream analytics.

The cleaned data is loaded into a PostgreSQL staging table using SQLAlchemy, with automated audit logging and data reconciliation.

## 2. Business Scenario

In healthcare, pharmaceutical, and life sciences industries, customer feedback and public reviews provide valuable insights into product quality, customer satisfaction, and potential issues.

However, social media comments and reviews contain unstructured text, HTML tags, URLs, emojis, duplicate records, and inconsistent date formats.

This project addresses these challenges through automated extraction, text preprocessing, data quality validation, and database integration.

## 3. Project Objectives

- Extract public YouTube comments using the YouTube Data API.
- Store raw extracted data in JSON format.
- Clean HTML tags, URLs, and unnecessary whitespace.
- Standardize author names and date formats.
- Identify and remove duplicate records.
- Quarantine invalid and short-text records.
- Generate character count, word count, and keyword flags.
- Load cleansed records into PostgreSQL.
- Implement automated audit logging.
- Perform record-level reconciliation to ensure data integrity.

## 4. Technologies Used

- Python 3.10+
- Pandas
- SQLAlchemy
- PostgreSQL
- Psycopg2
- YouTube Data API v3
- ConfigParser
- Regular Expressions (re)
- JSON
- Logging
- Git and GitHub

## 5. Project Directory Structure

```text
batch16-social-comments/
│
├── config/
│   ├── settings.ini
│   └── settings.example.ini
│
├── output/
│   ├── raw_comments.json
│   └── quarantined_comments.csv
│
├── sql/
│   └── create_social_comments_table.sql
│
├── logs/
│   └── social_ingestion.log
│
├── src/
│   └── ingest_social_comments.py
│
├── .gitignore
├── README.md
└── requirements.txt
```

## 6. Pipeline Workflow

### Step 1: Configuration Management
Read database credentials, API configuration, file paths, extraction limits, and preprocessing parameters from the configuration file.

### Step 2: Logging and Initialization
Initialize application logging, create required directories, establish the database connection, and execute the staging table schema.

### Step 3: Data Extraction
Extract public YouTube comments using the YouTube Data API with pagination and configured record limits.

### Step 4: Raw Data Storage
Preserve the original extracted comments in a JSON file for data lineage and traceability.

### Step 5: Text Preprocessing
Remove HTML tags, URLs, control characters, and unnecessary whitespace. Standardize author names and dates.

### Step 6: Data Quality and Quarantine
Identify duplicate records and isolate invalid records with rejection reasons such as EMPTY_TEXT and TOO_SHORT_SPAM.

### Step 7: Feature Engineering
Generate analytical features including character count, word count, and keyword flags.

### Step 8: Database Loading and Audit Logging
Load validated records into the PostgreSQL staging table and maintain execution audit information.

### Step 9: Reconciliation
Compare fetched, loaded, quarantined, and duplicate records to ensure that all records are accounted for.

## 7. Database Details

**Staging Table:** `stg_social_comments`

The table stores:

- comment_id
- source_platform
- source_target_id
- author_name
- rating
- comment_date
- cleaned_text
- char_count
- word_count
- keyword_flag
- loaded_at

**Audit Table:** `etl_audit_log`

The audit table maintains execution information, including process status, records processed, execution time, and process messages.

## 8. Data Quality Rules

| Validation | Description |
|---|---|
| EMPTY_TEXT | Rejects records containing empty cleaned text. |
| TOO_SHORT_SPAM | Rejects records below the configured minimum word count. |
| Duplicate Check | Removes duplicate comment IDs while retaining the first occurrence. |
| Author Validation | Replaces missing author names with ANONYMOUS. |
| Date Standardization | Converts dates into YYYY-MM-DD format. |

## 9. Reconciliation Logic

The pipeline follows the reconciliation equation:

**Fetched Records = Loaded Records + Quarantined Records + Duplicate Records**

This ensures that all fetched records are accounted for during processing.

## 10. How to Execute the Project

### Install Dependencies

```bash
pip install -r requirements.txt
```

### Configure Settings

Update `config/settings.ini` with the required PostgreSQL credentials and YouTube API configuration.

### Execute the Pipeline

```bash
python src/ingest_social_comments.py
```

Check the following outputs after execution:

- `output/raw_comments.json`
- `output/quarantined_comments.csv`
- `logs/social_ingestion.log`
- PostgreSQL staging and audit tables.

## 11. Expected Outcomes

- Structured social media comment records.
- Cleaned and standardized text data.
- Duplicate and invalid record identification.
- Automated database loading.
- Execution audit history.
- Successful data reconciliation.

## 12. Conclusion

This project demonstrates an end-to-end Python-based data ingestion and preprocessing workflow for unstructured social media data.

It combines API-based extraction, text cleansing, data quality validation, feature engineering, PostgreSQL integration, automated audit logging, and reconciliation to build a reliable and traceable data pipeline.

---

**Assignment:** Batch 16 – Python Task 9  
**Project:** Social Sentiment Ingestion & Text Preprocessing  
**Domain:** Social Media Analytics / Data Engineering

## 13. Project Status

- Data extraction: Implemented
- Text preprocessing: Implemented
- Duplicate detection: Implemented
- PostgreSQL integration: Implemented
- Automated audit logging: Implemented
- Data reconciliation: Verified
- GitHub version control: Implemented