import os
import jwt
from dotenv import load_dotenv
from jwt.exceptions import (
    ExpiredSignatureError,
    InvalidSignatureError,
    InvalidTokenError,
    PyJWTError
)
from APIAuth.token_database import verify_active_token
from utils.logger import get_logger

load_dotenv()
logger = get_logger(__name__)

def verify_jwt(token: str):
    """
    Verify JWT signature, validity and active token status.
    """
    logger.info("JWT verification started")
    try:
        # Validate token input
        logger.debug("Validating JWT input")
        if not isinstance(token, str) or not token.strip():
            raise ValueError("JWT token is required.")
        jwt_secret = os.getenv("JWT_SECRET")
        jwt_algorithm = os.getenv("JWT_ALGORITHM", "HS256")
        if not jwt_secret:
            raise ValueError("JWT_SECRET is not configured.")
        if jwt_algorithm != "HS256":
            raise ValueError("Unsupported JWT algorithm.")
        if len(jwt_secret.encode("utf-8")) < 32:
            raise ValueError("JWT_SECRET must contain at least 32 bytes.")
        logger.debug("JWT configuration validation successful")
        # Verify JWT signature and decode payload
        logger.debug("Verifying JWT signature and decoding payload")
        payload = jwt.decode(
            token.strip(),
            jwt_secret,
            algorithms=[jwt_algorithm],
            options={
                "require": ["jti", "iat"]
            }
        )
        logger.debug("JWT signature and payload verification successful")
        # Verify token against active database record
        logger.debug("Checking JWT active-token status")
        db_response = verify_active_token(payload["jti"])
        if not db_response["success"]:
            logger.warning("JWT rejected: token is not active")
            return {
                "success": False,
                "error": db_response["error"]
            }
        logger.info("JWT verified successfully")
        return {
            "success": True,
            "message": "JWT verified successfully.",
            "payload": payload
        }
    except ValueError as e:
        logger.warning("JWT validation failed: %s", e)
        return {
            "success": False,
            "error": str(e)
        }
    except ExpiredSignatureError:
        logger.warning("JWT verification failed: token has expired")
        return {
            "success": False,
            "error": "JWT has expired."
        }
    except InvalidSignatureError:
        logger.warning("JWT verification failed: invalid signature")
        return {
            "success": False,
            "error": "Invalid JWT signature."
        }
    except InvalidTokenError:
        logger.warning("JWT verification failed: invalid token")
        return {
            "success": False,
            "error": "Invalid JWT token."
        }
    except PyJWTError:
        logger.exception("JWT verification failed due to a PyJWT error")
        return {
            "success": False,
            "error": "JWT verification failed."
        }
    except Exception:
        logger.exception("Unexpected error during JWT verification")
        return {
            "success": False,
            "error": "An unexpected error occurred during JWT verification."
        }

if __name__ == "__main__":
    import json
    from APIAuth.generate_jwt import generate_jwt
    generated = generate_jwt()
    if generated["success"]:
        result = verify_jwt(generated["token"])
    else:
        result = generated
    print(json.dumps(result, indent=4))
