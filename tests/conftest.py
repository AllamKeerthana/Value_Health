import pytest


@pytest.fixture(autouse=True)
def no_live_llm(monkeypatch):
    """Tests never call a real model, whatever is in the environment."""
    monkeypatch.delenv("LLM_API_KEY", raising=False)
