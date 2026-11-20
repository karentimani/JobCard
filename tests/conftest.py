"""Shared setup for every test.

pytest loads this file first. It does three things:
  1. puts the project folder on the import path, so `import models` works;
  2. redirects obslog's log file to a temporary folder, so tests never write
     to your real logs/runs.jsonl (an autouse fixture runs for every test);
  3. gives the tests a valid card to start from (make_card).
"""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import obslog  # noqa: E402  (must come after the path line above)


@pytest.fixture(autouse=True)
def log_path(tmp_path, monkeypatch):
    """Every test logs into its own temp file."""
    path = tmp_path / "runs.jsonl"
    monkeypatch.setattr(obslog, "LOG_PATH", path)
    return path


@pytest.fixture
def read_log(log_path):
    """Returns a function that reads the log back as a list of dicts."""

    def _read():
        if not log_path.exists():
            return []
        lines = log_path.read_text(encoding="utf-8").splitlines()
        return [json.loads(line) for line in lines]

    return _read


@pytest.fixture
def make_card():
    """Returns a function that builds a valid card as a dict.

    Tests change only the field they care about: make_card(confidence=1.7)."""

    def _make(**overrides):
        card = {
            "is_job_ad": True,
            "title": "Backend Engineer (Python)",
            "seniority": "mid",
            "work_mode": "hybrid",
            "salary_min": 1800,
            "salary_max": 2400,
            "currency": "USD",
            "years_experience": 3,
            "must_have_skills": ["Python", "FastAPI"],
            "confidence": 0.9,
        }
        card.update(overrides)
        return card

    return _make
