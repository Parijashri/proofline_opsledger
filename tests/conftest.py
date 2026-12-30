import pytest

from app.db import db, init, seed


@pytest.fixture(autouse=True)
def isolated(tmp_path, monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.delenv("VERCEL", raising=False)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    for name in (
        "GEMINI_MODEL",
        "LLM_API_KEY",
        "AI_GATEWAY_API_KEY",
        "RULES_ONLY",
        "COOKIE_SECURE",
        "EMBEDDED_PREVIEW",
    ):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("LEDGER_PATH", str(tmp_path / "test.sqlite"))
    init()
    with db(True) as c:
        seed(c, "test")
