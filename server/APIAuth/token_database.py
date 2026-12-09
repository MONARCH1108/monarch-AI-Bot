from uuid import UUID
from psycopg import Error as PsycopgError
from auth.database import get_db_connection
from utils.logger import get_logger

logger = get_logger(__name__)

def store_active_token(jti: str):
    """
    Store or replace the currently active JWT identifier.
    Only one active token is maintained.
    """
    logger.info("Active JWT token storage started")
    try:
        logger.debug("Validating JWT ID for token storage")
        if not isinstance(jti, str) or not jti.strip():
            raise ValueError("JWT ID is required.")
        try:
            jti = UUID(jti)
        except ValueError:
            raise ValueError("Invalid JWT ID format.")
        logger.debug("JWT ID validation successful")
        logger.info("Storing active JWT token in database")
        with get_db_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO api_active_token (id, jti)
                    VALUES (1, %s)
                    ON CONFLICT (id)
                    DO UPDATE SET
                        jti = EXCLUDED.jti,
                        created_at = NOW()
                    RETURNING jti, created_at
                    """,
                    (jti,)
                )
                token = cursor.fetchone()
                logger.info("Active JWT token stored successfully")
                return {
                    "success": True,
                    "message": "Active JWT token stored successfully.",
                    "jti": str(token[0]),
                    "created_at": token[1].isoformat()
                }
    except ValueError as e:
        logger.warning("JWT token storage validation failed: %s", e)
        return {"success": False, "error": str(e)}
    except ConnectionError:
        logger.exception("Database connection failed while storing active JWT token")
        return {
            "success": False,
            "error": "Database connection failed."
        }
    except PsycopgError:
        logger.exception("Database error while storing active JWT token")
        return {
            "success": False,
            "error": "Database error while storing active JWT token."
        }
    except Exception:
        logger.exception("Unexpected error while storing active JWT token")
        return {
            "success": False,
            "error": "An unexpected error occurred."
        }

def verify_active_token(jti: str):
    """
    Verify whether the supplied JWT ID matches the active database token.
    """
    logger.info("Active JWT token verification started")
    try:
        logger.debug("Validating JWT ID for active-token verification")
        if not isinstance(jti, str) or not jti.strip():
            raise ValueError("JWT ID is required.")
        try:
            jti = UUID(jti)
        except ValueError:
            raise ValueError("Invalid JWT ID format.")
        logger.debug("JWT ID validation successful")
        logger.debug("Checking active JWT token in database")
        with get_db_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT jti
                    FROM api_active_token
                    WHERE id = 1 AND jti = %s
                    """,
                    (jti,)
                )
                token = cursor.fetchone()
                if not token:
                    logger.warning("JWT token rejected: revoked or no longer active")
                    return {
                        "success": False,
                        "error": "Token revoked or no longer valid."
                    }
                logger.info("Active JWT token verified successfully")
                return {
                    "success": True,
                    "message": "Active JWT token verified successfully."
                }
    except ValueError as e:
        logger.warning("JWT token verification validation failed: %s", e)
        return {"success": False, "error": str(e)}
    except ConnectionError:
        logger.exception("Database connection failed during active-token verification")
        return {
            "success": False,
            "error": "Database connection failed."
        }
    except PsycopgError:
        logger.exception("Database error during active-token verification")
        return {
            "success": False,
            "error": "Database error during token verification."
        }
    except Exception:
        logger.exception("Unexpected error during active-token verification")
        return {
            "success": False,
            "error": "An unexpected error occurred during token verification."
        }

if __name__ == "__main__":
    import json
    # Test currently active token
    result = verify_active_token(
        "ba329b00-c3c2-41d9-bc40-49e9b50526ec"
    )
    print(json.dumps(result, indent=4))
