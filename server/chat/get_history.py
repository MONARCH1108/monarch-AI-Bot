import time
from auth.database import get_db_connection
import psycopg
from utils.logger import get_logger

logger = get_logger(__name__)

def get_chat_history(user_uuid: str, chat_id: str):
    start_time = time.perf_counter()
    logger.info("Fetching chat history | user_uuid=%s | chat_id=%s", user_uuid, chat_id)
    try:
        if not user_uuid:
            raise ValueError("User UUID is required")
        if not chat_id:
            raise ValueError("Chat ID is required")
        logger.debug("Establishing database connection for chat history retrieval")
        with get_db_connection() as connection:
            with connection.cursor() as cursor:
                logger.debug("Executing chat history query | user_uuid=%s | chat_id=%s", user_uuid, chat_id)
                cursor.execute(
                    """
                    SELECT question, answer, model, created_at
                    FROM messages
                    WHERE user_uuid = %s
                    AND chat_id = %s
                    ORDER BY created_at ASC
                    """,
                    (user_uuid, chat_id)
                )
                messages = cursor.fetchall()
                history = [
                    {
                        "question": row[0],
                        "answer": row[1],
                        "model": row[2],
                        "created_at": row[3].isoformat()
                    }
                    for row in messages
                ]
                elapsed_time = time.perf_counter() - start_time
                logger.info("Chat history retrieved successfully | user_uuid=%s | chat_id=%s | total_messages=%s | duration=%.3fs", user_uuid, chat_id, len(history), elapsed_time)
                return {
                    "success": True,
                    "chat_id": chat_id,
                    "user_uuid": user_uuid,
                    "total_messages": len(history),
                    "history": history
                }
    except ValueError as e:
        logger.warning("Chat history validation failed | user_uuid=%s | chat_id=%s | error=%s", user_uuid, chat_id, e)
        return {"success": False, "error": str(e)}
    except psycopg.Error as e:
        logger.exception("Database error while retrieving chat history | user_uuid=%s | chat_id=%s", user_uuid, chat_id)
        return {"success": False, "error": f"Database error: {e}"}
    except Exception as e:
        logger.exception("Unexpected error while retrieving chat history | user_uuid=%s | chat_id=%s", user_uuid, chat_id)
        return {"success": False, "error": str(e)}

if __name__ == "__main__":
    import json
    test_cases = [
        {
            "test": "Existing conversation",
            "user_uuid": "13a6aaf9-a69a-4b4c-915b-cd80093552dd",
            "chat_id": "REPLACE_WITH_EXISTING_CHAT_UUID"
        },
        {
            "test": "Empty user UUID",
            "user_uuid": "",
            "chat_id": "REPLACE_WITH_EXISTING_CHAT_UUID"
        },
        {
            "test": "Empty chat ID",
            "user_uuid": "13a6aaf9-a69a-4b4c-915b-cd80093552dd",
            "chat_id": ""
        }
    ]
    logger.info("Running standalone chat history tests | test_count=%s", len(test_cases))
    for test in test_cases:
        print(f"\n--- {test['test']} ---")
        response = get_chat_history(
            user_uuid=test["user_uuid"],
            chat_id=test["chat_id"]
        )
        print(json.dumps(response, indent=4))
