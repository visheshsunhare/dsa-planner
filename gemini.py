"""Minimal Gemini REST client: one POST, no SDK."""

import time

import requests

API_BASE = "https://generativelanguage.googleapis.com/v1beta/models"
DEFAULT_MODEL = "gemini-2.5-flash"


class GeminiError(Exception):
    """Gemini call failed or returned something unusable."""


def generate_plan(prompt, api_key, model=DEFAULT_MODEL, retries=2):
    if not api_key:
        raise GeminiError("No Gemini API key provided.")
    url = f"{API_BASE}/{model}:generateContent"
    body = {"contents": [{"parts": [{"text": prompt}]}]}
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
        if response.status_code == 429:
            last_error = GeminiError(
                "Gemini rate limit reached. Try again in a minute."
            )
            time.sleep(2**attempt)
            continue
        if response.status_code != 200:
            raise GeminiError(f"Gemini API error (HTTP {response.status_code}).")
        payload = response.json()
        try:
            return payload["candidates"][0]["content"]["parts"][0]["text"]
        except (KeyError, IndexError):
            raise GeminiError("Gemini returned an unexpected response.")
    raise last_error or GeminiError("Gemini API failed.")
