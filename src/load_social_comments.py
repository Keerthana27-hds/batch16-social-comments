# COMMENTS: Checking the sqlalchemy connection with the postgre sql databases, to load the csv file into staging table and verify the records in sql by using queries #


# Install the required libraries #
import configparser
import logging

from pathlib import Path

import pandas as pd

from sqlalchemy import create_engine, URL, text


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
        f"Configuration file not found: {config_path}"
    )

config.read(config_path, encoding="utf-8")

# Database configuration

db_host = config.get("database", "host")
db_port = config.getint("database", "port")
db_name = config.get("database", "dbname")
db_user = config.get("database", "user")
db_password = config.get("database", "password")

# CSV configuration

csv_path = BASE_DIR / config.get(
    "paths", "cleaned_csv"
)


# ==================================================
# STEP 3: CONFIGURE LOGGING
# ==================================================

log_path = BASE_DIR / config.get(
    "paths", "log_file"
)

log_path.parent.mkdir(
    parents=True,
    exist_ok=True
)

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
# STEP 4: DEFINE DATABASE TABLES
# ==================================================

table_name = "stg_social_comments"
schema_name = "public"

audit_table = "etl_audit_log"


# ==================================================
# STEP 5: CREATE DATABASE CONNECTION
# ==================================================

def create_database_engine():

    try:

        database_url = URL.create(
            drivername="postgresql+psycopg2",
            username=db_user,
            password=db_password,
            host=db_host,
            port=db_port,
            database=db_name
        )

        engine = create_engine(
            database_url,
            pool_pre_ping=True
        )

        with engine.connect() as connection:

            connection.execute(
                text("SELECT 1")
            )

        logger.info(
            "PostgreSQL connection established successfully."
        )

        return engine

    except Exception:

        logger.exception(
            "Database connection failed."
        )

        raise


# ==================================================
# STEP 6: READ CLEANED CSV FILE
# ==================================================

def read_cleaned_data(file_path):

    logger.info(
        "Reading cleaned CSV file."
    )

    if not file_path.exists():

        raise FileNotFoundError(
            f"Cleaned CSV not found: {file_path}"
        )

    df = pd.read_csv(
        file_path,
        encoding="utf-8-sig"
    )

    if df.empty:

        raise ValueError(
            "Cleaned CSV contains no records."
        )

    logger.info(
        f"Loaded {len(df)} records from CSV."
    )

    return df


# ==================================================
# STEP 7: VALIDATE CSV COLUMNS
# ==================================================

