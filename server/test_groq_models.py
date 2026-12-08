
import os
import json

from datetime import datetime, timezone
from dotenv import load_dotenv
from groq import (
    Groq,
    APIConnectionError,
    APIStatusError,
    AuthenticationError,
    RateLimitError,
)

load_dotenv()


def format_created_date(timestamp):
    """Convert Unix timestamp into a readable UTC date."""
    return datetime.fromtimestamp(
        timestamp,
        tz=timezone.utc
    ).strftime("%d %B %Y")


def test_groq_models():
    """
    Test active Groq models using a minimal chat completion.

    Only models that successfully return a completion
    are included in the available models list.
    """

    api_key = os.getenv("GROQ_API_KEY")

    if not api_key:
        print("ERROR: GROQ_API_KEY is not configured.")
        return

    client = Groq(api_key=api_key)

    print("\nFetching Groq models...\n")

    try:
        response = client.models.list()
        all_models = [
            model for model in response.data
            if getattr(model, "active", True)
        ]

    except AuthenticationError:
        print("ERROR: Invalid Groq API key.")
        return

    except Exception as e:
        print(f"ERROR: Unable to fetch models: {e}")
        return

    available_models = []
    failed_models = []
    untested_models = []

    print(f"Found {len(all_models)} active models.\n")

    for index, model in enumerate(all_models, start=1):

        model_id = model.id

        print(
            f"[{index}/{len(all_models)}] Testing: {model_id}",
            end=" ... ",
            flush=True
        )

        try:
            result = client.chat.completions.create(
                model=model_id,
                messages=[
                    {
                        "role": "user",
                        "content": "Hi"
                    }
                ],
                max_tokens=8
            )

            if not result.choices:
                raise ValueError("No completion choices returned.")

            available_models.append({
                "id": model.id,
                "owned_by": model.owned_by,
                "created": format_created_date(model.created),
                "active": model.active,
                "context_window": model.context_window,
                "max_completion_tokens": model.max_completion_tokens,
            })

            print("AVAILABLE")

        except AuthenticationError as e:
            print("AUTHENTICATION ERROR")

            failed_models.append({
                "id": model_id,
                "error": str(e)
            })

            print("\nStopping: Groq API authentication failed.")
            untested_models = [
                m.id for m in all_models[index:]
            ]
            break

        except RateLimitError as e:
            print("RATE LIMITED")

            failed_models.append({
                "id": model_id,
                "error": str(e)
            })

            print("\nStopping: Groq rate limit reached.")
            untested_models = [
                m.id for m in all_models[index:]
            ]
            break

        except APIConnectionError as e:
            print("CONNECTION ERROR")

            failed_models.append({
                "id": model_id,
                "error": str(e)
            })

            print("\nStopping: Unable to connect to Groq.")
            untested_models = [
                m.id for m in all_models[index:]
            ]
            break

        except APIStatusError as e:
            print(f"FAILED ({e.status_code})")

            failed_models.append({
                "id": model_id,
                "status_code": e.status_code,
                "error": str(e)
            })

        except Exception as e:
            print("FAILED")

            failed_models.append({
                "id": model_id,
                "error": str(e)
            })

    output = {
        "success": True,
        "total_models": len(available_models),
        "models": available_models,
        "failed_models": failed_models,
        "untested_models": untested_models
    }

    print("\n\n========== TEST SUMMARY ==========\n")

    print(json.dumps(output, indent=4))

    print("\n========== AVAILABLE MODEL IDS ==========\n")

    for model in available_models:
        print(f'"{model["id"]}",')

    print("\n=========================================")


if __name__ == "__main__":
    test_groq_models()
