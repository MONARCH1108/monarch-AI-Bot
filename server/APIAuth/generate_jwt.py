import os
from uuid import uuid4
from datetime import datetime, timezone
import jwt
from dotenv import load_dotenv
from jwt.exceptions import PyJWTError
from utils.logger import get_logger

load_dotenv()
logger = get_logger(__name__)

def generate_jwt():
    """
    Generate a signed JWT access token.
    The token has no expiration time.
    Uses HS256 signing algorithm.
    """
    logger.info("JWT generation started")
    try:
        # Retrieve JWT configuration
        logger.debug("Retrieving JWT configuration")
        jwt_secret = os.getenv("JWT_SECRET")
        jwt_algorithm = os.getenv("JWT_ALGORITHM", "HS256")
        # Validate configuration
        logger.debug("Validating JWT configuration")
        if not jwt_secret:
            raise ValueError("JWT_SECRET is not configured.")
        if jwt_algorithm != "HS256":
            raise ValueError("Unsupported JWT algorithm.")
        if len(jwt_secret.encode("utf-8")) < 32:
            raise ValueError("JWT_SECRET must contain at least 32 bytes.")
        logger.debug("JWT configuration validation successful")
        # Prepare JWT payload
        payload = {
            "jti": str(uuid4()),
            "iat": datetime.now(timezone.utc)
        }
        logger.debug("JWT payload prepared")
        # Generate signed JWT
        logger.debug("Signing JWT using %s", jwt_algorithm)
        token = jwt.encode(
            payload,
            jwt_secret,
            algorithm=jwt_algorithm
        )
        logger.info("JWT generated successfully")
        return {
            "success": True,
            "message": "JWT generated successfully.",
            "token": token,
            "token_type": "Bearer",
            "jti": payload["jti"]
        }
    except ValueError as e:
        logger.warning("JWT configuration validation failed: %s", e)
        return {
            "success": False,
            "error": str(e)
        }
    except PyJWTError:
        logger.exception("JWT generation failed due to a PyJWT error")
        return {
            "success": False,
            "error": "JWT generation failed."
        }
    except Exception:
        logger.exception("Unexpected error during JWT generation")
        return {
            "success": False,
            "error": "An unexpected error occurred during JWT generation."
        }

if __name__ == "__main__":
    import json
    result = generate_jwt()
    print(json.dumps(result, indent=4))
