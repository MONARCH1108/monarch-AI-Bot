import os
import time
from groq import Groq
from dotenv import load_dotenv
from datetime import datetime, timezone
from groq import APIConnectionError, APIStatusError, AuthenticationError, RateLimitError
from utils.logger import get_logger

logger = get_logger(__name__)
load_dotenv()

def format_created_date(timestamp):
    """
    Convert Unix timestamp into a readable UTC date.
    """
    return datetime.fromtimestamp(
        timestamp, tz=timezone.utc
    ).strftime("%d %B %Y")

def get_available_models():
    """
    Fetch metadata for manually configured Groq chat models.
    Model IDs are maintained in the environment variables.
    All other metadata is fetched dynamically from Groq.
    """
    start_time = time.perf_counter()
    logger.info("Fetching available Groq models")
    try:
        api_key = os.getenv("GROQ_API_KEY")
        if not api_key:
            raise ValueError("GROQ_API_KEY is not configured")
        configured_models = os.getenv("GROQ_CHAT_MODELS")
        if not configured_models:
            raise ValueError("GROQ_CHAT_MODELS is not configured")
        model_ids = [
            model.strip()
            for model in configured_models.split(",")
            if model.strip()
        ]
        logger.debug("Configured Groq model count: %s", len(model_ids))
        client = Groq(api_key=api_key)
        logger.debug("Requesting model metadata from Groq")
        models = client.models.list()
        available_models = {
            model.id: model
            for model in models.data
            if getattr(model, "active", True)
        }
        filtered_models = []
        for model_id in model_ids:
            model = available_models.get(model_id)
            if not model:
                logger.warning("Configured Groq model is unavailable or inactive: %s", model_id)
                continue
            filtered_models.append({
                "id": model.id,
                "owned_by": model.owned_by,
                "created": format_created_date(model.created),
                "active": model.active,
                "context_window": model.context_window,
                "max_completion_tokens": model.max_completion_tokens,
            })
        elapsed_time = time.perf_counter() - start_time
        logger.info("Groq models retrieved successfully | available=%s | configured=%s | duration=%.3fs", len(filtered_models), len(model_ids), elapsed_time)
        return {
            "success": True,
            "total_models": len(filtered_models),
            "models": filtered_models
        }
    except ValueError as e:
        logger.error("Groq model configuration error: %s", e)
        return {
            "success": False,
            "error": str(e)
        }
    except AuthenticationError:
        logger.exception("Groq authentication failed")
        return {
            "success": False,
            "error": "Invalid Groq API key."
        }
    except RateLimitError:
        logger.exception("Groq API rate limit exceeded")
        return {
            "success": False,
            "error": "Groq API rate limit exceeded."
        }
    except APIConnectionError:
        logger.exception("Unable to connect to Groq API")
        return {
            "success": False,
            "error": "Unable to connect to Groq API."
        }
    except APIStatusError as e:
        logger.exception("Groq API returned an error | status_code=%s", e.status_code)
        return {
            "success": False,
            "error": f"Groq API error: {e.status_code}"
        }
    except Exception:
        logger.exception("Unexpected error while fetching Groq models")
        return {
            "success": False,
            "error": "An unexpected error occurred while fetching models."
        }
