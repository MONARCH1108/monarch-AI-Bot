import os
import hmac
from dotenv import load_dotenv
from utils.logger import get_logger

load_dotenv()
logger = get_logger(__name__)

def verify_basic_auth(username: str, password: str):
    """
    Verify Basic Auth credentials against backend environment variables.
    """
    logger.info("Basic Auth verification started")
    try:
        # Validate input
        logger.debug("Validating Basic Auth input")
        if not isinstance(username, str) or not username:
            raise ValueError("Username is required.")
        if not isinstance(password, str) or not password:
            raise ValueError("Password is required.")
        logger.debug("Basic Auth input validation successful")
        # Retrieve credentials from environment
        logger.debug("Retrieving Basic Auth configuration")
        stored_username = os.getenv("API_AUTH_USERNAME")
        stored_password = os.getenv("API_AUTH_PASSWORD")
        if not stored_username or not stored_password:
            raise ValueError("Basic Auth credentials are not configured.")
        logger.debug("Basic Auth configuration retrieved successfully")
        # Secure credential comparison
        logger.debug("Comparing Basic Auth credentials")
        username_valid = hmac.compare_digest(
            username.encode("utf-8"),
            stored_username.encode("utf-8")
        )
        password_valid = hmac.compare_digest(
            password.encode("utf-8"),
            stored_password.encode("utf-8")
        )
        if not (username_valid and password_valid):
            logger.warning("Basic Auth verification failed: invalid credentials")
            return {
                "success": False,
                "error": "Invalid Basic Auth credentials."
            }
        logger.info("Basic Auth verification successful")
        return {
            "success": True,
            "message": "Basic Auth verification successful."
        }
    except ValueError as e:
        logger.warning("Basic Auth validation failed: %s", e)
        return {
            "success": False,
            "error": str(e)
        }
    except Exception:
        logger.exception("Unexpected error during Basic Auth verification")
        return {
            "success": False,
            "error": "An unexpected error occurred during Basic Auth verification."
        }

if __name__ == "__main__":
    import json
    result = verify_basic_auth(
        username=os.getenv("API_AUTH_USERNAME", ""),
        password=os.getenv("API_AUTH_PASSWORD", "")
    )
    print(json.dumps(result, indent=4))
