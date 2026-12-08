import os
from groq import Groq
from dotenv import load_dotenv
from datetime import datetime, timezone
from groq import APIConnectionError, APIStatusError, AuthenticationError, RateLimitError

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

        client = Groq(api_key=api_key)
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
                continue

            filtered_models.append({
                "id": model.id,
                "owned_by": model.owned_by,
                "created": format_created_date(model.created),
                "active": model.active,
                "context_window": model.context_window,
                "max_completion_tokens": model.max_completion_tokens,
            })

        return {
            "success": True,
            "total_models": len(filtered_models),
            "models": filtered_models
        }

    except ValueError as e:
        return {
            "success": False,
            "error": str(e)
        }

    except AuthenticationError:
        return {
            "success": False,
            "error": "Invalid Groq API key."
        }

    except RateLimitError:
        return {
            "success": False,
            "error": "Groq API rate limit exceeded."
        }

    except APIConnectionError:
        return {
            "success": False,
            "error": "Unable to connect to Groq API."
        }

    except APIStatusError as e:
        return {
            "success": False,
            "error": f"Groq API error: {e.status_code}"
        }

    except Exception:
        return {
            "success": False,
            "error": "An unexpected error occurred while fetching models."
        }
