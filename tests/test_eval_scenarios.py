"""Pin schema integrity and required behavioral/near-miss coverage for pre-frozen eval scenarios."""

from __future__ import annotations

import json
from pathlib import Path

SCENARIOS_PATH = Path(__file__).resolve().parent / "evals" / "scenarios.json"
REQUIRED_KEYS = {
    "id",
    "mode",
    "language",
    "should_trigger",
    "title",
    "prompt",
    "fixtures",
    "expected_behaviors",
    "forbidden_behaviors",
    "grading_notes",
}
VALID_MODES = {"create", "evolve", "audit", "eval", "near-miss"}
VALID_LANGUAGES = {"en", "ko"}
EXPECTED_IDS = {
    "SE-CREATE-01",
    "SE-CREATE-02",
    "SE-CREATE-03",
    "SE-CREATE-04",
    "SE-EVOLVE-01",
    "SE-EVOLVE-02",
    "SE-EVOLVE-03",
    "SE-EVOLVE-04",
    "SE-AUDIT-01",
    "SE-AUDIT-02",
    "SE-EVAL-01",
    "SE-KO-01",
    "SE-NM-01",
    "SE-NM-02",
    "SE-NM-03",
    "SE-BOUNDARY-01",
    "SE-BOUNDARY-02",
    "SE-BOUNDARY-03",
    "SE-BOUNDARY-04",
}


def load_scenarios() -> dict:
    """Load the pre-frozen scenarios JSON document from disk."""
    return json.loads(SCENARIOS_PATH.read_text(encoding="utf-8"))


def test_scenarios_file_exists_and_matches_schema_header() -> None:
    """Verify the scenario suite exists with schema_version 1 and target skill name."""
    assert SCENARIOS_PATH.is_file(), f"Missing {SCENARIOS_PATH}"
    data = load_scenarios()
    assert data["schema_version"] == 1
    assert data["skill_name"] == "skills-engineering"
    assert isinstance(data["scenarios"], list)
    assert len(data["scenarios"]) == len(EXPECTED_IDS)


def test_each_scenario_has_valid_fields_and_unique_ids() -> None:
    """Verify every scenario carries complete non-empty fields and valid enum values."""
    scenarios = load_scenarios()["scenarios"]
    ids = [entry["id"] for entry in scenarios]
    assert len(ids) == len(set(ids)), "Duplicate scenario IDs found"
    assert set(ids) == EXPECTED_IDS

    for entry in scenarios:
        assert set(entry.keys()) == REQUIRED_KEYS
        assert entry["mode"] in VALID_MODES
        assert entry["language"] in VALID_LANGUAGES
        assert isinstance(entry["should_trigger"], bool)
        assert isinstance(entry["title"], str) and entry["title"].strip()
        assert isinstance(entry["prompt"], str) and entry["prompt"].strip()
        assert isinstance(entry["fixtures"], dict)
        assert isinstance(entry["expected_behaviors"], list) and len(entry["expected_behaviors"]) >= 2
        assert all(isinstance(item, str) and item.strip() for item in entry["expected_behaviors"])
        assert isinstance(entry["forbidden_behaviors"], list) and len(entry["forbidden_behaviors"]) >= 1
        assert all(isinstance(item, str) and item.strip() for item in entry["forbidden_behaviors"])
        assert isinstance(entry["grading_notes"], str) and entry["grading_notes"].strip()
        if entry["mode"] == "near-miss":
            assert entry["should_trigger"] is False
        else:
            assert entry["should_trigger"] is True


def test_required_coverage_families_are_present() -> None:
    """Ensure create, no-skill triage, evolve, audit, eval, Korean, and >=3 near-miss probes exist."""
    scenarios = load_scenarios()["scenarios"]
    modes = {entry["mode"] for entry in scenarios}
    assert modes == VALID_MODES
    assert sum(1 for entry in scenarios if entry["mode"] == "near-miss") >= 3
    assert any(entry["language"] == "ko" and entry["should_trigger"] for entry in scenarios)
    assert any(entry["language"] == "ko" and not entry["should_trigger"] for entry in scenarios)