def validate_data(df):

    required_columns = [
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

    missing_columns = [
        column
        for column in required_columns
        if column not in df.columns
    ]

    if missing_columns:

        raise ValueError(
            f"Missing CSV columns: {missing_columns}"
        )

    if df["comment_id"].isna().any():

        raise ValueError(
            "CSV contains missing comment IDs."
        )

    if df["comment_id"].duplicated().any():

        raise ValueError(
            "CSV contains duplicate comment IDs."
        )

    # Convert dates

    df["comment_date"] = pd.to_datetime(
        df["comment_date"],
        errors="coerce"
    ).dt.date

    # Convert numeric columns

    df["char_count"] = pd.to_numeric(
        df["char_count"],
        errors="raise"
    ).astype(int)

    df["word_count"] = pd.to_numeric(
        df["word_count"],
        errors="raise"
    ).astype(int)

    df["rating"] = pd.to_numeric(
        df["rating"],
        errors="coerce"
    )

    # Convert keyword flag to Boolean

    df["keyword_flag"] = (
        df["keyword_flag"]
        .astype(str)
        .str.strip()
        .str.lower()
        .map({
            "true": True,
            "false": False,
            "1": True,
            "0": False
        })
    )

    if df["keyword_flag"].isna().any():

        raise ValueError(
            "Invalid keyword_flag values found."
        )

    logger.info(
        "CSV validation completed successfully."
    )

    return df[required_columns]


# ==================================================
# STEP 8: LOAD DATA INTO POSTGRESQL
# ==================================================

def load_data_to_postgres(engine, df):

    logger.info(
        "Starting PostgreSQL data loading."
    )

    try:

        with engine.begin() as connection:

            # Clear previous staging records

            connection.execute(
                text(
                    "DELETE FROM public.stg_social_comments"
                )
            )

            # Insert cleaned CSV records

            df.to_sql(
                name=table_name,
                con=connection,
                schema=schema_name,
                if_exists="append",
                index=False,
                chunksize=500
            )

        logger.info(
            f"Successfully loaded {len(df)} records."
        )

    except Exception:

        logger.exception(
            "PostgreSQL data loading failed."
        )

        raise


# ==================================================
# STEP 9: VERIFY LOADED RECORDS
# ==================================================

def verify_loaded_data(engine):

    query = text(
        """
        SELECT COUNT(*)
        FROM public.stg_social_comments;
        """
    )

    with engine.connect() as connection:

        result = connection.execute(
            query
        ).scalar_one()

    logger.info(
        f"Database verification completed: {result} records."
    )

    return result


# ==================================================
# STEP 10: AUTOMATIC AUDIT LOGGING
# ==================================================

def insert_audit_record(
    engine,
    records_processed,
    process_status,
    process_message
):

    audit_query = text(
        """
        INSERT INTO public.etl_audit_log
        (
            process_name,
            target_table,
            records_processed,
            process_status,
            process_message,
            execution_time
        )
        VALUES
        (
            :process_name,
            :target_table,
            :records_processed,
            :process_status,
            :process_message,
            CURRENT_TIMESTAMP
        );
        """
    )

    with engine.begin() as connection:

        connection.execute(
            audit_query,
            {
                "process_name": "Social Comments ETL",
                "target_table": "stg_social_comments",
                "records_processed": records_processed,
                "process_status": process_status,
                "process_message": process_message
            }
        )

    logger.info(
        f"Audit record inserted successfully: {process_status}"
    )


# ==================================================
# STEP 11: MAIN PIPELINE EXECUTION
# ==================================================

def run_loading_pipeline():

    engine = None

    records_processed = 0
    audit_written = False

    try:

        logger.info(
            "========== DATABASE LOADING STARTED =========="
        )

        # Create database connection

        engine = create_database_engine()

        # Read cleaned CSV

        df = read_cleaned_data(csv_path)
        # Validate CSV

        df = validate_data(df)

        print(
            "\nRecords ready for loading:",
            len(df)
        )

        # Load records

        load_data_to_postgres(
            engine,
            df
        )

        records_processed = len(df)

        # Verify database records

        database_count = verify_loaded_data(
            engine
        )

        if database_count != len(df):

            raise ValueError(
                "Database record count does not match CSV record count."
            )

        # Insert SUCCESS audit record

        insert_audit_record(
            engine=engine,
            records_processed=records_processed,
            process_status="SUCCESS",
            process_message=(
                f"Successfully loaded {records_processed} "
                "cleaned social comments into PostgreSQL."
            )
        )

        audit_written = True

        # Display summary

        print("\n========== LOADING SUMMARY ==========")

        print(
            "CSV records:",
            len(df)
        )

        print(
            "Database records:",
            database_count
        )

        print(
            "Audit records:",
            "1 SUCCESS record inserted"
        )

        print(
            "Loading status: SUCCESS"
        )

        logger.info(
            "========== DATABASE LOADING COMPLETED =========="
        )

    except Exception as error:

        logger.exception(
            "Database loading pipeline failed."
        )

        # Insert FAILED audit record

        if engine is not None and not audit_written:

            try:

                insert_audit_record(
                    engine=engine,
                    records_processed=records_processed,
                    process_status="FAILED",
                    process_message=str(error)[:2000]
                )

                audit_written = True

            except Exception:

                logger.exception(
                    "Failed to insert failure audit record."
                )

        raise

    finally:

        if engine is not None:

            engine.dispose()

            logger.info(
                "Database connection resources released."
            )


# ==================================================
# STEP 12: PROGRAM ENTRY POINT
# ==================================================

if __name__ == "__main__":

    run_loading_pipeline()
