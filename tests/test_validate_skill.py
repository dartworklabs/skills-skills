"""Unit, property, integration, and CLI tests for validate_skill.py."""

from __future__ import annotations

import importlib.util
import json
import os
from pathlib import Path
import string
import subprocess
import sys

from hypothesis import given, settings, strategies as st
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
        "---\nname: demo-skill\ndescription: \"Use when testing snapshot loading.\"\n---\n\n"
        "See [Guide](references/Guide.md).\n",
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


def _valid_skill_md(body: str) -> str:
    """Return a valid SKILL.md document wrapping the given Markdown body."""
    return (
        "---\n"
        "name: demo-skill\n"
        'description: "Use when testing validator rules."\n'
        "---\n\n"
        f"{body}\n"
    )


def test_e005_broken_markdown_and_html_links_and_case_mismatch_pure_core() -> None:
    """Broken links, images, reference definitions, HTML links, and case mismatches trigger E005."""
    m = load_module()
    body = (
        "See [missing](references/missing.md).\n"
        "Image ![pic](assets/missing.png).\n"
        "Case mismatch [Create](references/Create.md).\n"
        "Ref link [guide][missing-ref].\n"
        '<a href="references/missing-html.md">HTML</a>\n'
        '<img src="assets/missing-img.png" />\n'
        "\n"
        "<div>\n"
        '  <a href="references/block-missing.md">Block</a>\n'
        "</div>\n"
        "\n"
        "[missing-ref]: references/missing-ref.md\n"
        "[unused-ref]: references/unused-missing.md\n"
    )
    snap = make_snapshot(
        m,
        "demo-skill",
        {
            "SKILL.md": _valid_skill_md(body),
            "references/create.md": "# Create\n",
        },
    )
    report = m.validate_snapshot(snap)
    e005_errors = [f for f in report.errors if f.rule_id == m.ErrorRuleId.E005]
    messages = "\n".join(f.message for f in e005_errors)
    for target in (
        "references/missing.md",
        "assets/missing.png",
        "references/Create.md",
        "references/missing-ref.md",
        "references/unused-missing.md",
        "references/missing-html.md",
        "assets/missing-img.png",
        "references/block-missing.md",
    ):
        assert target in messages, (target, messages)


def test_e005_case_mismatch_detected_on_real_filesystem(tmp_path: Path) -> None:
    """Case-mismatch links trigger E005 even on case-insensitive macOS APFS filesystems."""
    m = load_module()
    skill_dir = tmp_path / "demo-skill"
    refs_dir = skill_dir / "references"
    refs_dir.mkdir(parents=True)
    (refs_dir / "create.md").write_text("# Create\n", encoding="utf-8")
    (skill_dir / "SKILL.md").write_text(
        _valid_skill_md("See [Create](references/Create.md)."),
        encoding="utf-8",
    )

    snap = m.load_skill_snapshot(skill_dir)
    report = m.validate_snapshot(snap)
    assert any(f.rule_id == m.ErrorRuleId.E005 for f in report.errors)


def test_e005_skips_uris_fragments_placeholders_and_code_contexts() -> None:
    """URI schemes, fragments, template placeholders, and code spans/blocks do not trigger E005."""
    m = load_module()
    body = (
        "External [web](https://example.com/not-a-file) and [mail](mailto:dev@example.com).\n"
        "Local fragment [top](#overview) and valid [create](references/create.md#steps).\n"
        "Placeholders: [p1](<path>), [p2](references/<name>.md), [p3](references/{mode}.md), "
        "[p4](references/$FILE), [p5](references/*.md).\n"
        "Inline code `[broken](references/nope.md)` and `references/also-nope.md`.\n"
        "\n"
        "```markdown\n"
        "[fenced](references/fenced-missing.md)\n"
        '<a href="references/fenced-html.md">nope</a>\n'
        "```\n"
        "\n"
        "    [indented](references/indented-missing.md)\n"
    )
    snap = make_snapshot(
        m,
        "demo-skill",
        {
            "SKILL.md": _valid_skill_md(body),
            "references/create.md": "# Create\n",
        },
    )
    report = m.validate_snapshot(snap)
    assert report.errors == ()
    assert report.warnings == ()


