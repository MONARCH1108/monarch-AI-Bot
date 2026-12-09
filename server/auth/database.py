import os
import psycopg
from dotenv import load_dotenv
from utils.logger import get_logger

load_dotenv()
logger = get_logger(__name__)

def get_db_connection():
    """
    Establish a connection to Neon PostgreSQL.
    """
    logger.debug("Starting database connection")
    database_url = os.getenv("DATABASE_URL")
    if not database_url:
        logger.error("DATABASE_URL environment variable is not configured")
        raise ValueError("DATABASE_URL is not configured")
    try:
        connection = psycopg.connect(database_url)
        logger.info("Database connection established successfully")
        return connection
    except psycopg.Error as e:
        logger.exception("Failed to establish database connection")
        raise ConnectionError(
            f"Failed to connect to Neon PostgreSQL: {e}"
        ) from e

if __name__ == "__main__":
    try:
        conn = get_db_connection()
        print("Successfully connected to Neon PostgreSQL!")
        conn.close()
        logger.info("Database connection closed successfully")
    except Exception as e:
        logger.exception("Database connection test failed")
        print(f"Connection failed: {e}")
