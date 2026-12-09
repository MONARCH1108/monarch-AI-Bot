import uuid
from psycopg.errors import (
    UniqueViolation,
    OperationalError,
    DataError,
    Error as PsycopgError
)
from auth.database import get_db_connection
from utils.logger import get_logger

logger = get_logger(__name__)

def signup(username: str):
    """
    Register a new guest user with a unique UUID.
    Usernames are case-sensitive.
    """
    logger.info("Guest signup process started")
    try:
        # Validate username
        logger.debug("Validating signup username")
        if not isinstance(username, str) or not username.strip():
            raise ValueError("Username is required.")
        username = username.strip()
        if len(username) > 50:
            raise ValueError("Username cannot exceed 50 characters.")
        logger.debug("Signup username validation successful")
        # Generate unique UUID
        user_uuid = uuid.uuid4()
        logger.debug("Generated UUID for new guest user")
        # Insert user into database
        logger.info("Creating guest user in database")
        with get_db_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO users (user_uuid, username)
                    VALUES (%s, %s)
                    RETURNING user_uuid, username, created_at
                    """,
                    (user_uuid, username)
                )
                user = cursor.fetchone()
                logger.info("Guest signup successful for user UUID %s", user[0])
                return {
                    "success": True,
                    "message": "Signup successful.",
                    "user": {
                        "user_uuid": str(user[0]),
                        "username": user[1],
                        "created_at": user[2].isoformat()
                    }
                }
    except ValueError as e:
        logger.warning("Signup validation failed: %s", e)
        return {
            "success": False,
            "error": str(e)
        }
    except UniqueViolation as e:
        logger.warning("Signup rejected due to unique constraint violation")
        if e.diag.constraint_name == "users_username_key":
            return {
                "success": False,
                "error": "Username already exists. Choose another username."
            }
        return {
            "success": False,
            "error": "A unique identifier conflict occurred. Please try again."
        }
    except OperationalError:
        logger.exception("Database connection failed during signup")
        return {
            "success": False,
            "error": "Database connection failed. Please try again later."
        }
    except DataError:
        logger.exception("Invalid database data during signup")
        return {
            "success": False,
            "error": "Invalid data provided for user registration."
        }
    except PsycopgError:
        logger.exception("Database error occurred during signup")
        return {
            "success": False,
            "error": "A database error occurred during registration."
        }
    except Exception:
        logger.exception("Unexpected error occurred during signup")
        return {
            "success": False,
            "error": "An unexpected error occurred. Please try again."
        }

if __name__ == "__main__":
    import json
    result = signup("monarch")
    print(json.dumps(result, indent=4))
