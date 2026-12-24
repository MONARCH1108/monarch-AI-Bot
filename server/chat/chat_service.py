import logging
import time
from uuid import UUID
import psycopg
from auth.database import get_db_connection
from chat.create_chat import create_chat
from chat.get_history import get_chat_history
from chat.save_message import save_message
from LLM.groq_chat import groq_chat
from memory.retrieve import retrieve_memories
from memory.store import store_chat_exchange
from utils.logger import get_logger
logger = get_logger(__name__)
def chat_service(
    user_uuid: str,
    model: str,
    message: str,
    chat_id: str = None,
    integrations: list = None
):
    start_time = time.perf_counter()
    logger.info("Chat service started")
    try:
        # 1. Validate inputs
        logger.debug("Validating chat service inputs")
        if not user_uuid:
            raise ValueError("User UUID is required")
        if not model or not model.strip():
            raise ValueError("Model is required")
        if not message or not message.strip():
            raise ValueError("Message is required")
        if integrations is None:
            integrations = []
        if not isinstance(integrations, list) or not all(isinstance(item, str) for item in integrations):
            raise ValueError("Integrations must be a list of strings")
        try:
            user_uuid = str(UUID(user_uuid))
        except ValueError:
            raise ValueError("Invalid user UUID format.")
        logger.debug("Chat service inputs validated for user %s", user_uuid)
        # 2. Validate user and 24-hour eligibility
        logger.debug("Checking user account eligibility for %s", user_uuid)
        with get_db_connection() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT
                        (created_at > NOW() - INTERVAL '24 hours')
                    FROM users
                    WHERE user_uuid = %s
                    """,
                    (user_uuid,)
                )
                user = cursor.fetchone()
                if not user:
                    logger.warning("Chat request rejected: user %s not found", user_uuid)
                    return {
                        "success": False,
                        "error": "User not found."
                    }
                if not user[0]:
                    logger.warning("Chat request rejected: account expired for user %s", user_uuid)
                    return {
                        "success": False,
                        "error": "Account expired. The 24-hour signup period has ended."
                    }
                logger.debug("User account eligibility verified for %s", user_uuid)
                # 3. Verify existing conversation ownership
                if chat_id is not None:
                    try:
                        chat_id = str(UUID(chat_id))
                    except ValueError:
                        raise ValueError("Invalid chat ID format.")
                    logger.debug("Verifying conversation ownership for chat %s", chat_id)
                    cursor.execute(
                        """
                        SELECT chat_id
                        FROM conversations
                        WHERE chat_id = %s
                        AND user_uuid = %s
                        """,
                        (chat_id, user_uuid)
                    )
                    conversation = cursor.fetchone()
                    if not conversation:
                        logger.warning(
                            "Chat request rejected: conversation %s not found or not owned by user %s",
                            chat_id,
                            user_uuid
                        )
                        return {
                            "success": False,
                            "error": "Conversation not found or does not belong to this user."
                        }
                    logger.debug("Conversation ownership verified for chat %s", chat_id)
        # 4. Create a new conversation if chat_id is not provided
        if chat_id is None:
            logger.info("Creating new conversation for user %s", user_uuid)
            chat_response = create_chat(user_uuid)
            if not chat_response["success"]:
                logger.warning("Conversation creation failed for user %s", user_uuid)
                return chat_response
            chat_id = chat_response["chat"]["chat_id"]
            logger.info("New conversation created: %s", chat_id)
        # 5. Retrieve conversation history
        logger.debug("Retrieving conversation history for chat %s", chat_id)
        history_response = get_chat_history(
            user_uuid=user_uuid,
            chat_id=chat_id
        )
        if not history_response["success"]:
            logger.warning("Conversation history retrieval failed for chat %s", chat_id)
            return history_response
        history = history_response["history"]
        logger.info("Retrieved %d history messages for chat %s", len(history), chat_id)
        # 6. Retrieve relevant long-term memories
        memory_context = []
        try:
            logger.info("Starting long-term memory retrieval for user %s", user_uuid)
            memory_response = retrieve_memories(
                user_uuid=user_uuid,
                query=message,
                n_results=5,
                min_similarity=0.50
            )
            memory_context = memory_response["results"]
            logger.info(
                "Retrieved %d relevant memories for user %s",
                len(memory_context),
                user_uuid
            )
        except Exception:
            logger.exception("Memory retrieval failed for user %s", user_uuid)
        # 7. Generate response using Groq
        logger.info("Generating LLM response using model %s", model)
        llm_response = groq_chat(
            model=model,
            message=message,
            history=history,
            memory_context=memory_context,
            integrations=integrations
        )
        if not llm_response["success"]:
            logger.warning("LLM response generation failed for chat %s", chat_id)
            return llm_response
        answer = llm_response["message"]
        actual_model = llm_response["model"]
        logger.info("LLM response generated successfully using model %s", actual_model)
        # 8. Save the new question-answer pair in Neon
        logger.info("Saving chat messages for chat %s", chat_id)
        save_response = save_message(
            user_uuid=user_uuid,
            chat_id=chat_id,
            question=message,
            answer=answer,
            model=actual_model
        )
        if not save_response["success"]:
            logger.error("Failed to save chat messages for chat %s", chat_id)
            return save_response
        logger.info("Chat messages saved successfully for chat %s", chat_id)
        # 9. Store the exchange in MemPalace
        try:
            logger.info("Storing conversation exchange in memory for chat %s", chat_id)
            drawer_id = store_chat_exchange(
                user_uuid=user_uuid,
                chat_id=chat_id,
                user_message=message,
                assistant_response=answer
            )
            logger.info(
                "Conversation memory stored successfully. Drawer ID: %s",
                drawer_id
            )
        except Exception:
            logger.exception(
                "Memory storage failed for user %s and chat %s",
                user_uuid,
                chat_id
            )
        # 10. Return the complete response
        duration = time.perf_counter() - start_time
        logger.info(
            "Chat service completed successfully for chat %s in %.3f seconds",
            chat_id,
            duration
        )
        return {
            "success": True,
            "user_uuid": user_uuid,
            "chat_id": chat_id,
            "question": message,
            "answer": answer,
            "model": actual_model,
            "usage": llm_response["usage"]
        }
    except ValueError as e:
        logger.warning("Chat service validation error: %s", e)
        return {
            "success": False,
            "error": str(e)
        }
    except psycopg.Error as e:
        logger.exception("Database error in chat service")
        return {
            "success": False,
            "error": f"Database error: {e}"
        }
    except Exception as e:
        logger.exception("Unexpected chat service error")
        return {
            "success": False,
            "error": f"Unexpected error: {e}"
        }
if __name__ == "__main__":
    import json
    response = chat_service(
        user_uuid="13a6aaf9-a69a-4b4c-915b-cd80093552dd",
        model="openai/gpt-oss-20b",
        message="can you give an example?",
        chat_id="f2157002-8565-4a9d-8528-016e785ad36f"
    )
    print(json.dumps(response, indent=4))
