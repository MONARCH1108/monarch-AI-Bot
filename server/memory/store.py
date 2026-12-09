from uuid import UUID
from mempalace.convo_miner import file_conversation_exchange
from memory.collection import get_memory_collection
from utils.logger import get_logger

logger = get_logger(__name__)

def store_chat_exchange(
    *,
    user_uuid: str,
    chat_id: str,
    user_message: str,
    assistant_response: str,
) -> str | None:
    """
    Store one completed chat exchange in MemPalace.

    Each user's memories are stored in a separate wing.
    """
    logger.info("Memory storage started | user_uuid=%s | chat_id=%s", user_uuid, chat_id)

    try:
        # Normalize and validate the identifiers.
        normalized_user_uuid = str(UUID(str(user_uuid)))
        normalized_chat_id = str(UUID(str(chat_id)))
        logger.debug("User and chat identifiers validated successfully")

        # Prepare the conversation text.
        user_text = (user_message or "").strip()
        assistant_text = (assistant_response or "").strip()

        if not user_text and not assistant_text:
            logger.warning("Memory storage skipped: empty conversation exchange")
            return None
        conversation_text = (
            f"User: {user_text}\n"
            f"Assistant: {assistant_text}"
        )

        # Assign a separate memory wing to each user.
        user_wing = f"user_{normalized_user_uuid}"

        # Get the shared MemPalace collection.
        logger.debug("Initializing MemPalace collection")
        collection = get_memory_collection()

        # Store the conversation exchange.
        drawer_id = file_conversation_exchange(
            collection,
            wing=user_wing,
            room="conversations",
            text=conversation_text,
            source_file=f"chat_{normalized_chat_id}",
            agent="monarch-ai-bot",
            extra_metadata={
                "user_uuid": normalized_user_uuid,
                "chat_id": normalized_chat_id,
            },
        )
        logger.info(
            "Memory stored successfully | user_uuid=%s | chat_id=%s | drawer_id=%s",
            normalized_user_uuid,
            normalized_chat_id,
            drawer_id,
        )
        return drawer_id
    except Exception:
        logger.exception(
            "Memory storage failed | user_uuid=%s | chat_id=%s",
            user_uuid,
            chat_id,
        )
        raise
