
import json
import os
import time

import httpx
from dotenv import load_dotenv
from google import genai
from google.genai import errors, types

from app_errors import UserFacingError
from config.settings import (
    GEMINI_JSON_RETRIES,
    GEMINI_MAX_RETRIES,
    GEMINI_MODEL,
    GEMINI_RETRY_BASE_SECONDS,
    GEMINI_TEMPERATURE
)

load_dotenv()

MODEL_NAME = GEMINI_MODEL

RETRYABLE_STATUS_CODES = (429, 500, 502, 503, 504)

_sleep = time.sleep


class GeminiConfigError(UserFacingError, ValueError):
    """The API key is missing."""


class GeminiServiceError(UserFacingError):
    """The AI service could not be used."""


class GeminiResponseError(UserFacingError, ValueError):
    """The AI answered, but not with something usable."""


def _get_api_key() -> str:
    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        raise GeminiConfigError(
            "GEMINI_API_KEY was not found. Add it to the .env file "
            "and restart the app."
        )

    return api_key


def ensure_gemini_configured():
    """Fail early, before any GitHub request is made."""

    _get_api_key()


def _translate_api_error(error: errors.APIError) -> GeminiServiceError:
    """Turns an API error into a message the instructor can act on."""

    code = error.code

    if code == 429:
        return GeminiServiceError(
            "The AI service's rate limit or quota was reached. Wait a "
            "minute and try again, or check the quota of your "
            "Gemini API key."
        )

    if code in (401, 403):
        return GeminiServiceError(
            "The AI service rejected the API key. Check "
            "GEMINI_API_KEY in the .env file."
        )

    if code == 404:
        return GeminiServiceError(
            f"The AI model '{MODEL_NAME}' was not found. Set "
            "GEMINI_MODEL in the .env file to a model your key can use."
        )

    if code and code >= 500:
        return GeminiServiceError(
            "The AI service is temporarily unavailable. Please try "
            "again in a few minutes."
        )

    return GeminiServiceError(
        f"The AI service rejected the request ({code}): {error.message}"
    )


def _build_config(json_mode: bool, response_schema) -> types.GenerateContentConfig:
    settings = {"temperature": GEMINI_TEMPERATURE}

    if json_mode:
        settings["response_mime_type"] = "application/json"

        if response_schema is not None:
            settings["response_schema"] = response_schema

    return types.GenerateContentConfig(**settings)


def _generate(api_key: str, prompt: str, config) -> str:
    """One call to Gemini. Separate function so tests can replace it."""

    with genai.Client(api_key=api_key) as client:
        response = client.models.generate_content(
            model=MODEL_NAME,
            contents=prompt,
            config=config
        )

    return response.text


def generate_response(
    prompt: str,
    json_mode: bool = False,
    response_schema=None
) -> str:
    """
    Sends a prompt to Gemini and returns its text response.

    - Temperature is fixed (0) so repeated runs stay similar.
    - Temporary errors (429, 5xx, network) are retried with backoff.
    - If the API rejects the response schema (400), the call is
      repeated once without it, so a schema problem never blocks
      the analysis.
    """

    api_key = _get_api_key()

    if not prompt or not prompt.strip():
        raise ValueError("Prompt cannot be empty.")

    retries_used = 0
    schema_enabled = response_schema is not None

    while True:

        config = _build_config(
            json_mode,
            response_schema if schema_enabled else None
        )

        try:
            text = _generate(api_key, prompt, config)
            break

        except errors.APIError as error:

            if error.code == 400 and schema_enabled:
                schema_enabled = False
                continue

            if (
                error.code in RETRYABLE_STATUS_CODES
                and retries_used < GEMINI_MAX_RETRIES
            ):
                _sleep(GEMINI_RETRY_BASE_SECONDS * 2 ** retries_used)
                retries_used += 1
                continue

            raise _translate_api_error(error) from error

        except httpx.TransportError as error:

            if retries_used < GEMINI_MAX_RETRIES:
                _sleep(GEMINI_RETRY_BASE_SECONDS * 2 ** retries_used)
                retries_used += 1
                continue

            raise GeminiServiceError(
                "Could not reach the AI service. Please check the "
                "internet connection and try again."
            ) from error

    if not text:
        raise GeminiResponseError(
            "The AI returned an empty response. It may have been "
            "blocked. Please try again."
        )

    return text


def _strip_code_fences(text: str) -> str:
    """Models sometimes wrap JSON in a Markdown fence."""

    stripped = text.strip()

    if stripped.startswith("```"):
        stripped = stripped.split("\n", 1)[-1]
        stripped = stripped.rsplit("```", 1)[0]

    return stripped.strip()


def generate_json(prompt: str, response_schema=None):
    """
    Asks Gemini for JSON and returns it parsed.

    An unreadable or empty answer is requested again
    GEMINI_JSON_RETRIES times before giving up.
    """

    last_error = None

    for _ in range(1 + GEMINI_JSON_RETRIES):

        try:
            text = generate_response(
                prompt,
                json_mode=True,
                response_schema=response_schema
            )

            return json.loads(_strip_code_fences(text))

        except json.JSONDecodeError as error:
            last_error = error

        except GeminiResponseError as error:
            last_error = error

    raise GeminiResponseError(
        "The AI returned an unreadable answer more than once. "
        "Please try again."
    ) from last_error
