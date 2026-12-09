import time
from uuid import UUID
from auth.database import get_db_connection
import psycopg
from utils.logger import get_logger

logger = get_logger(__name__)

def get_all_chats(user_uuid: str):
    start_time = time.perf_counter()
    logger.info("Fetching all conversations | user_uuid=%s", user_uuid)
    try:
        if not user_uuid:
            raise ValueError("User UUID is required.")
        try:
            user_uuid = str(UUID(user_uuid))
            logger.debug("User UUID validated successfully")
        except ValueError:
            raise ValueError("Invalid user UUID format.")
        logger.debug("Establishing database connection for conversation retrieval")
        with get_db_connection() as connection:
            with connection.cursor() as cursor:
                logger.debug("Executing all conversations query | user_uuid=%s", user_uuid)
                cursor.execute(
                    """
                    SELECT
                        chat_id,
                        title,
                        created_at,
                        updated_at
                    FROM conversations
                    WHERE user_uuid = %s
                    ORDER BY updated_at DESC
                    """,
                    (user_uuid,)
                )
                conversations = cursor.fetchall()
                chats = [
                    {
                        "chat_id": str(row[0]),
                        "title": row[1],
                        "created_at": row[2].isoformat(),
                        "updated_at": row[3].isoformat()
                    }
                    for row in conversations
                ]
                elapsed_time = time.perf_counter() - start_time
                logger.info("Conversations retrieved successfully | user_uuid=%s | total=%s | duration=%.3fs", user_uuid, len(chats), elapsed_time)
                return {
                    "success": True,
                    "user_uuid": user_uuid,
                    "total_conversations": len(chats),
                    "conversations": chats
                }
    except ValueError as e:
        logger.warning("Conversation retrieval validation failed | user_uuid=%s | error=%s", user_uuid, e)
        return {
            "success": False,
            "error": str(e)
        }
    except psycopg.Error as e:
        logger.exception("Database error while retrieving conversations | user_uuid=%s", user_uuid)
        return {
            "success": False,
            "error": f"Database error: {e}"
        }
    except Exception as e:
        logger.exception("Unexpected error while retrieving conversations | user_uuid=%s", user_uuid)
        return {
            "success": False,
            "error": str(e)
        }

if __name__ == "__main__":
    import json
    logger.info("Running standalone conversation retrieval test")
    response = get_all_chats(
        user_uuid="842445ef-0b38-4300-b224-1f9f686dfa2f"
    )
    print(json.dumps(response, indent=4))
