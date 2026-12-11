
import os
import time

from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()


def generate_response(prompt: str) -> str:
    api_key = os.getenv("GEMINI_API_KEY")
    model = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")

    if not api_key:
        raise ValueError("GEMINI_API_KEY is missing")

    print(f"[DevPilot] Using model: {model}", flush=True)

    client = genai.Client(
        api_key=api_key,
        http_options=types.HttpOptions(
            timeout=120000,
            retry_options=types.HttpRetryOptions(
                attempts=1
            )
        )
    )

    print("[DevPilot] Sending request to Gemini...", flush=True)

    start = time.perf_counter()

    try:
        response = client.models.generate_content(
            model=model,
            contents=prompt
        )

        elapsed = time.perf_counter() - start

        print(f"[DevPilot] Response received in {elapsed:.2f}s")

        if not response.text:
            raise RuntimeError("Gemini returned an empty response")

        return response.text

    except Exception as e:
        print(f"[DevPilot] Error type: {type(e).__name__}")
        print(f"[DevPilot] Error: {e}")
        raise

    finally:
        client.close()


if __name__ == "__main__":
    print(generate_response("Reply with only the word SUCCESS."))
