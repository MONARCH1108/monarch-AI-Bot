from uuid import UUID
from mempalace.convo_miner import file_conversation_exchange
from memory.collection import get_memory_collection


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

    # Normalize and validate the identifiers.
    normalized_user_uuid = str(UUID(str(user_uuid)))
    normalized_chat_id = str(UUID(str(chat_id)))

    # Prepare the conversation text.
    user_text = (user_message or "").strip()
    assistant_text = (assistant_response or "").strip()

    if not user_text and not assistant_text:
        return None

    conversation_text = (
        f"User: {user_text}\n"
        f"Assistant: {assistant_text}"
    )

    # Assign a separate memory wing to each user.
    user_wing = f"user_{normalized_user_uuid}"

    # Get the shared MemPalace collection.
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

    return drawer_id