def test_e006_escaping_links_absolute_links_and_symlinks(tmp_path: Path) -> None:
    """Escaping ../ links, /abs links, and escaping/dangling symlinks trigger E006."""
    m = load_module()
    body = (
        "Escape [out](../outside.md).\n"
        "Absolute [abs](/abs/path.md).\n"
        'HTML abs <a href="/etc/hosts">hosts</a>.\n'
        "Valid ref [a](references/a.md).\n"
    )
    snap = make_snapshot(
        m,
        "demo-skill",
        {
            "SKILL.md": _valid_skill_md(body),
            "references/a.md": "Back to [root](../SKILL.md) and bad [escape](../../outside.md).\n",
        },
    )
    report = m.validate_snapshot(snap)
    e006_errors = [f for f in report.errors if f.rule_id == m.ErrorRuleId.E006]
    assert len(e006_errors) == 4
    # In-root ../SKILL.md from references/a.md must NOT trigger E006 or E005.
    assert not any(f.rule_id == m.ErrorRuleId.E005 for f in report.errors)

    # Real tmp_path filesystem symlink checks
    outside = tmp_path / "outside.txt"
    outside.write_text("outside\n", encoding="utf-8")
    skill_dir = tmp_path / "demo-skill"
    skill_dir.mkdir()
    (skill_dir / "SKILL.md").write_text(_valid_skill_md("# Clean"), encoding="utf-8")
    (skill_dir / "escape.md").symlink_to(outside)
    (skill_dir / "dangling.md").symlink_to("references/nonexistent.md")

    fs_report = m.validate_snapshot(m.load_skill_snapshot(skill_dir))
    fs_e006 = [f for f in fs_report.errors if f.rule_id == m.ErrorRuleId.E006]
    assert {f.path.value for f in fs_e006} == {"escape.md", "dangling.md"}


def test_e007_detects_all_secret_patterns_without_echoing_and_ignores_placeholders() -> None:
    """High-entropy synthetic secrets trigger E007 with zero matched text echoed; placeholders pass."""
    m = load_module()
    # Construct all synthetic secret tokens dynamically so no literal secret exists in tests.
    synthetic_secrets = [
        "ghp_" + "aB1cD2eF3gH4iJ5kL6mN7oP8qR9sT0uV1wX2",
        "github_pat_" + "11ABCDEFG234567890_hIjKlMnOpQrStUvWxYz0123456789",
        "AKIA" + "IOSFODNN7EXAMPLE",
        "ASIA" + "9876543210ABCDEF",
        "xoxb-" + "1234567890-9876543210-aBcDeFgHiJkLmNoPqR",
        "sk-ant-" + "api03-aB1cD2eF3gH4iJ5kL6mN7oP8qR9sT0uV",
        "sk-proj-" + "aB1cD2eF3gH4iJ5kL6mN7oP8qR9sT0uV",
        "sk-svcacct-" + "aB1cD2eF3gH4iJ5kL6mN7oP8qR9sT0uV",
        "sk-admin-" + "aB1cD2eF3gH4iJ5kL6mN7oP8qR9sT0uV",
        "AIza" + "SyDaB1cD2eF3gH4iJ5kL6mN7oP8qR9sT0uV",
        "figd_" + "aB1cD2eF3gH4iJ5kL6mN7oP8qR9sT0uV",
        "ntn_" + "aB1cD2eF3gH4iJ5kL6mN7oP8qR9sT0uV",
        "secret_" + "aB1cD2eF3gH4iJ5kL6mN7oP8qR9sT0uV1wX2yZ3",
        "hf_" + "aB1cD2eF3gH4iJ5kL6mN7oP8qR9sT0uV1wX2",
        "sk_live_" + "aB1cD2eF3gH4iJ5kL6mN7oP8qR9sT0uV",
        "rk_live_" + "aB1cD2eF3gH4iJ5kL6mN7oP8qR9sT0uV",
        "123456789" + ":AAHdqTcvCH1vGWJxfSeofSAs0K5PALDsaw",
        "-----BEGIN " + "RSA PRIVATE KEY-----",
    ]
    for token in synthetic_secrets:
        findings = m.scan_secrets_in_text(m.RelativePath("SKILL.md"), f"value = {token}\n")
        assert len(findings) >= 1, f"Expected E007 for pattern starting with {token[:6]}"
        for finding in findings:
            assert finding.rule_id == m.ErrorRuleId.E007
            assert token not in finding.message
            assert token[4:] not in finding.message

    # Low-entropy placeholders (< 8 distinct lowercase chars in body) must NOT trigger E007.
    placeholders = [
        "ghp_" + "x" * 36,
        "sk-ant-" + "a" * 32,
        "AKIA" + "X" * 16,
        "hf_" + "abcd" * 8,
    ]
    for placeholder in placeholders:
        findings = m.scan_secrets_in_text(m.RelativePath("SKILL.md"), f"example = {placeholder}\n")
        assert findings == [], f"Placeholder should not trigger E007: {placeholder[:8]}"

    # Repository hygiene self-check: neither validate_skill.py nor this test file contains secrets.
    assert m.scan_secrets_in_text(
        m.RelativePath("skills/skills-engineering/scripts/validate_skill.py"),
        SCRIPT_PATH.read_text(encoding="utf-8"),
    ) == []
    assert m.scan_secrets_in_text(
        m.RelativePath("tests/test_validate_skill.py"),
        Path(__file__).read_text(encoding="utf-8"),
    ) == []


