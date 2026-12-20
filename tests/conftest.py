import pytest


@pytest.fixture(autouse=True)
def _ai_runs_in_tmp(monkeypatch, tmp_path):
    """Tests never write attempt logs or request files into the project."""
    monkeypatch.setenv("JOBBOT_AI_RUNS_ROOT", str(tmp_path / "ai_runs"))
