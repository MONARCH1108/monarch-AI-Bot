from uuid import UUID
from psycopg.errors import OperationalError, DataError, Error as PsycopgError
from auth.database import get_db_connection
from utils.logger import get_logger

logger = get_logger(__name__)

def login(username: str, user_uuid: str):
    """
    Authenticate an existing user using username and UUID.
    Login is permitted only within 24 hours of signup.
    """
    logger.info("Login process started")
    try:
        logger.debug("Validating login credentials")
        if not isinstance(username, str) or not username.strip():
            raise ValueError("Username is required.")
        if not isinstance(user_uuid, str) or not user_uuid.strip():
            raise ValueError("User UUID is required.")
        username = username.strip()
        try:
            user_uuid = UUID(user_uuid)
        except ValueError:
            raise ValueError("Invalid UUID format.")
        logger.debug("Login input validation successful")
        logger.info("Checking user credentials in database")
        with get_db_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT
                        user_uuid,
                        username,
                        created_at,
                        (created_at > NOW() - INTERVAL '24 hours') AS is_valid
                    FROM users
                    WHERE username = %s AND user_uuid = %s
                    """,
                    (username, user_uuid)
                )
                user = cursor.fetchone()
                if not user:
                    logger.warning("Login rejected: invalid username or UUID")
                    return {
                        "success": False,
                        "error": "Invalid username or UUID."
                    }
                if not user[3]:
                    logger.warning("Login rejected: account has expired")
                    return {
                        "success": False,
                        "error": "Account expired. The 24-hour signup period has ended."
                    }
                logger.info("Login successful for user UUID %s", user[0])
                return {
                    "success": True,
                    "message": "Login successful.",
                    "user": {
                        "user_uuid": str(user[0]),
                        "username": user[1],
                        "created_at": user[2].isoformat()
                    }
                }
    except ValueError as e:
        logger.warning("Login validation failed: %s", e)
        return {
            "success": False,
            "error": str(e)
        }
    except ConnectionError:
        logger.exception("Database connection failed during login")
        return {
            "success": False,
            "error": "Database connection failed. Please try again later."
        }
    except PsycopgError:
        logger.exception("Database error occurred during login")
        return {
            "success": False,
            "error": "A database error occurred during login."
        }
    except Exception:
        logger.exception("Unexpected error occurred during login")
        return {
            "success": False,
            "error": "An unexpected error occurred. Please try again."
        }

if __name__ == "__main__":
    import json
    result = login(
        username="Monarch_user",
        user_uuid="13a6aaf9-a69a-4b4c-915b-cd80093552dd"
    )
    print(json.dumps(result, indent=4))
