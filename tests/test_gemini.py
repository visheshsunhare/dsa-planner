"""The Gemini request must turn thinking off: it is pure latency here."""

import gemini


class FakeResponse:
    def __init__(self, status_code, payload):
        self.status_code = status_code
        self._payload = payload

    def json(self):
        return self._payload


def test_request_body_disables_thinking(monkeypatch):
    captured = {}

    def fake_post(url, json=None, params=None, timeout=None):
        captured["url"] = url
        captured["body"] = json
        captured["params"] = params
        return FakeResponse(
            200, {"candidates": [{"content": {"parts": [{"text": "notes"}]}}]}
        )

    monkeypatch.setattr(gemini.requests, "post", fake_post)
    text = gemini.generate_plan("write a plan", "key")
    assert text == "notes"
    assert captured["body"]["generationConfig"]["thinkingConfig"] == {
        "thinkingBudget": 0
    }
    assert captured["body"]["contents"][0]["parts"][0]["text"] == "write a plan"


def test_request_surfaces_error_text(monkeypatch):
    class Response:
        status_code = 400

    monkeypatch.setattr(gemini.requests, "post", lambda *args, **kwargs: Response())
    try:
        gemini.generate_plan("prompt", "key")
    except gemini.GeminiError as error:
        assert "API key" in str(error)
        return
    raise AssertionError("expected GeminiError for HTTP 400")