def test_w001_two_hop_reference_warns_while_direct_sibling_crosslink_passes() -> None:
    """2-hop reference triggers W001; cross-link between two directly linked references does not."""
    m = load_module()
    two_hop = make_snapshot(
        m,
        "demo-skill",
        {
            "SKILL.md": _valid_skill_md("Read [A](references/a.md)."),
            "references/a.md": "Also see [B](b.md).\n",
            "references/b.md": "# B\n",
        },
    )
    report_2hop = m.validate_snapshot(two_hop)
    assert report_2hop.errors == ()
    assert [(f.rule_id, f.path.value) for f in report_2hop.warnings] == [
        (m.WarningRuleId.W001, "references/b.md")
    ]

    sibling = make_snapshot(
        m,
        "demo-skill",
        {
            "SKILL.md": _valid_skill_md("Read [A](references/a.md) and [B](references/b.md)."),
            "references/a.md": "Cross-link to [B](b.md).\n",
            "references/b.md": "Cross-link to [A](a.md).\n",
        },
    )
    report_sibling = m.validate_snapshot(sibling)
    assert report_sibling.errors == ()
    assert report_sibling.warnings == ()


def test_w002_orphan_scoping_directory_links_and_backtick_reachability() -> None:
    """W002 flags unreachable references/**/*.md only, supports dir links and backtick reachability."""
    m = load_module()
    orphan_snap = make_snapshot(
        m,
        "demo-skill",
        {
            "SKILL.md": _valid_skill_md(
                "Backtick ref `references/guide.md` and non-existent example `references/example-only.md`."
            ),
            "references/guide.md": "# Guide\n",
            "references/orphan.md": "Self link [self](orphan.md).\n",
            "evals/foo.md": "# Eval\n",
            "assets/bar.md": "# Asset\n",
            "LICENSE": "Apache-2.0\n",
            "scripts/helper.py": "print('ok')\n",
        },
    )
    report = m.validate_snapshot(orphan_snap)
    assert report.errors == ()
    assert [(f.rule_id, f.path.value) for f in report.warnings] == [
        (m.WarningRuleId.W002, "references/orphan.md")
    ]

    dir_link_snap = make_snapshot(
        m,
        "demo-skill",
        {
            "SKILL.md": _valid_skill_md("See all guides in [references](references/)."),
            "references/a.md": "# A\n",
            "references/sub/b.md": "# B\n",
        },
    )
    dir_report = m.validate_snapshot(dir_link_snap)
    assert dir_report.errors == ()
    assert dir_report.warnings == ()


def test_w001_w002_dot_only_backticks_do_not_expand_to_all_files() -> None:
    """Dot-only backticks (`.`, `./`, `..`) never mark orphan references reachable."""
    m = load_module()
    skill_dot_snap = make_snapshot(
        m,
        "demo-skill",
        {
            "SKILL.md": _valid_skill_md("Run from `.`, `./`, or `..` and see [A](references/a.md)."),
            "references/a.md": "Use `.` and `..` when navigating.\n",
            "references/orphan.md": "# Orphan\n",
        },
    )
    report = m.validate_snapshot(skill_dot_snap)
    assert report.errors == ()
    assert [(f.rule_id, f.path.value) for f in report.warnings] == [
        (m.WarningRuleId.W002, "references/orphan.md")
    ]


def test_e005_angle_bracket_missing_path_errors_while_single_token_placeholder_skips() -> None:
    """Broken angle-bracket paths like `<references/missing.md>` trigger E005; `<path>` skips."""
    m = load_module()
    snap = make_snapshot(
        m,
        "demo-skill",
        {
            "SKILL.md": _valid_skill_md(
                "Placeholder [p1](<path>) and broken [doc](<references/missing.md>)."
            )
        },
    )
    report = m.validate_snapshot(snap)
    e005_errors = [f for f in report.errors if f.rule_id == m.ErrorRuleId.E005]
    assert len(e005_errors) == 1
    assert "references/missing.md" in e005_errors[0].message


