import httpx
import pytest
from app import model


def test_google(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-only")
    monkeypatch.setenv("AI_GATEWAY_API_KEY", "other")
    monkeypatch.delenv("GEMINI_MODEL", raising=False)

    def send(url, headers, json, timeout):
        assert url == model.GOOGLE + "/gemini-3.1-flash-lite:generateContent"
        assert headers == {"x-goog-api-key": "test-only"}
        assert "responseJsonSchema" in json["generationConfig"]
        return httpx.Response(
            200,
            request=httpx.Request("POST", url),
            json={
                "candidates": [
                    {
                        "content": {
                            "parts": [
                                {
                                    "text": '{"call":"policy","evidence":"A1","mode":"request","reference":"current","sentence":"","search":"fee"}'
                                }
                            ]
                        }
                    }
                ]
            },
        )

    monkeypatch.setattr(httpx, "post", send)
    assert model.infer("fee", {}, ["A1"]).evidence == "A1"
    with pytest.raises(model.Unavailable):
        model.infer("fee", {}, ["R2"])


def test_quota(monkeypatch, caplog):
    monkeypatch.setenv("GEMINI_API_KEY", "secret-test")
    monkeypatch.setattr(
        httpx,
        "post",
        lambda url, **kw: httpx.Response(429, request=httpx.Request("POST", url)),
    )
    with pytest.raises(model.Unavailable):
        model.infer("fee", {}, [])
    assert "429" in caplog.text and "secret-test" not in caplog.text
