import os
import time
import random

from dotenv import load_dotenv
from google import genai
from google.genai import types, errors

from app.services.rate_limiter import wait_for_permit

load_dotenv()

MAX_ATTEMPTS = 3
RETRYABLE_ERRORS = {429, 500, 502, 503, 504}


def generate_response(prompt: str) -> str:
    api_key = os.getenv("GEMINI_API_KEY")

    primary_model = os.getenv(
        "GEMINI_MODEL", "gemini-3.5-flash-lite"
    )

    fallback_model = os.getenv("GEMINI_FALLBACK_MODEL")

    if not api_key:
        raise ValueError("GEMINI_API_KEY is missing")

    models = [primary_model]

    if fallback_model and fallback_model != primary_model:
        models.append(fallback_model)

    client = genai.Client(
        api_key=api_key,
        http_options=types.HttpOptions(
            timeout=60000,
            retry_options=types.HttpRetryOptions(
                attempts=1
            )
        )
    )

    last_error = None

    try:
        for model in models:
            for attempt in range(1, MAX_ATTEMPTS + 1):

                print(
                    f"[DevPilot] Model: {model} | "
                    f"Attempt: {attempt}/{MAX_ATTEMPTS}",
                    flush=True
                )

                start = time.perf_counter()

                try:
                    wait_for_permit()

                    response = client.models.generate_content(
                        model=model,
                        contents=prompt
                    )

                    if not response.text:
                        raise RuntimeError("Empty model response")

                    elapsed = time.perf_counter() - start

                    print(
                        f"[DevPilot] Response received "
                        f"in {elapsed:.2f}s"
                    )

                    return response.text

                except errors.APIError as e:
                    last_error = e

                    if e.code not in RETRYABLE_ERRORS:
                        raise

                    print(
                        f"[DevPilot] Temporary API error: {e.code}"
                    )

                    if attempt < MAX_ATTEMPTS:
                        if e.code == 429:
                            delay = min(60, 15 * (2 ** (attempt - 1)))
                        else:
                            delay = 2 ** attempt

                        delay += random.uniform(0, 2)

                        print(
                            f"[DevPilot] Retrying in {delay:.2f}s",
                            flush=True
                        )

                        time.sleep(delay)

            print(
                f"[DevPilot] Exhausted attempts for {model}",
                flush=True
            )

        if last_error is not None:
            raise last_error

        raise RuntimeError(
            "All configured Gemini models failed."
        )

    finally:
        client.close()


if __name__ == "__main__":
    print(generate_response(
        "Reply with only the word SUCCESS."
    ))