def test_w004_tool_and_host_path_detection_and_section_exclusions() -> None:
    """W004 catches host tools/paths while ignoring ordinary English and Prerequisites/Environment/전제."""
    m = load_module()
    trigger_lines = [
        "Invoke `Read` to inspect files.",
        "Invoke `Bash` to run commands.",
        "Use the Read tool directly.",
        "Update TodoWrite before proceeding.",
        "Call AskUserQuestion when unsure.",
        "Query mcp__notion_search for context.",
        "Edit ~/.claude/settings.json directly.",
        "Check ~/.cursor/rules first.",
        "Inspect ~/.codex/config.toml.",
        "Read .claude/skills/foo/SKILL.md.",
        "Read .cursor/skills/bar/SKILL.md.",
        "Load .agents/skills/my-skill/SKILL.md.",
        "Load .agents/skills/other-skill/SKILL.md.",
        "Use ${CLAUDE_PLUGIN_ROOT}/scripts/run.sh.",
    ]
    for line in trigger_lines:
        snap = make_snapshot(m, "demo-skill", {"SKILL.md": _valid_skill_md(line)})
        report = m.validate_snapshot(snap)
        assert [f.rule_id for f in report.warnings] == [m.WarningRuleId.W004], line

    clean_body = (
        "Read the document and search for errors; write a clear summary and edit the draft.\n"
        "Reference .agents/skills/<skill-name> as a generic placeholder path.\n"
        "\n"
        "## Prerequisites\n"
        "Local setup may mention `Bash` or `~/.claude/` here.\n"
        "\n"
        "### Environment\n"
        "Uses `${CLAUDE_PLUGIN_ROOT}` and `Read` inside Environment.\n"
        "\n"
        "## 전제\n"
        "여기서는 `Grep` 및 `.cursor/skills/` 설명을 허용한다.\n"
        "\n"
        "## Usage\n"
        "Back in main body, `Write` must warn.\n"
    )
    snap = make_snapshot(m, "demo-skill", {"SKILL.md": _valid_skill_md(clean_body)})
    report = m.validate_snapshot(snap)
    assert report.errors == ()
    assert len(report.warnings) == 1
    assert report.warnings[0].rule_id == m.WarningRuleId.W004
    assert "Usage" not in report.warnings[0].message


def test_w005_body_length_line_and_word_thresholds() -> None:
    """W005 warns above 300 body lines or 3,000 body words with progressive-disclosure cue."""
    m = load_module()
    fm = "---\nname: demo-skill\ndescription: \"Use when testing length.\"\n---\n"

    ok_300 = fm + "".join(f"line {i}\n" for i in range(300))
    ok_report = m.validate_snapshot(make_snapshot(m, "demo-skill", {"SKILL.md": ok_300}))
    assert ok_report.errors == ()
    assert ok_report.warnings == ()

    over_lines = fm + "".join(f"line {i}\n" for i in range(301))
    line_report = m.validate_snapshot(make_snapshot(m, "demo-skill", {"SKILL.md": over_lines}))
    assert [f.rule_id for f in line_report.warnings] == [m.WarningRuleId.W005]
    assert "progressive-disclosure" in line_report.warnings[0].message.lower()
    assert "not a hard" in line_report.warnings[0].message.lower()

    over_words = fm + ("word " * 3001) + "\n"
    word_report = m.validate_snapshot(make_snapshot(m, "demo-skill", {"SKILL.md": over_words}))
    assert [f.rule_id for f in word_report.warnings] == [m.WarningRuleId.W005]


def test_suppressions_for_warnings_reject_empty_reason_and_never_suppress_errors() -> None:
    """Valid W* suppressions move findings to report.suppressed; empty reason or E* stays active."""
    m = load_module()

    # Direct parse_suppressions contract check
    parsed = m.parse_suppressions(
        [
            '<!-- validate-skill: ignore W004 reason="next line bad example" -->',
            "Use `Read` here",
            'Use `Bash` here <!-- validate-skill: ignore W004 reason="inline example" -->',
            '<!-- validate-skill: ignore W004 reason="   " -->',
            '<!-- validate-skill: ignore E005 reason="cannot suppress error" -->',
        ]
    )
    assert (m.WarningRuleId.W004, "next line bad example") in parsed.get(2, [])
    assert (m.WarningRuleId.W004, "inline example") in parsed.get(3, [])
    assert 4 not in parsed
    assert 5 not in parsed

    secret_token = "ghp_" + "aB1cD2eF3gH4iJ5kL6mN7oP8qR9sT0uV1wX2"
    body = (
        '<!-- validate-skill: ignore W004 reason="preceding bad example" -->\n'
        "Bad example: `Read`.\n"
        'Inline bad example: `Bash` <!-- validate-skill: ignore W004 reason="inline bad example" -->\n'
        'Unsuppressed empty reason: `Edit` <!-- validate-skill: ignore W004 reason="" -->\n'
        'Attempt suppress error link: [bad](references/nope.md) <!-- validate-skill: ignore E005 reason="nope" -->\n'
        f'Attempt suppress secret: {secret_token} <!-- validate-skill: ignore E007 reason="nope" -->\n'
    )
    snap = make_snapshot(
        m,
        "demo-skill",
        {
            "SKILL.md": _valid_skill_md(body),
            "references/orphan.md": (
                '<!-- validate-skill: ignore W002 reason="intentional standalone appendix" -->\n'
                "# Appendix\n"
            ),
        },
    )
    report = m.validate_snapshot(snap)
    assert {f.rule_id for f in report.errors} == {m.ErrorRuleId.E005, m.ErrorRuleId.E007}
    assert [f.rule_id for f in report.warnings] == [m.WarningRuleId.W004]
    assert len(report.suppressed) == 3
    assert {f.rule_id for f in report.suppressed} == {m.WarningRuleId.W004, m.WarningRuleId.W002}
    assert {f.reason for f in report.suppressed} == {
        "preceding bad example",
        "inline bad example",
        "intentional standalone appendix",
    }


