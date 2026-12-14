"""Unit, property, integration, and CLI tests for validate_skill.py."""

from __future__ import annotations

import importlib.util
from pathlib import Path
import sys
import pytest

SCRIPT_PATH = (
    Path(__file__).resolve().parent.parent
    / "skills"
    / "skills-engineering"
    / "scripts"
    / "validate_skill.py"
)


def load_module():
    """Import validate_skill.py directly from its bundled skill path."""
    spec = importlib.util.spec_from_file_location("validate_skill", SCRIPT_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules["validate_skill"] = module
    spec.loader.exec_module(module)
    return module


def make_snapshot(module, folder_name: str, files: dict[str, str], **kwargs):
    """Build a minimal pure-core SkillSnapshot from an in-memory file map."""
    existing_paths = frozenset(files.keys())
    dirs: set[str] = set()
    for rel in files:
        parts = rel.split("/")[:-1]
        for idx in range(len(parts)):
            dirs.add("/".join(parts[: idx + 1]))
    return module.SkillSnapshot(
        folder_name=folder_name,
        text_files=dict(files),
        unreadable_files=tuple(kwargs.get("unreadable_files", ())),
        existing_paths=existing_paths | frozenset(kwargs.get("extra_paths", ())),
        existing_dirs=frozenset(dirs) | frozenset(kwargs.get("extra_dirs", ())),
        symlink_issues=tuple(kwargs.get("symlink_issues", ())),
    )


def test_valid_minimal_skill_has_zero_findings() -> None:
    """A minimal valid SKILL.md passes with zero errors and zero warnings."""
    m = load_module()
    snap = make_snapshot(
        m,
        "demo-skill",
        {
            "SKILL.md": (
                "---\n"
                "name: demo-skill\n"
                'description: "Use when testing minimal valid skills."\n'
                "---\n\n"
                "# Demo Skill\n\nFollow the project guide.\n"
            )
        },
    )
    report = m.validate_snapshot(snap)
    assert report.errors == ()
    assert report.warnings == ()
    assert report.suppressed == ()


def test_e001_when_skill_md_missing_or_unreadable() -> None:
    """Missing or unreadable SKILL.md triggers E001."""
    m = load_module()
    missing = m.validate_snapshot(make_snapshot(m, "demo-skill", {}))
    assert [f.rule_id for f in missing.errors] == [m.ErrorRuleId.E001]

    unreadable = m.validate_snapshot(
        make_snapshot(m, "demo-skill", {}, unreadable_files=("SKILL.md",))
    )
    assert [f.rule_id for f in unreadable.errors] == [m.ErrorRuleId.E001]


def test_e002_missing_unclosed_invalid_yaml_or_duplicate_keys() -> None:
    """Malformed frontmatter or duplicate YAML keys trigger E002."""
    m = load_module()
    cases = [
        "# No frontmatter\n",
        "---\nname: demo-skill\n",
        "---\nname: [unclosed\n---\n",
        "---\n- not-a-mapping\n---\n",
        "---\nname: demo-skill\nname: demo-skill\ndescription: ok\n---\n",
    ]
    for content in cases:
        report = m.validate_snapshot(make_snapshot(m, "demo-skill", {"SKILL.md": content}))
        assert any(f.rule_id == m.ErrorRuleId.E002 for f in report.errors), content


def test_e003_name_spec_and_folder_mismatch() -> None:
    """Invalid skill names, >64 chars, or folder name mismatches trigger E003."""
    m = load_module()
    cases = [
        ("demo-skill", "---\ndescription: ok\n---\n"),
        ("demo-skill", "---\nname: Demo_Skill\ndescription: ok\n---\n"),
        ("demo-skill", "---\nname: other-skill\ndescription: ok\n---\n"),
        ("a" * 65, f"---\nname: {'a' * 65}\ndescription: ok\n---\n"),
        ("demo-skill", "---\nname: 123\ndescription: ok\n---\n"),
    ]
    for folder, content in cases:
        report = m.validate_snapshot(make_snapshot(m, folder, {"SKILL.md": content}))
        assert any(f.rule_id == m.ErrorRuleId.E003 for f in report.errors), (folder, content)


def test_e004_description_missing_blank_or_over_1024_chars() -> None:
    """Missing, blank, non-string, or >1024-char descriptions trigger E004."""
    m = load_module()
    cases = [
        "---\nname: demo-skill\n---\n",
        '---\nname: demo-skill\ndescription: "   "\n---\n',
        "---\nname: demo-skill\ndescription: true\n---\n",
        f"---\nname: demo-skill\ndescription: {'x' * 1025}\n---\n",
    ]
    for content in cases:
        report = m.validate_snapshot(make_snapshot(m, "demo-skill", {"SKILL.md": content}))
        assert any(f.rule_id == m.ErrorRuleId.E004 for f in report.errors), content


def test_w003_block_scalar_or_multiline_description_warns() -> None:
    """Block scalar (| or >) or multi-line description emits W003 without error."""
    m = load_module()
    content = (
        "---\n"
        "name: demo-skill\n"
        "description: >\n"
        "  Use when validating block scalar descriptions.\n"
        "---\n\n# Demo\n"
    )
    report = m.validate_snapshot(make_snapshot(m, "demo-skill", {"SKILL.md": content}))
    assert report.errors == ()
    assert [f.rule_id for f in report.warnings] == [m.WarningRuleId.W003]


def test_w003_covers_block_scalar_and_multiline_for_both_name_and_description() -> None:
    """W003 triggers on literal/folded/multiline YAML for both name and description."""
    m = load_module()
    cases = [
        (
            "---\n"
            "name: >-\n"
            "  demo-skill\n"
            'description: "Single line."\n'
            "---\n"
        ),
        (
            "---\n"
            "name:\n"
            "  demo-skill\n"
            'description: "Single line."\n'
            "---\n"
        ),
        (
            "---\n"
            "name: demo-skill\n"
            "description: |\n"
            "  Literal block description.\n"
            "---\n"
        ),
        (
            "---\n"
            "name: demo-skill\n"
            "description: First line\n"
            "  second line.\n"
            "---\n"
        ),
        (
            "---\n"
            "name: demo-skill\n"
            'description: "Line one\\nLine two"\n'
            "---\n"
        ),
    ]
    for content in cases:
        report = m.validate_snapshot(make_snapshot(m, "demo-skill", {"SKILL.md": content}))
        assert report.errors == (), content
        assert [f.rule_id for f in report.warnings] == [m.WarningRuleId.W003], content


def test_nested_mapping_same_key_name_is_not_duplicate_top_level_key() -> None:
    """Keys inside nested frontmatter mappings do not trigger duplicate-key E002."""
    m = load_module()
    content = (
        "---\n"
        "name: demo-skill\n"
        'description: "Use when testing nested metadata."\n'
        "metadata:\n"
        "  name: nested-value\n"
        "  description: nested-description\n"
        "---\n\n# Demo\n"
    )
    report = m.validate_snapshot(make_snapshot(m, "demo-skill", {"SKILL.md": content}))
    assert report.errors == ()
    assert report.warnings == ()


def test_leaf_types_enforce_invariants_and_distinct_finding_types() -> None:
    """RelativePath, LineNumber, and finding dataclasses enforce invariants without severity field."""
    m = load_module()

    assert str(m.RelativePath("SKILL.md")) == "SKILL.md"
    assert str(m.RelativePath("references/guide.md")) == "references/guide.md"
    for bad_path in ("", "/abs/path.md", "../escape.md", "a/../b.md", "./SKILL.md", "a//b.md", "a/b/", "a\\b.md", "a\x00b"):
        with pytest.raises(ValueError):
            m.RelativePath(bad_path)
    with pytest.raises(TypeError):
        m.RelativePath(123)  # type: ignore[arg-type]

    assert str(m.LineNumber(1)) == "1"
    for bad_line in (0, -1, -100):
        with pytest.raises(ValueError):
            m.LineNumber(bad_line)
    for bad_line_type in (True, False, "1", 1.5):
        with pytest.raises(TypeError):
            m.LineNumber(bad_line_type)  # type: ignore[arg-type]

    err = m.ErrorFinding(
        rule_id=m.ErrorRuleId.E003,
        path=m.RelativePath("SKILL.md"),
        line=m.LineNumber(2),
        message="Invalid name",
    )
    warn = m.WarningFinding(
        rule_id=m.WarningRuleId.W003,
        path=m.RelativePath("SKILL.md"),
        line=m.LineNumber(3),
        message="Block scalar",
    )
    sup = m.SuppressedFinding(
        rule_id=m.WarningRuleId.W003,
        path=m.RelativePath("SKILL.md"),
        line=m.LineNumber(3),
        reason="Intentional example",
    )
    assert not hasattr(err, "severity")
    assert not hasattr(warn, "severity")
    assert not hasattr(sup, "severity")

    with pytest.raises(TypeError):
        m.ErrorFinding(
            rule_id=m.WarningRuleId.W003,  # type: ignore[arg-type]
            path=m.RelativePath("SKILL.md"),
            line=None,
            message="Wrong enum",
        )
    with pytest.raises(ValueError):
        m.SuppressedFinding(
            rule_id=m.WarningRuleId.W003,
            path=m.RelativePath("SKILL.md"),
            line=m.LineNumber(3),
            reason="   ",
        )
    with pytest.raises(ValueError):
        m.SymlinkIssue(
            path=m.RelativePath("link.md"),
            target_display="SKILL.md",
            escapes_root=False,
            broken_target=False,
        )


def test_load_skill_snapshot_exact_case_and_bounded_reads(tmp_path: Path) -> None:
    """load_skill_snapshot captures exact-case paths and filters binary/oversized/non-UTF-8 files."""
    m = load_module()
    skill_dir = tmp_path / "demo-skill"
    refs_dir = skill_dir / "references"
    assets_dir = skill_dir / "assets"
    refs_dir.mkdir(parents=True)
    assets_dir.mkdir(parents=True)

    (skill_dir / "SKILL.md").write_text(
        "---\nname: demo-skill\ndescription: \"Use when testing snapshot loading.\"\n---\n",
        encoding="utf-8",
    )
    (refs_dir / "Guide.md").write_text("# Guide\n", encoding="utf-8")
    (assets_dir / "logo.bin").write_bytes(b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR")
    (assets_dir / "bad-utf8.txt").write_bytes(b"\xff\xfe\xfd")
    (assets_dir / "oversized.txt").write_bytes(b"a" * (m.TEXT_LIMIT + 1))

    before_entries = sorted(p.relative_to(skill_dir).as_posix() for p in skill_dir.rglob("*"))
    snap = m.load_skill_snapshot(skill_dir)
    after_entries = sorted(p.relative_to(skill_dir).as_posix() for p in skill_dir.rglob("*"))

    assert before_entries == after_entries
    assert snap.folder_name == "demo-skill"
    assert "references/Guide.md" in snap.existing_paths
    assert "references/guide.md" not in snap.existing_paths
    assert "references" in snap.existing_dirs
    assert "assets" in snap.existing_dirs

    assert "SKILL.md" in snap.text_files
    assert "references/Guide.md" in snap.text_files
    for skipped in ("assets/logo.bin", "assets/bad-utf8.txt", "assets/oversized.txt"):
        assert skipped in snap.existing_paths
        assert skipped not in snap.text_files
        assert skipped in snap.unreadable_files

    report = m.validate_snapshot(snap)
    assert report.errors == ()
    assert report.warnings == ()


def test_load_skill_snapshot_records_symlink_issues_without_following_outside(
    tmp_path: Path,
) -> None:
    """load_skill_snapshot flags escaping/broken symlinks and never traverses external directories."""
    m = load_module()
    outside_dir = tmp_path / "outside"
    outside_dir.mkdir()
    outside_file = outside_dir / "secret.txt"
    outside_file.write_text("outside content\n", encoding="utf-8")

    skill_dir = tmp_path / "demo-skill"
    skill_dir.mkdir()
    (skill_dir / "SKILL.md").write_text(
        "---\nname: demo-skill\ndescription: \"Use when testing symlinks.\"\n---\n",
        encoding="utf-8",
    )
    (skill_dir / "valid-alias.md").symlink_to("SKILL.md")
    (skill_dir / "escape-file.md").symlink_to(outside_file)
    (skill_dir / "escape-dir").symlink_to(outside_dir)
    (skill_dir / "broken-link.md").symlink_to("references/missing.md")

    snap = m.load_skill_snapshot(skill_dir)

    assert "valid-alias.md" in snap.existing_paths
    assert "valid-alias.md" in snap.text_files
    assert "escape-file.md" not in snap.text_files
    assert "escape-dir/secret.txt" not in snap.text_files
    assert "escape-dir/secret.txt" not in snap.existing_paths

    issues_by_path = {issue.path.value: issue for issue in snap.symlink_issues}
    assert set(issues_by_path.keys()) == {"escape-file.md", "escape-dir", "broken-link.md"}
    assert issues_by_path["escape-file.md"].escapes_root is True
    assert issues_by_path["escape-file.md"].broken_target is False
    assert issues_by_path["escape-dir"].escapes_root is True
    assert issues_by_path["escape-dir"].broken_target is False
    assert issues_by_path["broken-link.md"].escapes_root is False
    assert issues_by_path["broken-link.md"].broken_target is True


def test_load_skill_snapshot_rejects_missing_or_file_path(tmp_path: Path) -> None:
    """load_skill_snapshot raises FileNotFoundError or NotADirectoryError on bad inputs."""
    m = load_module()
    with pytest.raises(FileNotFoundError):
        m.load_skill_snapshot(tmp_path / "does-not-exist")

    regular_file = tmp_path / "not-a-dir.txt"
    regular_file.write_text("hello\n", encoding="utf-8")
    with pytest.raises(NotADirectoryError):
        m.load_skill_snapshot(regular_file)

