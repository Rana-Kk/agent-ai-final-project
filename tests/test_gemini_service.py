
import httpx
import pytest
from google.genai import errors

import services.gemini_service as gemini
from app_errors import UserFacingError
from config.settings import (
    GEMINI_MAX_RETRIES,
    GEMINI_RETRY_BASE_SECONDS
)


def api_error(code, message="problem"):
    return errors.APIError(
        code,
        {"error": {"message": message, "status": "ERROR"}}
    )


@pytest.fixture
def fake_gemini(monkeypatch):
    """Replaces the real Gemini call. Each queued item is either a
    text to return or an exception to raise."""

    monkeypatch.setenv("GEMINI_API_KEY", "test-key")

    state = {"queue": [], "configs": [], "sleeps": []}

    def fake_generate(api_key, prompt, config):
        state["configs"].append(config)

        outcome = state["queue"].pop(0)

        if isinstance(outcome, Exception):
            raise outcome

        return outcome

    monkeypatch.setattr(gemini, "_generate", fake_generate)
    monkeypatch.setattr(gemini, "_sleep", state["sleeps"].append)

    return state


def test_temperature_is_zero_and_json_mode_is_set(fake_gemini):
    fake_gemini["queue"] = ['{"a": 1}']

    gemini.generate_response("prompt", json_mode=True)

    config = fake_gemini["configs"][0]

    assert config.temperature == 0.0
    assert config.response_mime_type == "application/json"


def test_temporary_errors_are_retried_with_backoff(fake_gemini):
    fake_gemini["queue"] = [api_error(503), api_error(429), "ok"]

    assert gemini.generate_response("prompt") == "ok"
    assert fake_gemini["sleeps"] == [
        GEMINI_RETRY_BASE_SECONDS,
        GEMINI_RETRY_BASE_SECONDS * 2
    ]


def test_gives_up_after_max_retries_with_a_readable_message(fake_gemini):
    fake_gemini["queue"] = [api_error(429)] * (GEMINI_MAX_RETRIES + 1)

    with pytest.raises(gemini.GeminiServiceError) as error:
        gemini.generate_response("prompt")

    assert "quota" in str(error.value)
    assert len(fake_gemini["configs"]) == GEMINI_MAX_RETRIES + 1
    assert len(fake_gemini["sleeps"]) == GEMINI_MAX_RETRIES


def test_rejected_key_is_not_retried(fake_gemini):
    fake_gemini["queue"] = [api_error(403)]

    with pytest.raises(gemini.GeminiServiceError) as error:
        gemini.generate_response("prompt")

    assert "GEMINI_API_KEY" in str(error.value)
    assert fake_gemini["sleeps"] == []


def test_unknown_model_message_names_the_setting(fake_gemini):
    fake_gemini["queue"] = [api_error(404)]

    with pytest.raises(gemini.GeminiServiceError) as error:
        gemini.generate_response("prompt")

    assert "GEMINI_MODEL" in str(error.value)
    assert gemini.MODEL_NAME in str(error.value)


def test_rejected_schema_falls_back_to_no_schema(fake_gemini):
    fake_gemini["queue"] = [api_error(400, "bad schema"), '{"a": 1}']

    result = gemini.generate_response(
        "prompt", json_mode=True, response_schema=dict
    )

    assert result == '{"a": 1}'
    assert fake_gemini["configs"][0].response_schema is not None
    assert fake_gemini["configs"][1].response_schema is None


def test_bad_request_without_schema_is_reported_not_looped(fake_gemini):
    fake_gemini["queue"] = [api_error(400, "bad request")]

    with pytest.raises(gemini.GeminiServiceError):
        gemini.generate_response("prompt", json_mode=True)

    assert len(fake_gemini["configs"]) == 1


def test_network_failure_is_retried_then_reported(fake_gemini):
    fake_gemini["queue"] = [
        httpx.ConnectError("down")
    ] * (GEMINI_MAX_RETRIES + 1)

    with pytest.raises(gemini.GeminiServiceError) as error:
        gemini.generate_response("prompt")

    assert "internet connection" in str(error.value)


def test_missing_api_key_is_a_user_facing_error(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)

    with pytest.raises(UserFacingError) as error:
        gemini.ensure_gemini_configured()

    assert "GEMINI_API_KEY" in str(error.value)


def test_empty_response_is_reported(fake_gemini):
    fake_gemini["queue"] = [None]

    with pytest.raises(gemini.GeminiResponseError):
        gemini.generate_response("prompt")


# ---- generate_json ------------------------------------------------------

def test_json_is_parsed(fake_gemini):
    fake_gemini["queue"] = ['{"a": 1}']

    assert gemini.generate_json("prompt") == {"a": 1}


def test_markdown_fence_is_removed(fake_gemini):
    fake_gemini["queue"] = ['```json\n{"a": 1}\n```']

    assert gemini.generate_json("prompt") == {"a": 1}


def test_unreadable_json_is_requested_again_once(fake_gemini):
    fake_gemini["queue"] = ["not json", '{"a": 2}']

    assert gemini.generate_json("prompt") == {"a": 2}
    assert len(fake_gemini["configs"]) == 2


def test_unreadable_json_twice_is_reported(fake_gemini):
    fake_gemini["queue"] = ["not json", "still not json"]

    with pytest.raises(gemini.GeminiResponseError):
        gemini.generate_json("prompt")


def test_empty_answer_is_requested_again(fake_gemini):
    fake_gemini["queue"] = [None, '{"a": 3}']

    assert gemini.generate_json("prompt") == {"a": 3}
