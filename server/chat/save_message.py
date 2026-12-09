import time
from auth.database import get_db_connection
import psycopg
from utils.logger import get_logger

logger = get_logger(__name__)

def save_message(
    user_uuid: str,
    chat_id: str,
    question: str,
    answer: str,
    model: str
):
    start_time = time.perf_counter()
    logger.info("Saving chat message | user_uuid=%s | chat_id=%s | model=%s", user_uuid, chat_id, model)
    try:
        if not user_uuid:
            raise ValueError("User UUID is required")
        if not chat_id:
            raise ValueError("Chat ID is required")
        if not question:
            raise ValueError("Question is required")
        if not answer:
            raise ValueError("Answer is required")
        if not model:
            raise ValueError("Model is required")
        logger.debug("Chat message input validation completed successfully")
        logger.debug("Establishing database connection for message persistence")
        with get_db_connection() as connection:
            with connection.cursor() as cursor:
                logger.debug("Executing chat message insertion | user_uuid=%s | chat_id=%s", user_uuid, chat_id)
                cursor.execute(
                    """
                    INSERT INTO messages (
                        user_uuid,
                        chat_id,
                        question,
                        answer,
                        model
                    )
                    VALUES (%s, %s, %s, %s, %s)
                    RETURNING message_id, user_uuid, chat_id,
                              question, answer, model, created_at
                    """,
                    (user_uuid, chat_id, question, answer, model)
                )
                message = cursor.fetchone()
                logger.debug("Chat message inserted successfully | user_uuid=%s | chat_id=%s", user_uuid, chat_id)
                logger.debug("Updating conversation timestamp | user_uuid=%s | chat_id=%s", user_uuid, chat_id)
                cursor.execute(
                    """
                    UPDATE conversations
                    SET updated_at = NOW()
                    WHERE chat_id = %s
                    AND user_uuid = %s
                    """,
                    (chat_id, user_uuid)
                )
                elapsed_time = time.perf_counter() - start_time
                logger.info("Chat message saved successfully | user_uuid=%s | chat_id=%s | message_id=%s | duration=%.3fs", user_uuid, chat_id, message[0], elapsed_time)
                return {
                    "success": True,
                    "message": {
                        "message_id": str(message[0]),
                        "user_uuid": str(message[1]),
                        "chat_id": str(message[2]),
                        "question": message[3],
                        "answer": message[4],
                        "model": message[5],
                        "created_at": message[6].isoformat()
                    }
                }
    except ValueError as e:
        logger.warning("Chat message validation failed | user_uuid=%s | chat_id=%s | error=%s", user_uuid, chat_id, e)
        return {"success": False, "error": str(e)}
    except psycopg.Error as e:
        logger.exception("Database error while saving chat message | user_uuid=%s | chat_id=%s", user_uuid, chat_id)
        return {"success": False, "error": f"Database error: {e}"}
    except Exception as e:
        logger.exception("Unexpected error while saving chat message | user_uuid=%s | chat_id=%s", user_uuid, chat_id)
        return {"success": False, "error": str(e)}

if __name__ == "__main__":
    import json
    logger.info("Running standalone chat message persistence test")
    response = save_message(
        user_uuid="13a6aaf9-a69a-4b4c-915b-cd80093552dd",
        chat_id="68eb0baf-d8ce-4ee5-8df4-d078b1a831bd",
        question="What is artificial intelligence?",
        answer="Artificial intelligence is the simulation of human intelligence by machines.",
        model="openai/gpt-oss-20b"
    )
    print(json.dumps(response, indent=4))