def test_suppressions_cover_w001_w003_w005_and_inline_does_not_leak_to_next_line() -> None:
    """W001, W003, and W005 support suppressions; inline suppression affects only its own line."""
    m = load_module()
    fm_and_body = (
        "---\n"
        "name: demo-skill\n"
        '# <!-- validate-skill: ignore W003 reason="legacy multiline description" -->\n'
        "description: >\n"
        "  Use when testing suppressions across rules.\n"
        "---\n"
        '<!-- validate-skill: ignore W005 reason="intentional comprehensive router" -->\n'
        "See [A](references/a.md).\n"
        'Inline only: `Read` <!-- validate-skill: ignore W004 reason="line 9 only" -->\n'
        "Next line must still warn: `Bash`.\n"
        + "".join(f"body line {i}\n" for i in range(305))
    )
    snap = make_snapshot(
        m,
        "demo-skill",
        {
            "SKILL.md": fm_and_body,
            "references/a.md": "See [B](b.md).\n",
            "references/b.md": (
                '<!-- validate-skill: ignore W001 reason="documented 2-hop appendix" -->\n'
                "# B\n"
            ),
        },
    )
    report = m.validate_snapshot(snap)
    assert report.errors == ()
    assert [f.rule_id for f in report.warnings] == [m.WarningRuleId.W004]
    assert report.warnings[0].line == m.LineNumber(10)
    assert {f.rule_id for f in report.suppressed} == {
        m.WarningRuleId.W001,
        m.WarningRuleId.W003,
        m.WarningRuleId.W004,
        m.WarningRuleId.W005,
    }


@settings(max_examples=60, deadline=None)
@given(content=st.text(max_size=600))
def test_property_validate_snapshot_never_crashes_on_arbitrary_utf8(content: str) -> None:
    """Arbitrary UTF-8 SKILL.md input always returns a ValidationReport without raising."""
    m = load_module()
    snap = make_snapshot(m, "demo-skill", {"SKILL.md": content})
    report = m.validate_snapshot(snap)
    assert isinstance(report, m.ValidationReport)


@settings(max_examples=50, deadline=None)
@given(
    body=st.text(
        alphabet=string.ascii_letters + string.digits,
        min_size=32,
        max_size=46,
    ).filter(lambda s: len(set(s.lower())) >= 8)
)
def test_property_synthetic_ghp_tokens_always_trigger_e007_and_never_echo(body: str) -> None:
    """Generated high-entropy ghp_ tokens (len 36..50) always trigger E007 and never echo."""
    m = load_module()
    token = "ghp_" + body
    findings = m.scan_secrets_in_text(m.RelativePath("SKILL.md"), f"token={token}\n")
    assert any(f.rule_id == m.ErrorRuleId.E007 for f in findings)
    for finding in findings:
        assert token not in finding.message
        assert body not in finding.message


def _snapshot_tree_state(root: Path) -> list[tuple[str, int]]:
    """Capture sorted (relative POSIX path, mtime_ns) entries under `root`."""
    entries: list[tuple[str, int]] = []
    for path in sorted(root.rglob("*")):
        st = path.lstat()
        entries.append((path.relative_to(root).as_posix(), st.st_mtime_ns))
    return entries


