"""Minimal Gemini REST client: one POST, no SDK."""

import time

import requests

API_BASE = "https://generativelanguage.googleapis.com/v1beta/models"
# -latest alias tracks the current Flash model, so this doesn't break
# every time Google renames its models
DEFAULT_MODEL = "gemini-flash-latest"


class GeminiError(Exception):
    """Gemini call failed or returned something unusable."""


def generate_plan(prompt, api_key, model=DEFAULT_MODEL, retries=3):
    if not api_key:
        raise GeminiError("No Gemini API key provided.")
    url = f"{API_BASE}/{model}:generateContent"
    # Current Flash models think before answering by default, which adds
    # tens of seconds. Coaching notes narrate a fixed sheet and never need
    # reasoning, so the request turns thinking off (works on both the 2.5
    # and 3 generations).
    body = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"thinkingConfig": {"thinkingBudget": 0}},
    }
    last_error = None
    for attempt in range(retries):
        try:
            response = requests.post(
                url, json=body, params={"key": api_key}, timeout=60
            )
        except requests.RequestException:
            last_error = GeminiError(
                "Could not reach the Gemini API. Check your connection."
            )
            time.sleep(1.5**attempt)
            continue
        # 400 is usually a bad key, no point retrying that
        if response.status_code == 400:
            raise GeminiError(
                "The Gemini API rejected the request. Check that the API "
                "key is valid."
            )
        # 429 is our rate limit, 5xx is Google being busy or hiccuping;
        # both are transient, so retry with backoff
        if response.status_code == 429 or response.status_code >= 500:
            last_error = GeminiError(
                "Gemini is busy or rate limited. Try again in a minute."
            )
            time.sleep(2**attempt)
            continue
        # 404 means the model name doesn't exist for this key
        if response.status_code == 404:
            raise GeminiError(
                f"Model {model} is not available for this API key. List the "
                "valid names at https://generativelanguage.googleapis.com/"
                "v1beta/models?key=YOUR_KEY and set DEFAULT_MODEL in "
                "gemini.py to a current one."
            )
        if response.status_code != 200:
            raise GeminiError(f"Gemini API error (HTTP {response.status_code}).")
        payload = response.json()
        try:
            return payload["candidates"][0]["content"]["parts"][0]["text"]
        except (KeyError, IndexError):
            raise GeminiError("Gemini returned an unexpected response.")
    raise last_error or GeminiError("Gemini API failed.")
