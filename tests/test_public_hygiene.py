"""Pin repository license parity, CODEOWNERS, CI workflow hygiene, and secret scanning."""

from __future__ import annotations

import importlib.util
from pathlib import Path
import re
import subprocess
import sys

import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT_PATH = (
    REPO_ROOT / "skills" / "skills-engineering" / "scripts" / "validate_skill.py"
)
EXACT_PIN_RE = re.compile(r"@(?:[0-9a-f]{40}|v\d+\.\d+\.\d+)$")


def _load_validator():
    """Import validate_skill.py directly from its bundled skill path."""
    spec = importlib.util.spec_from_file_location("validate_skill_hygiene", SCRIPT_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def test_root_and_bundled_licenses_exist_and_match() -> None:
    """Root LICENSE and bundled skill LICENSE must exist and be byte-identical Apache-2.0."""
    root_lic = REPO_ROOT / "LICENSE"
    skill_lic = REPO_ROOT / "skills" / "skills-engineering" / "LICENSE"
    assert root_lic.is_file()
    assert skill_lic.is_file()
    root_bytes = root_lic.read_bytes()
    assert b"Apache License" in root_bytes and b"Version 2.0" in root_bytes
    assert root_bytes == skill_lic.read_bytes()


def test_codeowners_protects_all_paths() -> None:
    """CODEOWNERS must exist and assign @Sangwon91 for all paths."""
    codeowners = REPO_ROOT / ".github" / "CODEOWNERS"
    assert codeowners.is_file()
    lines = [
        line.strip()
        for line in codeowners.read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.strip().startswith("#")
    ]
    assert "* @Sangwon91" in lines


def test_ci_workflow_is_valid_least_privilege_yaml() -> None:
    """CI workflow must parse cleanly, enforce least privilege, pin actions, and define both jobs."""
    ci_path = REPO_ROOT / ".github" / "workflows" / "ci.yml"
    assert ci_path.is_file()
    data = yaml.safe_load(ci_path.read_text(encoding="utf-8"))
    assert isinstance(data, dict)

    assert data.get("permissions") == {"contents": "read"}

    triggers = data.get("on", data.get(True))
    assert isinstance(triggers, dict)
    assert triggers.get("push", {}).get("branches") == ["main"]
    assert triggers.get("pull_request", {}).get("branches") == ["main"]

    concurrency = data.get("concurrency")
    assert isinstance(concurrency, dict)
    assert concurrency.get("group") == "${{ github.workflow }}-${{ github.ref }}"
    assert concurrency.get("cancel-in-progress") == "${{ github.ref != 'refs/heads/main' }}"

    jobs = data.get("jobs")
    assert isinstance(jobs, dict)
    assert set(jobs.keys()) == {"test", "self-validate"}

    for job_name, job in jobs.items():
        assert job.get("timeout-minutes") == 10, f"{job_name} missing timeout-minutes: 10"
        steps = job.get("steps", [])
        assert isinstance(steps, list) and steps
        for step in steps:
            uses = step.get("uses")
            if uses is not None:
                assert EXACT_PIN_RE.search(uses), (
                    f"Action {uses!r} in job {job_name!r} must be pinned to an exact version or commit SHA"
                )

    test_runs = "\n".join(step.get("run", "") for step in jobs["test"]["steps"])
    assert (
        "uv run --with pytest --with hypothesis --with pyyaml --with markdown-it-py pytest tests/ -v"
        in test_runs
    )

    self_val_runs = "\n".join(step.get("run", "") for step in jobs["self-validate"]["steps"])
    assert (
        "uv run skills/skills-engineering/scripts/validate_skill.py --fail-on-warn skills/skills-engineering"
        in self_val_runs
    )


def test_tracked_files_contain_no_secrets() -> None:
    """No git-tracked repository file may match real secret patterns (zero exemptions)."""
    m = _load_validator()
    tracked = subprocess.run(
        ["git", "-C", str(REPO_ROOT), "ls-files", "-z"],
        capture_output=True,
        check=True,
    ).stdout.split(b"\0")

    scanned: set[str] = set()
    for raw_path in tracked:
        if not raw_path:
            continue
        rel = raw_path.decode("utf-8")
        path = REPO_ROOT / rel
        if not path.is_file() or path.stat().st_size > 2 * 1024 * 1024:
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        scanned.add(rel)
        findings = m.scan_secrets_in_text(m.RelativePath(rel), text)
        assert findings == [], f"Secret pattern hit in {rel}: {findings}"

    assert "skills/skills-engineering/scripts/validate_skill.py" in scanned
    assert "tests/test_validate_skill.py" in scanned