def _run_cli_python(*args: str) -> subprocess.CompletedProcess[str]:
    """Run validate_skill.py directly via the current Python interpreter."""
    env = dict(os.environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    return subprocess.run(
        [sys.executable, str(SCRIPT_PATH), *args],
        capture_output=True,
        text=True,
        check=False,
        env=env,
    )


def test_cli_output_shell_helpers_render_text_json_and_exit_codes() -> None:
    """render_text, render_json, and compute_exit_code enforce the output/exit contract."""
    m = load_module()
    err_with_line = m.ErrorFinding(
        rule_id=m.ErrorRuleId.E003,
        path=m.RelativePath("SKILL.md"),
        line=m.LineNumber(2),
        message="Name mismatch.",
    )
    err_no_line = m.ErrorFinding(
        rule_id=m.ErrorRuleId.E001,
        path=m.RelativePath("SKILL.md"),
        line=None,
        message="Missing file.",
    )
    warn_no_line = m.WarningFinding(
        rule_id=m.WarningRuleId.W001,
        path=m.RelativePath("references/deep.md"),
        line=None,
        message="2-hop reference.",
    )
    sup = m.SuppressedFinding(
        rule_id=m.WarningRuleId.W004,
        path=m.RelativePath("SKILL.md"),
        line=m.LineNumber(9),
        reason="Documented anti-pattern",
    )

    clean = m.ValidationReport(errors=(), warnings=(), suppressed=())
    assert m.compute_exit_code(clean, fail_on_warn=False) == 0
    assert m.compute_exit_code(clean, fail_on_warn=True) == 0

    suppressed_only = m.ValidationReport(errors=(), warnings=(), suppressed=(sup,))
    assert m.compute_exit_code(suppressed_only, fail_on_warn=True) == 0

    warn_only = m.ValidationReport(errors=(), warnings=(warn_no_line,), suppressed=())
    assert m.compute_exit_code(warn_only, fail_on_warn=False) == 0
    assert m.compute_exit_code(warn_only, fail_on_warn=True) == 1

    mixed = m.ValidationReport(
        errors=(err_with_line, err_no_line),
        warnings=(warn_no_line,),
        suppressed=(sup,),
    )
    assert m.compute_exit_code(mixed, fail_on_warn=False) == 1
    assert m.compute_exit_code(mixed, fail_on_warn=True) == 1

    rendered_text = m.render_text(mixed, "skills/demo-skill")
    assert rendered_text.splitlines() == [
        "ERROR [E003] SKILL.md:2: Name mismatch.",
        "ERROR [E001] SKILL.md: Missing file.",
        "WARN [W001] references/deep.md: 2-hop reference.",
        "errors=2 warnings=1 suppressed=1",
    ]

    rendered_json = m.render_json(mixed, "skills/demo-skill")
    payload = json.loads(rendered_json)
    assert set(payload.keys()) == {
        "schema_version",
        "skill_dir",
        "errors",
        "warnings",
        "suppressed",
    }
    assert payload["schema_version"] == 1
    assert payload["skill_dir"] == "skills/demo-skill"
    assert payload["errors"] == [
        {"rule_id": "E003", "path": "SKILL.md", "line": 2, "message": "Name mismatch."},
        {"rule_id": "E001", "path": "SKILL.md", "line": None, "message": "Missing file."},
    ]
    assert payload["warnings"] == [
        {
            "rule_id": "W001",
            "path": "references/deep.md",
            "line": None,
            "message": "2-hop reference.",
        }
    ]
    assert payload["suppressed"] == [
        {
            "rule_id": "W004",
            "path": "SKILL.md",
            "line": 9,
            "reason": "Documented anti-pattern",
        }
    ]


def test_cli_valid_skill_dir_exits_zero_with_text_summary_and_empty_stderr(
    tmp_path: Path,
) -> None:
    """Valid skill dir exits 0 with errors=0 warnings=0 suppressed=0 on stdout and empty stderr."""
    skill_dir = tmp_path / "demo-skill"
    skill_dir.mkdir()
    (skill_dir / "SKILL.md").write_text(_valid_skill_md("# Demo\n\nAll good."), encoding="utf-8")

    proc = _run_cli_python(str(skill_dir))
    assert proc.returncode == 0
    assert proc.stdout.strip() == "errors=0 warnings=0 suppressed=0"
    assert proc.stderr == ""


def test_cli_warning_exit_code_respects_fail_on_warn(tmp_path: Path) -> None:
    """W003 exits 0 by default and exits 1 with --fail-on-warn; suppressed warnings exit 0."""
    skill_dir = tmp_path / "demo-skill"
    skill_dir.mkdir()
    (skill_dir / "SKILL.md").write_text(
        "---\n"
        "name: demo-skill\n"
        "description: >\n"
        "  Block scalar triggers W003.\n"
        "---\n\n# Demo\n",
        encoding="utf-8",
    )

    default_proc = _run_cli_python(str(skill_dir))
    assert default_proc.returncode == 0
    assert "WARN [W003] SKILL.md:3:" in default_proc.stdout
    assert default_proc.stdout.splitlines()[-1] == "errors=0 warnings=1 suppressed=0"
    assert default_proc.stderr == ""

    strict_proc = _run_cli_python("--fail-on-warn", str(skill_dir))
    assert strict_proc.returncode == 1
    assert "WARN [W003] SKILL.md:3:" in strict_proc.stdout
    assert strict_proc.stderr == ""

    # Suppressed warning exits 0 even under --fail-on-warn and appears in JSON suppressed array.
    (skill_dir / "SKILL.md").write_text(
        "---\n"
        "name: demo-skill\n"
        '# <!-- validate-skill: ignore W003 reason="legacy multiline example" -->\n'
        "description: >\n"
        "  Block scalar suppressed.\n"
        "---\n\n# Demo\n",
        encoding="utf-8",
    )
    sup_proc = _run_cli_python("--format", "json", "--fail-on-warn", str(skill_dir))
    assert sup_proc.returncode == 0
    assert sup_proc.stderr == ""
    sup_data = json.loads(sup_proc.stdout)
    assert sup_data["errors"] == []
    assert sup_data["warnings"] == []
    assert sup_data["suppressed"] == [
        {
            "rule_id": "W003",
            "path": "SKILL.md",
            "line": 4,
            "reason": "legacy multiline example",
        }
    ]


def test_cli_error_exit_one_and_json_schema_contract(tmp_path: Path) -> None:
    """E003 exits 1 and --format json emits schema_version=1 with empty stderr."""
    skill_dir = tmp_path / "demo-skill"
    skill_dir.mkdir()
    (skill_dir / "SKILL.md").write_text(
        "---\n"
        "name: wrong-name\n"
        'description: "Use when checking E003 JSON output."\n'
        "---\n\n# Demo\n",
        encoding="utf-8",
    )

    text_proc = _run_cli_python(str(skill_dir))
    assert text_proc.returncode == 1
    assert "ERROR [E003] SKILL.md:2:" in text_proc.stdout
    assert text_proc.stdout.splitlines()[-1] == "errors=1 warnings=0 suppressed=0"
    assert text_proc.stderr == ""

    json_proc = _run_cli_python("--format", "json", str(skill_dir))
    assert json_proc.returncode == 1
    assert json_proc.stderr == ""
    payload = json.loads(json_proc.stdout)
    assert set(payload.keys()) == {
        "schema_version",
        "skill_dir",
        "errors",
        "warnings",
        "suppressed",
    }
    assert payload["schema_version"] == 1
    assert payload["skill_dir"] == str(skill_dir)
    assert len(payload["errors"]) == 1
    assert set(payload["errors"][0].keys()) == {"rule_id", "path", "line", "message"}
    assert payload["errors"][0]["rule_id"] == "E003"
    assert payload["errors"][0]["path"] == "SKILL.md"
    assert payload["errors"][0]["line"] == 2
    assert payload["warnings"] == []
    assert payload["suppressed"] == []


def test_cli_secret_non_echoing_in_text_and_json(tmp_path: Path) -> None:
    """Synthetic secret triggers exit 1 and never appears in text or JSON stdout/stderr."""
    secret_body = "aB1cD2eF3gH4iJ5kL6mN7oP8qR9sT0uV1wX2"
    synthetic_secret = "ghp_" + secret_body
    skill_dir = tmp_path / "demo-skill"
    skill_dir.mkdir()
    (skill_dir / "SKILL.md").write_text(
        _valid_skill_md(f"token = {synthetic_secret}"),
        encoding="utf-8",
    )

    for fmt in ("text", "json"):
        proc = _run_cli_python("--format", fmt, str(skill_dir))
        assert proc.returncode == 1
        assert proc.stderr == ""
        assert synthetic_secret not in proc.stdout
        assert secret_body not in proc.stdout
        assert synthetic_secret not in proc.stderr
        assert secret_body not in proc.stderr
        if fmt == "json":
            data = json.loads(proc.stdout)
            assert [e["rule_id"] for e in data["errors"]] == ["E007"]
        else:
            assert "ERROR [E007] SKILL.md:" in proc.stdout


def test_cli_missing_or_non_directory_and_invalid_args_exit_two_stderr_only(
    tmp_path: Path,
) -> None:
    """Missing path, non-directory path, or invalid CLI args exit 2 with stderr only."""
    missing = tmp_path / "no-such-skill"
    proc_missing = _run_cli_python(str(missing))
    assert proc_missing.returncode == 2
    assert proc_missing.stdout == ""
    assert proc_missing.stderr.strip() != ""

    regular_file = tmp_path / "not-a-dir.md"
    regular_file.write_text("# file\n", encoding="utf-8")
    proc_file = _run_cli_python(str(regular_file))
    assert proc_file.returncode == 2
    assert proc_file.stdout == ""
    assert proc_file.stderr.strip() != ""

    proc_no_args = _run_cli_python()
    assert proc_no_args.returncode == 2
    assert proc_no_args.stdout == ""
    assert proc_no_args.stderr.strip() != ""

    proc_bad_format = _run_cli_python("--format", "yaml", str(tmp_path))
    assert proc_bad_format.returncode == 2
    assert proc_bad_format.stdout == ""
    assert proc_bad_format.stderr.strip() != ""

    proc_empty_path = _run_cli_python("")
    assert proc_empty_path.returncode == 2
    assert proc_empty_path.stdout == ""
    assert proc_empty_path.stderr.strip() != ""


def test_cli_missing_dependency_guard_exits_two_with_guidance(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Missing runtime dependency exits 2 with uv/pip guidance on stderr and empty stdout."""
    m = load_module()
    skill_dir = tmp_path / "demo-skill"
    skill_dir.mkdir()
    (skill_dir / "SKILL.md").write_text(_valid_skill_md("# Demo"), encoding="utf-8")

    # Verify in-process main() guard
    monkeypatch.setattr(m, "_MISSING_DEPENDENCY", "yaml")
    code = m.main([str(skill_dir)])
    captured = capsys.readouterr()
    assert code == 2
    assert captured.out == ""
    assert "uv run" in captured.err
    assert "pip install" in captured.err
    assert "yaml" in captured.err

    # Verify real subprocess ImportError path without site-packages (-S -E)
    sub_proc = subprocess.run(
        [sys.executable, "-S", "-E", str(SCRIPT_PATH), str(skill_dir)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert sub_proc.returncode == 2
    assert sub_proc.stdout == ""
    assert "uv run" in sub_proc.stderr
    assert "pip install" in sub_proc.stderr


def test_cli_unrecoverable_oserror_exits_two_stderr_only(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Unrecoverable OSError during snapshot loading exits 2 with stderr only."""
    m = load_module()
    skill_dir = tmp_path / "demo-skill"
    skill_dir.mkdir()

    def _boom(_path: Path):
        raise OSError("simulated I/O failure")

    monkeypatch.setattr(m, "load_skill_snapshot", _boom)
    code = m.main([str(skill_dir)])
    captured = capsys.readouterr()
    assert code == 2
    assert captured.out == ""
    assert "simulated I/O failure" in captured.err


def test_cli_readonly_invariant_via_uv_run(tmp_path: Path) -> None:
    """Real `uv run` CLI invocation leaves both <skill_dir> and scripts/ completely unmodified."""
    assert os.access(SCRIPT_PATH, os.X_OK), "validate_skill.py must be executable (chmod +x)"

    skill_dir = tmp_path / "demo-skill"
    refs_dir = skill_dir / "references"
    refs_dir.mkdir(parents=True)
    (skill_dir / "SKILL.md").write_text(
        _valid_skill_md("Read [Guide](references/guide.md)."),
        encoding="utf-8",
    )
    (refs_dir / "guide.md").write_text("# Guide\n\nFollow the steps.\n", encoding="utf-8")

    scripts_dir = SCRIPT_PATH.parent
    skill_before = _snapshot_tree_state(skill_dir)
    scripts_before = _snapshot_tree_state(scripts_dir)

    text_proc = subprocess.run(
        ["uv", "run", str(SCRIPT_PATH), str(skill_dir)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert text_proc.returncode == 0, text_proc.stderr
    assert text_proc.stdout.strip() == "errors=0 warnings=0 suppressed=0"

    json_proc = subprocess.run(
        ["uv", "run", str(SCRIPT_PATH), "--format", "json", "--fail-on-warn", str(skill_dir)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert json_proc.returncode == 0, json_proc.stderr
    parsed = json.loads(json_proc.stdout)
    assert parsed["schema_version"] == 1
    assert parsed["errors"] == []
    assert parsed["warnings"] == []
    assert parsed["suppressed"] == []

    skill_after = _snapshot_tree_state(skill_dir)
    scripts_after = _snapshot_tree_state(scripts_dir)
    assert skill_after == skill_before
    assert scripts_after == scripts_before



