import time
from uuid import UUID
from chat.get_history import get_chat_history
from utils.logger import get_logger

logger = get_logger(__name__)

def chat_history(user_uuid: str, chat_id: str):
    start_time = time.perf_counter()
    logger.info("Chat history retrieval started | user_uuid=%s | chat_id=%s", user_uuid, chat_id)
    try:
        if not user_uuid:
            raise ValueError("User UUID is required.")
        if not chat_id:
            raise ValueError("Chat ID is required.")
        try:
            user_uuid = str(UUID(user_uuid))
        except ValueError:
            raise ValueError("Invalid user UUID format.")
        try:
            chat_id = str(UUID(chat_id))
        except ValueError:
            raise ValueError("Invalid chat ID format.")
        logger.debug("User and chat identifiers validated successfully")
        logger.debug("Calling chat history retrieval service")
        response = get_chat_history(
            user_uuid=user_uuid,
            chat_id=chat_id
        )
        elapsed_time = time.perf_counter() - start_time
        if response.get("success"):
            logger.info("Chat history retrieved successfully | user_uuid=%s | chat_id=%s | duration=%.3fs", user_uuid, chat_id, elapsed_time)
        else:
            logger.warning("Chat history retrieval returned failure | user_uuid=%s | chat_id=%s | duration=%.3fs", user_uuid, chat_id, elapsed_time)
        return response
    except ValueError as e:
        logger.warning("Chat history validation failed | user_uuid=%s | chat_id=%s | error=%s", user_uuid, chat_id, e)
        return {
            "success": False,
            "error": str(e)
        }
    except Exception:
        logger.exception("Unexpected error while retrieving chat history | user_uuid=%s | chat_id=%s", user_uuid, chat_id)
        return {
            "success": False,
            "error": "An unexpected error occurred while retrieving chat history."
        }

if __name__ == "__main__":
    import json
    logger.info("Running standalone chat history test")
    result = chat_history(
        user_uuid="13a6aaf9-a69a-4b4c-915b-cd80093552dd",
        chat_id="f2157002-8565-4a9d-8528-016e785ad36f"
    )
    print(json.dumps(result, indent=4))
