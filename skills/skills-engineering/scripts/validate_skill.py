#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "pyyaml>=6.0",
#   "markdown-it-py>=3.0",
# ]
# ///
"""Static structural validator for standalone Agent Skills folders.

Architecture (Functional Core, Imperative Shell):
1. Domain Types: Immutable validated leaf values (`ErrorRuleId`, `WarningRuleId`,
   `RelativePath`, `LineNumber`) and distinct finding/report structures without
   severity string discriminators.
2. Input Shell: Read-only, bounded filesystem traversal (`load_skill_snapshot`)
   collecting exact-case paths, symlink containment records, and bounded UTF-8
   text files.
3. Pure Core: Side-effect-free validation (`validate_snapshot`) evaluating
   structural rules over a `SkillSnapshot`.
4. Output Shell: Deterministic text/JSON serialization (`render_text`,
   `render_json`), exit-code policy (`compute_exit_code`), and CLI entrypoint
   (`main`).

Preconditions:
    Requires Python >= 3.10, PyYAML >= 6.0, and markdown-it-py >= 3.0 (declared
    via PEP 723 metadata).
Effects:
    Importing this module performs no filesystem writes. Running `main()`
    reads `<skill_dir>` strictly read-only, writes formatted reports to stdout,
    and writes argument, path, missing-dependency, or I/O errors to stderr.
"""

from __future__ import annotations

import argparse
from collections import deque
from dataclasses import dataclass
from enum import Enum
from html.parser import HTMLParser
import json
import os
from pathlib import Path
import re
import stat
import sys
from typing import Any
from urllib.parse import unquote

_MISSING_DEPENDENCY: str | None = None
try:
    from markdown_it import MarkdownIt
    import yaml
except ImportError as exc:
    MarkdownIt = None  # type: ignore[assignment,misc]
    yaml = None  # type: ignore[assignment]
    _MISSING_DEPENDENCY = exc.name or str(exc)


SCHEMA_VERSION: int = 1
TEXT_LIMIT: int = 2 * 1024 * 1024
BINARY_SNIFF_BYTES: int = 8192
MAX_NAME_LENGTH: int = 64
MAX_DESCRIPTION_LENGTH: int = 1024
SKILL_NAME_RE: re.Pattern[str] = re.compile(r"\A[a-z0-9]+(-[a-z0-9]+)*\Z")
FRONTMATTER_FIRST_CONTENT_LINE: int = 2
W005_MAX_LINES: int = 300
W005_MAX_WORDS: int = 3000
MIN_SECRET_DISTINCT_CHARS: int = 8

URI_SCHEME_RE: re.Pattern[str] = re.compile(r"\A[a-zA-Z][a-zA-Z0-9+.-]*:")
PLACEHOLDER_CHARS: frozenset[str] = frozenset("<>{}$*")
ANGLE_PLACEHOLDER_TOKEN_RE: re.Pattern[str] = re.compile(r"\A[A-Za-z_][A-Za-z0-9_-]*\Z")
SUPPRESSION_RE: re.Pattern[str] = re.compile(
    r'<!--\s*validate-skill:\s*ignore\s+(?P<rule>[A-Z]\d{3})\s+reason="(?P<reason>[^"]*)"\s*-->'
)

HOST_TOOL_NAMES: frozenset[str] = frozenset(
    {
        "Read",
        "Write",
        "Edit",
        "MultiEdit",
        "Bash",
        "Glob",
        "Grep",
        "TodoWrite",
        "NotebookEdit",
        "AskUserQuestion",
        "WebFetch",
        "WebSearch",
        "Shell",
        "StrReplace",
    }
)
INLINE_CODE_SPAN_RE: re.Pattern[str] = re.compile(r"(`+)([^`\n]+?)\1")
HOST_TOOL_PHRASE_RE: re.Pattern[str] = re.compile(
    r"(?<![A-Za-z0-9_])("
    + "|".join(sorted(HOST_TOOL_NAMES, key=len, reverse=True))
    + r")[ \t]+tool\b"
)
HOST_UNIQUE_AND_PATH_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("TodoWrite", re.compile(r"\bTodoWrite\b")),
    ("AskUserQuestion", re.compile(r"\bAskUserQuestion\b")),
    ("mcp__ tool identifier", re.compile(r"(?<![A-Za-z0-9_])mcp__")),
    ("~/.claude/ host path", re.compile(r"~/\.claude/")),
    ("~/.cursor/ host path", re.compile(r"~/\.cursor/")),
    ("~/.codex/ host path", re.compile(r"~/\.codex/")),
    (".claude/skills/ host path", re.compile(r"(?<![A-Za-z0-9_.-])\.claude/skills/")),
    (".cursor/skills/ host path", re.compile(r"(?<![A-Za-z0-9_.-])\.cursor/skills/")),
    (
        ".agents/skills/<skill> host path",
        re.compile(r"(?<![A-Za-z0-9_.-])\.agents/skills/[A-Za-z0-9][A-Za-z0-9._-]*"),
    ),
    ("${CLAUDE_PLUGIN_ROOT} host variable", re.compile(r"\$\{CLAUDE_PLUGIN_ROOT\}")),
)
ATX_HEADING_RE: re.Pattern[str] = re.compile(r"^\s{0,3}(#{1,6})[ \t]+(.+?)(?:[ \t]+#*)?[ \t]*$")
FENCE_RE: re.Pattern[str] = re.compile(r"^\s{0,3}(`{3,}|~{3,})")
EXCLUDED_SECTION_EN_RE: re.Pattern[str] = re.compile(r"^(?:prerequisites|environment)(?:\b|$)")

SECRET_PATTERNS: tuple[tuple[str, re.Pattern[str], bool], ...] = (
    ("GitHub token", re.compile(r"(?<![A-Za-z0-9_])gh[pousr]_(?P<body>[A-Za-z0-9_]{20,})"), True),
    (
        "GitHub fine-grained token",
        re.compile(r"(?<![A-Za-z0-9_])github_pat_(?P<body>[A-Za-z0-9_]{20,})"),
        True,
    ),
    (
        "AWS access key ID",
        re.compile(r"(?<![A-Za-z0-9])(?:AKIA|ASIA)(?P<body>[0-9A-Z]{16})(?![A-Za-z0-9])"),
        True,
    ),
    (
        "Slack token",
        re.compile(r"(?<![A-Za-z0-9_])xox[a-zA-Z0-9]-(?P<body>[A-Za-z0-9-]{10,})"),
        True,
    ),
    (
        "Anthropic API key",
        re.compile(r"(?<![A-Za-z0-9_-])sk-ant-(?P<body>[A-Za-z0-9_-]{20,})"),
        True,
    ),
    (
        "OpenAI API key",
        re.compile(
            r"(?<![A-Za-z0-9_-])sk-(?:proj|svcacct|admin)-(?P<body>[A-Za-z0-9_-]{20,})"
        ),
        True,
    ),
    (
        "Google API key",
        re.compile(r"(?<![A-Za-z0-9_-])AIza(?P<body>[0-9A-Za-z_-]{30,})"),
        True,
    ),
    (
        "Figma access token",
        re.compile(r"(?<![A-Za-z0-9_])figd_(?P<body>[A-Za-z0-9_-]{20,})"),
        True,
    ),
    (
        "Notion integration token",
        re.compile(r"(?<![A-Za-z0-9_])ntn_(?P<body>[A-Za-z0-9]{20,})"),
        True,
    ),
    (
        "Notion legacy secret token",
        re.compile(r"(?<![A-Za-z0-9_])secret_(?P<body>[A-Za-z0-9]{30,})"),
        True,
    ),
    (
        "HuggingFace token",
        re.compile(r"(?<![A-Za-z0-9_])hf_(?P<body>[A-Za-z0-9]{20,})"),
        True,
    ),
    (
        "Stripe live key",
        re.compile(r"(?<![A-Za-z0-9_])(?:sk|rk)_live_(?P<body>[A-Za-z0-9]{20,})"),
        True,
    ),
    (
        "Telegram bot token",
        re.compile(r"(?<![0-9])[0-9]{8,10}:(?P<body>[A-Za-z0-9_-]{32,})(?![A-Za-z0-9_-])"),
        True,
    ),
    (
        "PEM private key",
        re.compile(r"-{5}BEGIN [A-Z0-9 ]*PRIVATE KEY-{5}"),
        False,
    ),
)


# =============================================================================
# Domain Types
# =============================================================================


class ErrorRuleId(Enum):
    """Non-suppressible structural error rule identifiers (`E001`–`E007`)."""

    E001 = "E001"
    E002 = "E002"
    E003 = "E003"
    E004 = "E004"
    E005 = "E005"
    E006 = "E006"
    E007 = "E007"


class WarningRuleId(Enum):
    """Suppressible structural warning rule identifiers (`W001`–`W005`)."""

    W001 = "W001"
    W002 = "W002"
    W003 = "W003"
    W004 = "W004"
    W005 = "W005"


@dataclass(frozen=True)
class RelativePath:
    """Validated normalized POSIX relative path inside a skill directory.

    Preconditions:
        `value` must be a non-empty POSIX relative path containing no leading
        `/`, no trailing `/`, no backslashes, no NUL bytes, and no empty, `.`,
        or `..` segments.
    Failures:
        Raises `TypeError` if `value` is not a `str`, or `ValueError` if any
        path invariant is violated.
    """

    value: str

    def __post_init__(self) -> None:
        """Enforce POSIX relative-path containment invariants."""
        if not isinstance(self.value, str):
            raise TypeError(f"RelativePath value must be str, got {type(self.value).__name__}")
        if not self.value:
            raise ValueError("RelativePath value must not be empty")
        if self.value.startswith("/"):
            raise ValueError(f"RelativePath must not start with '/': {self.value!r}")
        if "\\" in self.value:
            raise ValueError(f"RelativePath must use POSIX '/' separators: {self.value!r}")
        if "\x00" in self.value:
            raise ValueError("RelativePath must not contain NUL bytes")
        parts = self.value.split("/")
        if any(part in ("", ".", "..") for part in parts):
            raise ValueError(
                f"RelativePath must not contain empty, '.', or '..' segments: {self.value!r}"
            )

    def __str__(self) -> str:
        """Return the normalized POSIX relative path string."""
        return self.value


@dataclass(frozen=True)
class LineNumber:
    """Validated 1-based source file line number.

    Preconditions:
        `value` must be an `int` (not `bool`) with `value >= 1`.
    Failures:
        Raises `TypeError` if `value` is a `bool` or non-`int`, or `ValueError`
        if `value < 1`.
    """

    value: int

    def __post_init__(self) -> None:
        """Enforce 1-based positive integer invariant."""
        if isinstance(self.value, bool) or not isinstance(self.value, int):
            raise TypeError(f"LineNumber value must be int, got {type(self.value).__name__}")
        if self.value < 1:
            raise ValueError(f"LineNumber value must be >= 1, got {self.value}")

    def __str__(self) -> str:
        """Return the decimal line number string."""
        return str(self.value)


@dataclass(frozen=True)
class ErrorFinding:
    """Immutable non-suppressible structural error finding.

    Preconditions:
        `rule_id` must be an `ErrorRuleId`, `path` a `RelativePath`, `line` a
        `LineNumber` or `None`, and `message` a non-blank string.
    Failures:
        Raises `TypeError` or `ValueError` if any field invariant fails.
    """

    rule_id: ErrorRuleId
    path: RelativePath
    line: LineNumber | None
    message: str

    def __post_init__(self) -> None:
        """Validate finding field types and non-blank diagnostic message."""
        if not isinstance(self.rule_id, ErrorRuleId):
            raise TypeError(f"rule_id must be ErrorRuleId, got {type(self.rule_id).__name__}")
        if not isinstance(self.path, RelativePath):
            raise TypeError(f"path must be RelativePath, got {type(self.path).__name__}")
        if self.line is not None and not isinstance(self.line, LineNumber):
            raise TypeError(f"line must be LineNumber | None, got {type(self.line).__name__}")
        if not isinstance(self.message, str) or not self.message.strip():
            raise ValueError("ErrorFinding message must be a non-blank string")


@dataclass(frozen=True)
class WarningFinding:
    """Immutable suppressible structural warning finding.

    Preconditions:
        `rule_id` must be a `WarningRuleId`, `path` a `RelativePath`, `line` a
        `LineNumber` or `None`, and `message` a non-blank string.
    Failures:
        Raises `TypeError` or `ValueError` if any field invariant fails.
    """

    rule_id: WarningRuleId
    path: RelativePath
    line: LineNumber | None
    message: str

    def __post_init__(self) -> None:
        """Validate finding field types and non-blank diagnostic message."""
        if not isinstance(self.rule_id, WarningRuleId):
            raise TypeError(f"rule_id must be WarningRuleId, got {type(self.rule_id).__name__}")
        if not isinstance(self.path, RelativePath):
            raise TypeError(f"path must be RelativePath, got {type(self.path).__name__}")
        if self.line is not None and not isinstance(self.line, LineNumber):
            raise TypeError(f"line must be LineNumber | None, got {type(self.line).__name__}")
        if not isinstance(self.message, str) or not self.message.strip():
            raise ValueError("WarningFinding message must be a non-blank string")


@dataclass(frozen=True)
class SuppressedFinding:
    """Immutable record of a warning suppressed by an inline comment.

    Preconditions:
        `rule_id` must be a `WarningRuleId`, `path` a `RelativePath`, `line` a
        `LineNumber`, and `reason` a non-blank explanation string.
    Failures:
        Raises `TypeError` or `ValueError` if any field invariant fails.
    """

    rule_id: WarningRuleId
    path: RelativePath
    line: LineNumber
    reason: str

    def __post_init__(self) -> None:
        """Validate suppressed finding types and non-blank reason."""
        if not isinstance(self.rule_id, WarningRuleId):
            raise TypeError(f"rule_id must be WarningRuleId, got {type(self.rule_id).__name__}")
        if not isinstance(self.path, RelativePath):
            raise TypeError(f"path must be RelativePath, got {type(self.path).__name__}")
        if not isinstance(self.line, LineNumber):
            raise TypeError(f"line must be LineNumber, got {type(self.line).__name__}")
        if not isinstance(self.reason, str) or not self.reason.strip():
            raise ValueError("SuppressedFinding reason must be a non-blank string")


@dataclass(frozen=True)
class ValidationReport:
    """Immutable aggregate result returned by `validate_snapshot`.

    Preconditions:
        `errors`, `warnings`, and `suppressed` must be tuples of their
        respective finding types.
    Failures:
        Raises `TypeError` if any collection is not a tuple or contains an
        item of an unexpected type.
    """

    errors: tuple[ErrorFinding, ...]
    warnings: tuple[WarningFinding, ...]
    suppressed: tuple[SuppressedFinding, ...]

    def __post_init__(self) -> None:
        """Validate report collection container and element types."""
        if not isinstance(self.errors, tuple) or not all(
            isinstance(item, ErrorFinding) for item in self.errors
        ):
            raise TypeError("ValidationReport.errors must be tuple[ErrorFinding, ...]")
        if not isinstance(self.warnings, tuple) or not all(
            isinstance(item, WarningFinding) for item in self.warnings
        ):
            raise TypeError("ValidationReport.warnings must be tuple[WarningFinding, ...]")
        if not isinstance(self.suppressed, tuple) or not all(
            isinstance(item, SuppressedFinding) for item in self.suppressed
        ):
            raise TypeError("ValidationReport.suppressed must be tuple[SuppressedFinding, ...]")


@dataclass(frozen=True)
class SymlinkIssue:
    """Audit record for a symlink that escapes the skill root or is broken.

    Preconditions:
        `path` must be a `RelativePath`, `target_display` a `str`, and at least
        one of `escapes_root` or `broken_target` must be `True`.
    Failures:
        Raises `TypeError` on invalid field types or `ValueError` if neither
        `escapes_root` nor `broken_target` is `True`.
    """

    path: RelativePath
    target_display: str
    escapes_root: bool
    broken_target: bool

    def __post_init__(self) -> None:
        """Validate symlink audit record invariants."""
        if not isinstance(self.path, RelativePath):
            raise TypeError(f"path must be RelativePath, got {type(self.path).__name__}")
        if not isinstance(self.target_display, str):
            raise TypeError(
                f"target_display must be str, got {type(self.target_display).__name__}"
            )
        if not isinstance(self.escapes_root, bool):
            raise TypeError("escapes_root must be bool")
        if not isinstance(self.broken_target, bool):
            raise TypeError("broken_target must be bool")
        if not (self.escapes_root or self.broken_target):
            raise ValueError("SymlinkIssue must set escapes_root or broken_target to True")


@dataclass(frozen=True)
class SkillSnapshot:
    """Immutable in-memory snapshot of a skill directory for pure validation.

    Attributes:
        folder_name: Exact basename of the skill directory.
        text_files: Mapping from exact-case POSIX relative path to UTF-8 text.
        unreadable_files: Relative paths of files present on disk that could
            not be loaded as bounded UTF-8 text (oversized, binary, invalid
            UTF-8, or I/O error).
        existing_paths: Exact-case POSIX relative paths of existing files.
        existing_dirs: Exact-case POSIX relative paths of existing directories.
        symlink_issues: Recorded escaping or broken symlinks inside the root.
    """

    folder_name: str
    text_files: dict[str, str]
    unreadable_files: tuple[str, ...]
    existing_paths: frozenset[str]
    existing_dirs: frozenset[str]
    symlink_issues: tuple[SymlinkIssue, ...]


@dataclass(frozen=True)
class _FrontmatterScalarMeta:
    """Internal metadata captured from PyYAML events for a top-level scalar."""

    key_line: LineNumber
    value_start_line: LineNumber
    value_end_line: LineNumber
    style: str | None


SKILL_MD_PATH: RelativePath = RelativePath("SKILL.md")


# =============================================================================
# Input Shell
# =============================================================================


def _read_bounded_utf8_text(full_path: str) -> str | None:
    """Read a regular file as UTF-8 text within `TEXT_LIMIT` and binary guards.

    Preconditions:
        `full_path` refers to an existing regular file or valid in-root symlink
        to a regular file.
    Returns:
        Decoded UTF-8 text if the file is a regular file <= `TEXT_LIMIT` bytes,
        contains no NUL byte in its first `BINARY_SNIFF_BYTES` bytes, and
        decodes cleanly as UTF-8; otherwise `None`.
    Effects:
        Performs read-only `stat` and bounded binary read (`<= TEXT_LIMIT + 1`
        bytes) against `full_path`. Never writes to disk.
    Failures:
        Catches `OSError` and `UnicodeDecodeError`, returning `None` so callers
        can record the path in `unreadable_files`.
    """
    try:
        st = os.stat(full_path)
        if not stat.S_ISREG(st.st_mode):
            return None
        if st.st_size > TEXT_LIMIT:
            return None
        with open(full_path, "rb") as handle:
            raw = handle.read(TEXT_LIMIT + 1)
    except OSError:
        return None

    if len(raw) > TEXT_LIMIT:
        return None
    if b"\x00" in raw[:BINARY_SNIFF_BYTES]:
        return None
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        return None


def _inspect_symlink(
    full_path: str,
    rel_posix: str,
    root_real: str,
) -> SymlinkIssue | None:
    """Audit a symlink for root-containment escape or broken target.

    Preconditions:
        `full_path` is a symlink (`os.path.islink(full_path)` is `True`),
        `rel_posix` is its validated POSIX relative path from the skill root,
        and `root_real` is the canonical `os.path.realpath` of the skill root.
    Returns:
        A `SymlinkIssue` when the resolved target escapes `root_real` or does
        not exist; otherwise `None`.
    Effects:
        Performs read-only `readlink`, `realpath`, and `exists` syscalls.
    Failures:
        If `os.readlink` fails with `OSError`, records `<unreadable>` as
        `target_display` and flags `broken_target=True`.
    """
    try:
        raw_target = os.readlink(full_path)
    except OSError:
        return SymlinkIssue(
            path=RelativePath(rel_posix),
            target_display="<unreadable>",
            escapes_root=False,
            broken_target=True,
        )

    resolved_target = os.path.realpath(full_path)
    try:
        common = os.path.commonpath([root_real, resolved_target])
        escapes_root = common != root_real
    except ValueError:
        escapes_root = True

    broken_target = not os.path.exists(full_path)
    if escapes_root or broken_target:
        return SymlinkIssue(
            path=RelativePath(rel_posix),
            target_display=raw_target,
            escapes_root=escapes_root,
            broken_target=broken_target,
        )
    return None


def load_skill_snapshot(skill_dir: Path) -> SkillSnapshot:
    """Load a skill directory into an immutable, bounded `SkillSnapshot`.

    Preconditions:
        `skill_dir` must be a `Path` pointing to an existing readable directory.
    Returns:
        A `SkillSnapshot` containing exact-case file/directory sets, bounded
        UTF-8 text contents, unreadable file markers, and symlink audit issues.
    Effects:
        Strictly read-only traversal using `os.walk(..., followlinks=False)`,
        `os.listdir` for exact-case names, `os.path.realpath` symlink checks,
        and bounded file reads (`TEXT_LIMIT` bytes, NUL sniff in first 8,192
        bytes). Never creates, modifies, or deletes files.
    Failures:
        Raises `FileNotFoundError` if `skill_dir` does not exist,
        `NotADirectoryError` if `skill_dir` is not a directory, or `OSError`
        if the root directory cannot be listed.
    """
    if not isinstance(skill_dir, Path):
        raise TypeError(f"skill_dir must be Path, got {type(skill_dir).__name__}")
    if not skill_dir.exists():
        raise FileNotFoundError(f"Skill directory does not exist: {skill_dir}")
    if not skill_dir.is_dir():
        raise NotADirectoryError(f"Skill path is not a directory: {skill_dir}")

    root_abs = os.path.abspath(str(skill_dir))
    root_real = os.path.realpath(root_abs)
    folder_name = os.path.basename(root_abs)

    # Probe root readability up front so unreadable root directories fail fast.
    os.listdir(root_abs)

    text_files: dict[str, str] = {}
    unreadable_files: list[str] = []
    existing_paths: set[str] = set()
    existing_dirs: set[str] = set()
    symlink_issues: list[SymlinkIssue] = []

    for dirpath, dirnames, _filenames in os.walk(root_abs, followlinks=False):
        dirnames.sort()
        try:
            entries = sorted(os.listdir(dirpath))
        except OSError:
            continue

        if dirpath == root_abs:
            rel_prefix = ""
        else:
            rel_prefix = os.path.relpath(dirpath, root_abs).replace(os.sep, "/")

        for entry_name in entries:
            full_path = os.path.join(dirpath, entry_name)
            rel_posix = f"{rel_prefix}/{entry_name}" if rel_prefix else entry_name

            if os.path.islink(full_path):
                issue = _inspect_symlink(full_path, rel_posix, root_real)
                if issue is not None:
                    symlink_issues.append(issue)
                    continue
                if os.path.isdir(full_path):
                    existing_dirs.add(rel_posix)
                elif os.path.isfile(full_path):
                    existing_paths.add(rel_posix)
                    content = _read_bounded_utf8_text(full_path)
                    if content is None:
                        unreadable_files.append(rel_posix)
                    else:
                        text_files[rel_posix] = content
                continue

            if os.path.isdir(full_path):
                existing_dirs.add(rel_posix)
            elif os.path.isfile(full_path):
                existing_paths.add(rel_posix)
                content = _read_bounded_utf8_text(full_path)
                if content is None:
                    unreadable_files.append(rel_posix)
                else:
                    text_files[rel_posix] = content

    return SkillSnapshot(
        folder_name=folder_name,
        text_files=text_files,
        unreadable_files=tuple(unreadable_files),
        existing_paths=frozenset(existing_paths),
        existing_dirs=frozenset(existing_dirs),
        symlink_issues=tuple(symlink_issues),
    )


# =============================================================================
# Pure Core
# =============================================================================


def _extract_frontmatter_block(content: str) -> tuple[str | None, ErrorFinding | None]:
    """Extract raw YAML text between opening and closing `---` delimiters.

    Preconditions:
        `content` is the decoded UTF-8 string of `SKILL.md`.
    Returns:
        `(yaml_text, None)` when valid opening and closing `---` lines exist;
        otherwise `(None, ErrorFinding(E002, ...))`.
    Effects:
        Pure string processing with no side effects.
    Failures:
        None; malformed delimiters are returned as an `ErrorFinding`.
    """
    lines = content.splitlines()
    if not lines or lines[0].rstrip(" \t") != "---":
        return None, ErrorFinding(
            rule_id=ErrorRuleId.E002,
            path=SKILL_MD_PATH,
            line=LineNumber(1),
            message="SKILL.md must begin with a '---' YAML frontmatter delimiter on line 1.",
        )

    for idx in range(1, len(lines)):
        if lines[idx].rstrip(" \t") == "---":
            return "\n".join(lines[1:idx]), None

    return None, ErrorFinding(
        rule_id=ErrorRuleId.E002,
        path=SKILL_MD_PATH,
        line=LineNumber(1),
        message="SKILL.md YAML frontmatter is missing a closing '---' delimiter.",
    )


def _parse_frontmatter_events(
    yaml_text: str,
) -> tuple[dict[str, LineNumber], dict[str, _FrontmatterScalarMeta], list[ErrorFinding]]:
    """Traverse PyYAML events to collect key lines, scalar styles, and duplicate keys.

    Preconditions:
        `yaml_text` is the raw YAML frontmatter slice starting on `SKILL.md`
        line 2.
    Returns:
        Tuple `(key_lines, scalar_meta, errors)` where `key_lines` maps each
        top-level string key to its first `LineNumber`, `scalar_meta` maps
        top-level keys with scalar values to `_FrontmatterScalarMeta`, and
        `errors` holds any `E002` findings (YAML syntax or duplicate keys).
    Effects:
        Pure in-memory parsing with `yaml.SafeLoader`.
    Failures:
        Catches `yaml.YAMLError` and returns an `E002` `ErrorFinding`.
    """
    key_lines: dict[str, LineNumber] = {}
    scalar_meta: dict[str, _FrontmatterScalarMeta] = {}
    errors: list[ErrorFinding] = []

    depth = 0
    saw_root_node = False
    in_root_mapping = False
    expecting_key = True
    current_key: str | None = None
    current_key_line: LineNumber | None = None

    try:
        for event in yaml.parse(yaml_text, Loader=yaml.SafeLoader):
            if isinstance(
                event,
                (
                    yaml.StreamStartEvent,
                    yaml.StreamEndEvent,
                    yaml.DocumentStartEvent,
                    yaml.DocumentEndEvent,
                ),
            ):
                continue

            if not saw_root_node:
                saw_root_node = True
                if isinstance(event, yaml.MappingStartEvent):
                    depth = 1
                    in_root_mapping = True
                    expecting_key = True
                continue

            if not in_root_mapping:
                continue

            if depth == 1:
                if isinstance(event, yaml.MappingEndEvent):
                    depth = 0
                    in_root_mapping = False
                    continue

                if expecting_key:
                    if isinstance(event, yaml.ScalarEvent):
                        key_name = event.value
                        key_line = LineNumber(
                            event.start_mark.line + FRONTMATTER_FIRST_CONTENT_LINE
                        )
                        if key_name in key_lines:
                            errors.append(
                                ErrorFinding(
                                    rule_id=ErrorRuleId.E002,
                                    path=SKILL_MD_PATH,
                                    line=key_line,
                                    message=f"Duplicate top-level frontmatter key {key_name!r}.",
                                )
                            )
                        else:
                            key_lines[key_name] = key_line
                        current_key = key_name
                        current_key_line = key_line
                        expecting_key = False
                    elif isinstance(event, (yaml.MappingStartEvent, yaml.SequenceStartEvent)):
                        depth += 1
                        current_key = None
                        current_key_line = None
                    elif isinstance(event, yaml.AliasEvent):
                        current_key = None
                        current_key_line = None
                        expecting_key = False
                else:
                    if isinstance(event, yaml.ScalarEvent):
                        if (
                            current_key is not None
                            and current_key_line is not None
                            and current_key not in scalar_meta
                        ):
                            scalar_meta[current_key] = _FrontmatterScalarMeta(
                                key_line=current_key_line,
                                value_start_line=LineNumber(
                                    event.start_mark.line + FRONTMATTER_FIRST_CONTENT_LINE
                                ),
                                value_end_line=LineNumber(
                                    event.end_mark.line + FRONTMATTER_FIRST_CONTENT_LINE
                                ),
                                style=event.style,
                            )
                        current_key = None
                        current_key_line = None
                        expecting_key = True
                    elif isinstance(event, (yaml.MappingStartEvent, yaml.SequenceStartEvent)):
                        depth += 1
                    elif isinstance(event, yaml.AliasEvent):
                        current_key = None
                        current_key_line = None
                        expecting_key = True
            else:
                if isinstance(event, (yaml.MappingStartEvent, yaml.SequenceStartEvent)):
                    depth += 1
                elif isinstance(event, (yaml.MappingEndEvent, yaml.SequenceEndEvent)):
                    depth -= 1
                    if depth == 1:
                        expecting_key = not expecting_key
                        if expecting_key:
                            current_key = None
                            current_key_line = None
    except yaml.YAMLError as exc:
        problem_mark = getattr(exc, "problem_mark", None)
        err_line = (
            LineNumber(problem_mark.line + FRONTMATTER_FIRST_CONTENT_LINE)
            if problem_mark is not None
            else LineNumber(1)
        )
        errors.append(
            ErrorFinding(
                rule_id=ErrorRuleId.E002,
                path=SKILL_MD_PATH,
                line=err_line,
                message=f"Invalid YAML in SKILL.md frontmatter: {exc}",
            )
        )

    return key_lines, scalar_meta, errors


def _validate_name_field(
    data: dict[Any, Any],
    folder_name: str,
    key_lines: dict[str, LineNumber],
) -> ErrorFinding | None:
    """Validate the frontmatter `name` field against Agent Skills spec (`E003`).

    Preconditions:
        `data` is the parsed top-level frontmatter mapping and `folder_name` is
        the skill directory basename.
    Returns:
        An `ErrorFinding(E003, ...)` if `name` is missing, non-string, blank,
        exceeds 64 characters, violates `^[a-z0-9]+(-[a-z0-9]+)*$`, or differs
        from `folder_name`; otherwise `None`.
    Effects:
        Pure validation with no side effects.
    Failures:
        None.
    """
    if "name" not in data:
        return ErrorFinding(
            rule_id=ErrorRuleId.E003,
            path=SKILL_MD_PATH,
            line=LineNumber(1),
            message="Frontmatter is missing required 'name' field.",
        )

    name_line = key_lines.get("name", LineNumber(1))
    name_value = data["name"]
    if not isinstance(name_value, str):
        return ErrorFinding(
            rule_id=ErrorRuleId.E003,
            path=SKILL_MD_PATH,
            line=name_line,
            message=f"Frontmatter 'name' must be a string, got {type(name_value).__name__}.",
        )
    if not name_value.strip():
        return ErrorFinding(
            rule_id=ErrorRuleId.E003,
            path=SKILL_MD_PATH,
            line=name_line,
            message="Frontmatter 'name' must not be empty or whitespace.",
        )
    if len(name_value) > MAX_NAME_LENGTH:
        return ErrorFinding(
            rule_id=ErrorRuleId.E003,
            path=SKILL_MD_PATH,
            line=name_line,
            message=(
                f"Frontmatter 'name' length {len(name_value)} exceeds maximum "
                f"{MAX_NAME_LENGTH} characters."
            ),
        )
    if SKILL_NAME_RE.match(name_value) is None:
        return ErrorFinding(
            rule_id=ErrorRuleId.E003,
            path=SKILL_MD_PATH,
            line=name_line,
            message=(
                f"Frontmatter 'name' {name_value!r} must match "
                "'^[a-z0-9]+(-[a-z0-9]+)*$'."
            ),
        )
    if name_value != folder_name:
        return ErrorFinding(
            rule_id=ErrorRuleId.E003,
            path=SKILL_MD_PATH,
            line=name_line,
            message=(
                f"Frontmatter 'name' {name_value!r} does not match skill "
                f"directory name {folder_name!r}."
            ),
        )
    return None


def _validate_description_field(
    data: dict[Any, Any],
    key_lines: dict[str, LineNumber],
) -> ErrorFinding | None:
    """Validate the frontmatter `description` field against Agent Skills spec (`E004`).

    Preconditions:
        `data` is the parsed top-level frontmatter mapping.
    Returns:
        An `ErrorFinding(E004, ...)` if `description` is missing, non-string,
        blank, or exceeds 1,024 characters; otherwise `None`.
    Effects:
        Pure validation with no side effects.
    Failures:
        None.
    """
    if "description" not in data:
        return ErrorFinding(
            rule_id=ErrorRuleId.E004,
            path=SKILL_MD_PATH,
            line=LineNumber(1),
            message="Frontmatter is missing required 'description' field.",
        )

    desc_line = key_lines.get("description", LineNumber(1))
    desc_value = data["description"]
    if not isinstance(desc_value, str):
        return ErrorFinding(
            rule_id=ErrorRuleId.E004,
            path=SKILL_MD_PATH,
            line=desc_line,
            message=(
                f"Frontmatter 'description' must be a string, got "
                f"{type(desc_value).__name__}."
            ),
        )
    if not desc_value.strip():
        return ErrorFinding(
            rule_id=ErrorRuleId.E004,
            path=SKILL_MD_PATH,
            line=desc_line,
            message="Frontmatter 'description' must not be empty or whitespace.",
        )
    if len(desc_value) > MAX_DESCRIPTION_LENGTH:
        return ErrorFinding(
            rule_id=ErrorRuleId.E004,
            path=SKILL_MD_PATH,
            line=desc_line,
            message=(
                f"Frontmatter 'description' length {len(desc_value)} exceeds maximum "
                f"{MAX_DESCRIPTION_LENGTH} characters."
            ),
        )
    return None


def _check_w003_single_line_fields(
    data: dict[Any, Any],
    scalar_meta: dict[str, _FrontmatterScalarMeta],
) -> list[WarningFinding]:
    """Emit `W003` when `name` or `description` uses block-scalar or multi-line YAML.

    Preconditions:
        `data` is the parsed frontmatter mapping and `scalar_meta` contains
        PyYAML event metadata for top-level scalar fields.
    Returns:
        List of `WarningFinding(W003, ...)` for `name` and/or `description`
        fields that use block scalars (`|`, `>`) or span multiple lines.
    Effects:
        Pure inspection with no side effects.
    Failures:
        None.
    """
    warnings: list[WarningFinding] = []
    for field_name in ("name", "description"):
        meta = scalar_meta.get(field_name)
        if meta is None:
            continue
        parsed_value = data.get(field_name)
        is_block_scalar = meta.style in ("|", ">")
        spans_multiple_lines = (
            meta.value_start_line.value != meta.key_line.value
            or meta.value_end_line.value > meta.value_start_line.value
        )
        contains_newline = isinstance(parsed_value, str) and (
            "\n" in parsed_value or "\r" in parsed_value
        )
        if is_block_scalar or spans_multiple_lines or contains_newline:
            warnings.append(
                WarningFinding(
                    rule_id=WarningRuleId.W003,
                    path=SKILL_MD_PATH,
                    line=meta.key_line,
                    message=(
                        f"Frontmatter '{field_name}' uses a block scalar or multi-line "
                        "YAML value; use a single-line string for compatibility with "
                        "line-based frontmatter readers."
                    ),
                )
            )
    return warnings


def _validate_frontmatter(
    snapshot: SkillSnapshot,
    content: str,
) -> tuple[list[ErrorFinding], list[WarningFinding]]:
    """Run frontmatter rules (`E002`, `E003`, `E004`, `W003`) on `SKILL.md`.

    Preconditions:
        `content` is the UTF-8 text of `SKILL.md` from `snapshot`.
    Returns:
        `(errors, warnings)` discovered in `SKILL.md` YAML frontmatter.
    Effects:
        Pure parsing and validation with no filesystem or I/O side effects.
    Failures:
        None; malformed YAML and spec violations are returned as findings.
    """
    yaml_text, delimiter_error = _extract_frontmatter_block(content)
    if delimiter_error is not None or yaml_text is None:
        return ([delimiter_error] if delimiter_error is not None else []), []

    key_lines, scalar_meta, event_errors = _parse_frontmatter_events(yaml_text)

    try:
        data = yaml.safe_load(yaml_text)
    except yaml.YAMLError as exc:
        if event_errors:
            return event_errors, []
        problem_mark = getattr(exc, "problem_mark", None)
        err_line = (
            LineNumber(problem_mark.line + FRONTMATTER_FIRST_CONTENT_LINE)
            if problem_mark is not None
            else LineNumber(1)
        )
        return (
            [
                ErrorFinding(
                    rule_id=ErrorRuleId.E002,
                    path=SKILL_MD_PATH,
                    line=err_line,
                    message=f"Invalid YAML in SKILL.md frontmatter: {exc}",
                )
            ],
            [],
        )

    errors: list[ErrorFinding] = list(event_errors)
    if not isinstance(data, dict):
        errors.append(
            ErrorFinding(
                rule_id=ErrorRuleId.E002,
                path=SKILL_MD_PATH,
                line=LineNumber(FRONTMATTER_FIRST_CONTENT_LINE),
                message=(
                    "SKILL.md frontmatter root must be a YAML mapping, got "
                    f"{type(data).__name__}."
                ),
            )
        )
        return errors, []

    name_error = _validate_name_field(data, snapshot.folder_name, key_lines)
    if name_error is not None:
        errors.append(name_error)

    desc_error = _validate_description_field(data, key_lines)
    if desc_error is not None:
        errors.append(desc_error)

    warnings = _check_w003_single_line_fields(data, scalar_meta)
    return errors, warnings


@dataclass(frozen=True)
class _ExtractedLink:
    """Internal link target extracted from Markdown or HTML with its 1-based line."""

    raw_target: str
    line: LineNumber


WARNING_RULE_BY_VALUE: dict[str, WarningRuleId] = {
    rule.value: rule for rule in WarningRuleId
}

_MD_PARSER: Any = MarkdownIt("commonmark").enable("table") if MarkdownIt is not None else None


class _HtmlLinkExtractor(HTMLParser):
    """Minimal read-only HTML parser collecting `<a href>` and `<img src>` attributes."""

    def __init__(self, base_line: int) -> None:
        """Initialize extractor anchored at 1-based `base_line` in the source file."""
        super().__init__(convert_charrefs=True)
        self._base_line = base_line
        self.links: list[_ExtractedLink] = []

    def _record_tag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        """Record `href` on `<a>` or `src` on `<img>` tags with 1-based source line."""
        target_attr = "href" if tag == "a" else ("src" if tag == "img" else None)
        if target_attr is None:
            return
        rel_line, _ = self.getpos()
        line_no = max(1, self._base_line + rel_line - 1)
        for attr_name, attr_val in attrs:
            if attr_name == target_attr and attr_val is not None:
                self.links.append(_ExtractedLink(raw_target=attr_val, line=LineNumber(line_no)))

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        """Handle opening HTML tags."""
        self._record_tag(tag.lower(), attrs)

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        """Handle self-closing HTML tags."""
        self._record_tag(tag.lower(), attrs)


def _find_frontmatter_end_index(lines: list[str]) -> int | None:
    """Return 0-based line index of closing `---` frontmatter delimiter, or `None`.

    Preconditions:
        `lines` is the list of lines from a Markdown file.
    Returns:
        The 0-based index of the closing `---` line if line 0 is `---` and a
        matching closing `---` exists; otherwise `None`.
    Effects:
        Pure inspection with no side effects.
    Failures:
        None.
    """
    if not lines or lines[0].rstrip(" \t") != "---":
        return None
    for idx in range(1, len(lines)):
        if lines[idx].rstrip(" \t") == "---":
            return idx
    return None


def parse_suppressions(lines: list[str]) -> dict[int, list[tuple[WarningRuleId, str]]]:
    """Parse line-level warning suppression comments into effective 1-based target lines.

    Syntax:
        `<!-- validate-skill: ignore <W001..W005> reason="<non-empty explanation>" -->`

    Placement semantics:
        - Inline comments (lines containing other non-comment content) apply ONLY
          to their own 1-based line number.
        - Standalone comment lines (optionally prefixed with YAML `#`) apply to
          the immediately following line (`line + 1`) and also to `line` itself
          for file-level or body-start warnings anchored on that line.
        - Suppressions targeting error rules (`E001`–`E007`), unknown rule IDs,
          or empty/whitespace `reason` values are ignored.

    Preconditions:
        `lines` is a list of text lines from a single file.
    Returns:
        Mapping from 1-based target line number to ordered list of
        `(WarningRuleId, reason)` pairs.
    Effects:
        Pure string parsing with no side effects.
    Failures:
        None.
    """
    suppressions: dict[int, list[tuple[WarningRuleId, str]]] = {}
    for idx, raw_line in enumerate(lines):
        matches = list(SUPPRESSION_RE.finditer(raw_line))
        if not matches:
            continue

        valid_entries: list[tuple[WarningRuleId, str]] = []
        for match in matches:
            rule_id = WARNING_RULE_BY_VALUE.get(match.group("rule"))
            reason = match.group("reason").strip()
            if rule_id is not None and reason:
                valid_entries.append((rule_id, reason))

        if not valid_entries:
            continue

        remainder = SUPPRESSION_RE.sub("", raw_line).strip()
        is_standalone = remainder == "" or (
            remainder.startswith("#") and remainder.lstrip("#").strip() == ""
        )
        line_no = idx + 1
        target_lines = (line_no, line_no + 1) if is_standalone else (line_no,)
        for target_line in target_lines:
            suppressions.setdefault(target_line, []).extend(valid_entries)

    return suppressions


def scan_secrets_in_text(path: RelativePath, text: str) -> list[ErrorFinding]:
    """Scan UTF-8 text line by line for high-entropy secret patterns (`E007`).

    Security invariant:
        Matched secret tokens or substrings are NEVER included in any returned
        `ErrorFinding.message`. Only fixed pattern labels are emitted.

    Preconditions:
        `path` must be a `RelativePath` and `text` a `str`.
    Returns:
        List of `ErrorFinding(E007, ...)` for every detected non-placeholder
        secret token or PEM private key header.
    Effects:
        Pure in-memory regex scanning with no side effects.
    Failures:
        Raises `TypeError` if `path` is not `RelativePath` or `text` is not `str`.
    """
    if not isinstance(path, RelativePath):
        raise TypeError(f"path must be RelativePath, got {type(path).__name__}")
    if not isinstance(text, str):
        raise TypeError(f"text must be str, got {type(text).__name__}")

    findings: list[ErrorFinding] = []
    for line_no, line in enumerate(text.splitlines(), start=1):
        for label, pattern, check_entropy in SECRET_PATTERNS:
            for match in pattern.finditer(line):
                if check_entropy:
                    body = match.group("body")
                    distinct_alnum = {ch for ch in body.lower() if ch.isalnum()}
                    if len(distinct_alnum) < MIN_SECRET_DISTINCT_CHARS:
                        continue
                findings.append(
                    ErrorFinding(
                        rule_id=ErrorRuleId.E007,
                        path=path,
                        line=LineNumber(line_no),
                        message=(
                            f"Potential {label} detected; remove credentials and secret "
                            "material from skill files."
                        ),
                    )
                )
    return findings


def _extract_html_links(html_snippet: str, base_line: int) -> list[_ExtractedLink]:
    """Extract `<a href>` and `<img src>` targets from an HTML snippet."""
    parser = _HtmlLinkExtractor(base_line=base_line)
    parser.feed(html_snippet)
    parser.close()
    return parser.links


def _extract_markdown_refs(
    content: str,
    fm_end_idx: int | None,
) -> tuple[list[_ExtractedLink], list[str]]:
    """Extract Markdown/HTML link targets and inline code spans outside code blocks.

    Preconditions:
        `content` is UTF-8 Markdown text; `fm_end_idx` is the 0-based closing
        `---` line index when `SKILL.md` frontmatter should be blanked prior to
        CommonMark parsing.
    Returns:
        `(links, backtick_spans)` where `links` contains Markdown inline links,
        images, reference definitions, and HTML `<a href>`/`<img src>` entries
        with 1-based line numbers, and `backtick_spans` contains inline code
        span payloads for `W001`/`W002` reachability checks only.
    Effects:
        Pure in-memory CommonMark parsing with `markdown-it-py`.
    Failures:
        None.
    """
    raw_lines = content.splitlines()
    if fm_end_idx is not None:
        masked_lines = ["" if idx <= fm_end_idx else line for idx, line in enumerate(raw_lines)]
        parse_text = "\n".join(masked_lines)
    else:
        parse_text = content

    env: dict[str, Any] = {}
    tokens = _MD_PARSER.parse(parse_text, env)

    links: list[_ExtractedLink] = []
    backtick_spans: list[str] = []

    for token in tokens:
        if token.type == "html_block":
            base_line = (token.map[0] + 1) if token.map else 1
            links.extend(_extract_html_links(token.content, base_line=base_line))
        elif token.type == "inline" and token.children:
            cur_line = (token.map[0] + 1) if token.map else 1
            for child in token.children:
                if child.type in ("softbreak", "hardbreak"):
                    cur_line += 1
                elif child.type == "link_open":
                    href = child.attrs.get("href")
                    if isinstance(href, str):
                        links.append(
                            _ExtractedLink(raw_target=href, line=LineNumber(max(1, cur_line)))
                        )
                elif child.type == "image":
                    src = child.attrs.get("src")
                    if isinstance(src, str):
                        links.append(
                            _ExtractedLink(raw_target=src, line=LineNumber(max(1, cur_line)))
                        )
                elif child.type == "html_inline":
                    links.extend(
                        _extract_html_links(child.content, base_line=max(1, cur_line))
                    )
                    if "\n" in child.content:
                        cur_line += child.content.count("\n")
                elif child.type == "code_inline":
                    backtick_spans.append(child.content)
                    if "\n" in child.content:
                        cur_line += child.content.count("\n")

    references = env.get("references")
    if isinstance(references, dict):
        for ref_info in references.values():
            if not isinstance(ref_info, dict):
                continue
            href = ref_info.get("href")
            ref_map = ref_info.get("map")
            if isinstance(href, str):
                ref_line = (ref_map[0] + 1) if (isinstance(ref_map, list) and ref_map) else 1
                links.append(
                    _ExtractedLink(raw_target=href, line=LineNumber(max(1, ref_line)))
                )

    return links, backtick_spans


def _normalize_relative_target(
    src_rel_path: str,
    path_part: str,
) -> tuple[str | None, bool]:
    """Resolve a relative POSIX path against `src_rel_path` without filesystem I/O.

    Preconditions:
        `src_rel_path` is a normalized POSIX path inside the skill root and
        `path_part` is a non-empty relative path (not starting with `/`).
    Returns:
        `(normalized_path, escaped_root)`: when `escaped_root` is `True`,
        `normalized_path` is `None`; otherwise `normalized_path` is `""` for
        the skill root itself or a normalized POSIX relative path.
    Effects:
        Pure path segment normalization.
    Failures:
        None.
    """
    stack = src_rel_path.split("/")[:-1]
    for seg in path_part.split("/"):
        if seg in ("", "."):
            continue
        if seg == "..":
            if not stack:
                return None, True
            stack.pop()
        else:
            stack.append(seg)
    return "/".join(stack), False


def _is_angle_bracket_placeholder(raw_line: str, raw_target: str, unquoted: str) -> bool:
    """Detect single-token CommonMark angle-bracket placeholders like `[text](<path>)`.

    Paths containing directory separators or file extensions (for example
    `<references/missing.md>`) are not placeholders and must be validated by `E005`.
    """
    candidates = {raw_target, unquoted}
    for cand in candidates:
        if ANGLE_PLACEHOLDER_TOKEN_RE.fullmatch(cand) is None:
            continue
        if f"(<{cand}>)" in raw_line or f": <{cand}>" in raw_line:
            return True
    return False


def _validate_links_and_collect_targets(
    src_rel_path: str,
    content: str,
    snapshot: SkillSnapshot,
    fm_end_idx: int | None,
) -> tuple[list[ErrorFinding], set[str]]:
    """Evaluate `E005` and `E006` on a Markdown file and collect reachable targets.

    Preconditions:
        `src_rel_path` is an exact-case POSIX relative path present in
        `snapshot.text_files`.
    Returns:
        `(errors, resolved_targets)` where `errors` contains `E005` and `E006`
        findings and `resolved_targets` contains existing normalized file and
        explicit subdirectory targets reachable via links or inline backticks.
    Effects:
        Pure evaluation against `snapshot.existing_paths` and
        `snapshot.existing_dirs` (exact case-sensitive string membership).
    Failures:
        None.
    """
    src_path = RelativePath(src_rel_path)
    raw_lines = content.splitlines()
    extracted_links, backtick_spans = _extract_markdown_refs(content, fm_end_idx=fm_end_idx)

    errors: list[ErrorFinding] = []
    seen_errors: set[tuple[ErrorRuleId, int, str]] = set()
    resolved_targets: set[str] = set()

    for link in extracted_links:
        target = link.raw_target.strip()
        if not target or target.startswith("#"):
            continue
        if URI_SCHEME_RE.match(target):
            continue

        unquoted = unquote(target)
        if any(ch in PLACEHOLDER_CHARS for ch in unquoted):
            continue

        path_part = unquoted.split("#", 1)[0].split("?", 1)[0].strip()
        if not path_part:
            continue

        raw_line = raw_lines[link.line.value - 1] if 1 <= link.line.value <= len(raw_lines) else ""

        if path_part.startswith("/"):
            key = (ErrorRuleId.E006, link.line.value, path_part)
            if key not in seen_errors:
                seen_errors.add(key)
                errors.append(
                    ErrorFinding(
                        rule_id=ErrorRuleId.E006,
                        path=src_path,
                        line=link.line,
                        message=(
                            f"Absolute path link {path_part!r} violates skill self-containment; "
                            "use a relative path inside the skill directory."
                        ),
                    )
                )
            continue

        norm, escaped = _normalize_relative_target(src_rel_path, path_part)
        if escaped or norm is None:
            key = (ErrorRuleId.E006, link.line.value, path_part)
            if key not in seen_errors:
                seen_errors.add(key)
                errors.append(
                    ErrorFinding(
                        rule_id=ErrorRuleId.E006,
                        path=src_path,
                        line=link.line,
                        message=(
                            f"Relative link {path_part!r} escapes the skill root directory."
                        ),
                    )
                )
            continue

        is_dir_hint = path_part.endswith("/")
        exists = (
            norm == ""
            or (norm in snapshot.existing_dirs if is_dir_hint else (
                norm in snapshot.existing_paths or norm in snapshot.existing_dirs
            ))
        )
        if exists:
            if norm:
                resolved_targets.add(norm)
            continue

        if _is_angle_bracket_placeholder(raw_line, target, unquoted):
            continue

        key = (ErrorRuleId.E005, link.line.value, path_part)
        if key not in seen_errors:
            seen_errors.add(key)
            errors.append(
                ErrorFinding(
                    rule_id=ErrorRuleId.E005,
                    path=src_path,
                    line=link.line,
                    message=(
                        f"Broken relative link {path_part!r} (resolved to {norm!r}) does not "
                        "match any existing file or directory (case-sensitive)."
                    ),
                )
            )

    # Inline backtick spans count toward W001/W002 reachability ONLY (never E005/E006).
    for span in backtick_spans:
        candidate = span.strip()
        if not candidate or any(ch.isspace() for ch in candidate):
            continue
        if candidate.startswith(("#", "/")) or URI_SCHEME_RE.match(candidate):
            continue
        if any(ch in PLACEHOLDER_CHARS for ch in candidate):
            continue
        path_part = candidate.split("#", 1)[0].split("?", 1)[0].strip()
        if not path_part:
            continue
        segments = [seg for seg in path_part.split("/") if seg]
        if not segments or all(seg in (".", "..") for seg in segments):
            continue
        norm, escaped = _normalize_relative_target(src_rel_path, path_part)
        if escaped or not norm:
            continue
        if norm in snapshot.existing_paths or norm in snapshot.existing_dirs:
            resolved_targets.add(norm)

    return errors, resolved_targets


def _validate_symlink_issues(snapshot: SkillSnapshot) -> list[ErrorFinding]:
    """Convert recorded `SkillSnapshot.symlink_issues` into `E006` findings."""
    findings: list[ErrorFinding] = []
    for issue in snapshot.symlink_issues:
        reasons: list[str] = []
        if issue.escapes_root:
            reasons.append("escapes the skill root directory")
        if issue.broken_target:
            reasons.append("points to a nonexistent target")
        reason_text = " and ".join(reasons)
        findings.append(
            ErrorFinding(
                rule_id=ErrorRuleId.E006,
                path=issue.path,
                line=None,
                message=(
                    f"Symlink {issue.path.value!r} (-> {issue.target_display!r}) "
                    f"{reason_text}."
                ),
            )
        )
    return findings


def _expand_targets_to_files(
    targets: set[str],
    existing_paths: frozenset[str],
    existing_dirs: frozenset[str],
) -> set[str]:
    """Expand resolved file and explicit subdirectory targets into concrete file paths."""
    expanded: set[str] = set()
    for target in targets:
        if not target:
            continue
        if target in existing_paths:
            expanded.add(target)
        elif target in existing_dirs:
            prefix = f"{target}/"
            expanded.update(p for p in existing_paths if p.startswith(prefix))
    return expanded


def _check_w001_w002_reference_graph(
    snapshot: SkillSnapshot,
    targets_by_file: dict[str, set[str]],
) -> list[WarningFinding]:
    """Evaluate `W001` (2-hop) and `W002` (orphan) strictly over `references/**/*.md`.

    Preconditions:
        `targets_by_file` maps each Markdown file path in `snapshot.text_files`
        to its resolved existing file/dir targets (from links and backticks).
    Returns:
        Sorted list of `WarningFinding` items for `W001` and `W002`.
    Effects:
        Pure graph traversal with no side effects.
    Failures:
        None.
    """
    reference_files = sorted(
        p for p in snapshot.existing_paths if p.startswith("references/") and p.endswith(".md")
    )
    if not reference_files:
        return []

    expanded_edges: dict[str, set[str]] = {
        src: _expand_targets_to_files(targets, snapshot.existing_paths, snapshot.existing_dirs)
        for src, targets in targets_by_file.items()
    }

    direct_from_skill = expanded_edges.get("SKILL.md", set())

    reachable_from_skill: set[str] = set()
    queue: deque[str] = deque(["SKILL.md"])
    visited: set[str] = {"SKILL.md"}
    while queue:
        current = queue.popleft()
        for nxt in expanded_edges.get(current, ()):
            reachable_from_skill.add(nxt)
            if nxt not in visited:
                visited.add(nxt)
                queue.append(nxt)

    linked_from_other_refs: set[str] = set()
    for src, dsts in expanded_edges.items():
        if src == "SKILL.md":
            continue
        for dst in dsts:
            if dst != src:
                linked_from_other_refs.add(dst)

    warnings: list[WarningFinding] = []
    for ref in reference_files:
        if ref in direct_from_skill:
            continue
        if ref in reachable_from_skill or ref in linked_from_other_refs:
            warnings.append(
                WarningFinding(
                    rule_id=WarningRuleId.W001,
                    path=RelativePath(ref),
                    line=None,
                    message=(
                        f"Reference {ref!r} is only reachable in 2+ hops via another "
                        "file; link it directly from SKILL.md for 1-hop progressive disclosure."
                    ),
                )
            )
        else:
            warnings.append(
                WarningFinding(
                    rule_id=WarningRuleId.W002,
                    path=RelativePath(ref),
                    line=None,
                    message=(
                        f"Orphan reference {ref!r} is unreachable from SKILL.md and other "
                        "references; link it from SKILL.md or remove it."
                    ),
                )
            )

    return warnings


def _is_excluded_w004_heading(title: str) -> bool:
    """Return `True` if a heading title starts an excluded Prerequisites/Environment/전제 section."""
    normalized = title.strip().rstrip(":").strip().lower()
    if EXCLUDED_SECTION_EN_RE.match(normalized):
        return True
    if normalized == "전제" or normalized.startswith(("전제 ", "전제:", "전제(", "전제조건")):
        return True
    return False


def _detect_w004_on_line(line: str) -> str | None:
    """Return a concise description of the first host-coupled token/path on `line`, or `None`."""
    cleaned = SUPPRESSION_RE.sub("", line)

    for match in INLINE_CODE_SPAN_RE.finditer(cleaned):
        span_body = match.group(2).strip()
        if span_body in HOST_TOOL_NAMES:
            return f"inline code host tool `{span_body}`"

    phrase_match = HOST_TOOL_PHRASE_RE.search(cleaned)
    if phrase_match is not None:
        return f"host tool phrase '{phrase_match.group(1)} tool'"

    for label, pattern in HOST_UNIQUE_AND_PATH_PATTERNS:
        if pattern.search(cleaned) is not None:
            return label

    return None


def _check_w004_portability(
    rel_path: str,
    content: str,
    fm_end_idx: int | None,
) -> list[WarningFinding]:
    """Check a Markdown file for hardcoded host tool names and paths (`W004`).

    Preconditions:
        `rel_path` is a POSIX relative path to a Markdown file in the snapshot.
    Returns:
        List of `WarningFinding(W004, ...)` for offending lines outside H2/H3
        `Prerequisites`, `Environment`, and `전제` sections.
    Effects:
        Pure line-by-line inspection with heading and fence tracking.
    Failures:
        None.
    """
    path = RelativePath(rel_path)
    warnings: list[WarningFinding] = []
    excluded_level: int | None = None
    active_fence_char: str | None = None
    active_fence_len: int = 0

    for idx, line in enumerate(content.splitlines()):
        line_no = idx + 1
        in_frontmatter = fm_end_idx is not None and idx <= fm_end_idx

        if not in_frontmatter:
            fence_match = FENCE_RE.match(line)
            if fence_match is not None:
                marker = fence_match.group(1)
                if active_fence_char is None:
                    active_fence_char = marker[0]
                    active_fence_len = len(marker)
                elif (
                    marker[0] == active_fence_char
                    and len(marker) >= active_fence_len
                    and line[fence_match.end() :].strip() == ""
                ):
                    active_fence_char = None
                    active_fence_len = 0
            elif active_fence_char is None:
                heading_match = ATX_HEADING_RE.match(line)
                if heading_match is not None:
                    level = len(heading_match.group(1))
                    title = heading_match.group(2)
                    if excluded_level is not None and level <= excluded_level:
                        excluded_level = None
                    if excluded_level is None and level in (2, 3) and _is_excluded_w004_heading(
                        title
                    ):
                        excluded_level = level
                        continue

        if excluded_level is not None:
            continue

        hit = _detect_w004_on_line(line)
        if hit is not None:
            warnings.append(
                WarningFinding(
                    rule_id=WarningRuleId.W004,
                    path=path,
                    line=LineNumber(line_no),
                    message=(
                        f"Host-specific reference ({hit}) reduces cross-agent portability; "
                        "describe the action generically or move host setup under a "
                        "Prerequisites/Environment section."
                    ),
                )
            )

    return warnings


def _check_w005_body_length(
    skill_md_text: str,
    fm_end_idx: int | None,
) -> WarningFinding | None:
    """Emit `W005` when `SKILL.md` body exceeds 300 lines or 3,000 words.

    Preconditions:
        `skill_md_text` is the decoded text of `SKILL.md`, and `fm_end_idx` is
        the 0-based closing `---` index if frontmatter is present.
    Returns:
        A `WarningFinding(W005, ...)` explicitly framed as a progressive-
        disclosure review cue rather than a hard pass/fail threshold, or `None`.
    Effects:
        Pure counting with no side effects.
    Failures:
        None.
    """
    all_lines = skill_md_text.splitlines()
    if fm_end_idx is not None:
        body_lines = all_lines[fm_end_idx + 1 :]
        body_start_line = min(len(all_lines), fm_end_idx + 2) if all_lines else 1
    else:
        body_lines = all_lines
        body_start_line = 1

    line_count = len(body_lines)
    word_count = len("\n".join(body_lines).split())
    if line_count > W005_MAX_LINES or word_count > W005_MAX_WORDS:
        return WarningFinding(
            rule_id=WarningRuleId.W005,
            path=SKILL_MD_PATH,
            line=LineNumber(max(1, body_start_line)),
            message=(
                f"SKILL.md body has {line_count} lines and {word_count} words "
                f"(exceeds {W005_MAX_LINES} lines or {W005_MAX_WORDS:,} words); "
                "this is a progressive-disclosure review cue, not a hard pass/fail threshold."
            ),
        )
    return None


def _candidate_suppression_lines(
    warning: WarningFinding,
    file_text: str,
) -> list[int]:
    """Return ordered 1-based line numbers where a suppression may apply to `warning`."""
    if warning.line is None:
        return [1]

    candidates = [warning.line.value]
    if warning.rule_id == WarningRuleId.W005:
        lines = file_text.splitlines()
        start_idx = max(0, warning.line.value - 1)
        for idx in range(start_idx, len(lines)):
            if lines[idx].strip():
                first_non_blank = idx + 1
                if first_non_blank not in candidates:
                    candidates.append(first_non_blank)
                break
        if 1 not in candidates:
            candidates.append(1)
    return candidates


def _apply_suppressions(
    warnings: list[WarningFinding],
    text_files: dict[str, str],
) -> tuple[list[WarningFinding], list[SuppressedFinding]]:
    """Partition warnings into active `WarningFinding` and `SuppressedFinding` lists.

    Preconditions:
        `warnings` contains only `WarningFinding` instances (`W001`–`W005`).
    Returns:
        `(active_warnings, suppressed_findings)` preserving input order.
    Effects:
        Pure filtering with no side effects.
    Failures:
        None.
    """
    suppressions_by_file: dict[str, dict[int, list[tuple[WarningRuleId, str]]]] = {
        rel_path: parse_suppressions(content.splitlines())
        for rel_path, content in text_files.items()
    }

    active: list[WarningFinding] = []
    suppressed: list[SuppressedFinding] = []

    for warning in warnings:
        file_text = text_files.get(warning.path.value, "")
        file_suppressions = suppressions_by_file.get(warning.path.value, {})
        matched_reason: str | None = None
        matched_line: int | None = None

        for cand_line in _candidate_suppression_lines(warning, file_text):
            for rule_id, reason in file_suppressions.get(cand_line, ()):
                if rule_id == warning.rule_id:
                    matched_reason = reason
                    matched_line = cand_line
                    break
            if matched_reason is not None:
                break

        if matched_reason is not None and matched_line is not None:
            suppressed.append(
                SuppressedFinding(
                    rule_id=warning.rule_id,
                    path=warning.path,
                    line=warning.line if warning.line is not None else LineNumber(matched_line),
                    reason=matched_reason,
                )
            )
        else:
            active.append(warning)

    return active, suppressed


def validate_snapshot(snapshot: SkillSnapshot) -> ValidationReport:
    """Validate an immutable `SkillSnapshot` using all pure core rules (`E001`–`E007`, `W001`–`W005`).

    Preconditions:
        `snapshot` must be a `SkillSnapshot` instance.
    Returns:
        A `ValidationReport` containing immutable tuples of `ErrorFinding`,
        `WarningFinding`, and `SuppressedFinding` items.
    Effects:
        Strictly pure; performs zero filesystem, network, or stream I/O.
    Failures:
        Raises `TypeError` if `snapshot` is not a `SkillSnapshot`.
    """
    if not isinstance(snapshot, SkillSnapshot):
        raise TypeError(f"snapshot must be SkillSnapshot, got {type(snapshot).__name__}")
    if _MISSING_DEPENDENCY is not None:
        raise RuntimeError(f"Missing required dependency: {_MISSING_DEPENDENCY}")

    errors: list[ErrorFinding] = []
    raw_warnings: list[WarningFinding] = []

    skill_md_text = snapshot.text_files.get("SKILL.md")
    skill_fm_end_idx: int | None = None

    if skill_md_text is None:
        if "SKILL.md" in snapshot.unreadable_files:
            msg = (
                "SKILL.md is unreadable as UTF-8 text (binary, invalid UTF-8, "
                "exceeds 2 MiB limit, or I/O error)."
            )
        else:
            msg = "SKILL.md is missing from the skill root directory."
        errors.append(
            ErrorFinding(
                rule_id=ErrorRuleId.E001,
                path=SKILL_MD_PATH,
                line=None,
                message=msg,
            )
        )
    else:
        skill_fm_end_idx = _find_frontmatter_end_index(skill_md_text.splitlines())
        fm_errors, fm_warnings = _validate_frontmatter(snapshot, skill_md_text)
        errors.extend(fm_errors)
        raw_warnings.extend(fm_warnings)

        w005_warning = _check_w005_body_length(skill_md_text, fm_end_idx=skill_fm_end_idx)
        if w005_warning is not None:
            raw_warnings.append(w005_warning)

    errors.extend(_validate_symlink_issues(snapshot))

    targets_by_file: dict[str, set[str]] = {}
    for rel_path in sorted(snapshot.text_files.keys()):
        content = snapshot.text_files[rel_path]
        errors.extend(scan_secrets_in_text(RelativePath(rel_path), content))

        if rel_path.lower().endswith(".md"):
            fm_end = skill_fm_end_idx if rel_path == "SKILL.md" else None
            link_errors, resolved_targets = _validate_links_and_collect_targets(
                rel_path,
                content,
                snapshot,
                fm_end_idx=fm_end,
            )
            errors.extend(link_errors)
            targets_by_file[rel_path] = resolved_targets
            raw_warnings.extend(_check_w004_portability(rel_path, content, fm_end_idx=fm_end))

    if skill_md_text is not None:
        raw_warnings.extend(_check_w001_w002_reference_graph(snapshot, targets_by_file))

    active_warnings, suppressed_findings = _apply_suppressions(raw_warnings, snapshot.text_files)
    return ValidationReport(
        errors=tuple(errors),
        warnings=tuple(active_warnings),
        suppressed=tuple(suppressed_findings),
    )


# =============================================================================
# Output Shell & CLI
# =============================================================================


def _format_location(path: RelativePath, line: LineNumber | None) -> str:
    """Format a finding location as `path:line` or `path` when `line` is `None`."""
    if line is None:
        return path.value
    return f"{path.value}:{line.value}"


def render_text(report: ValidationReport, skill_dir: str) -> str:
    """Render a `ValidationReport` in deterministic human-readable text format.

    Preconditions:
        `report` must be a `ValidationReport` and `skill_dir` a `str`.
    Returns:
        Multi-line string containing `ERROR [E...] ...` lines, `WARN [W...] ...`
        lines, and a final summary line `errors=X warnings=Y suppressed=Z`.
    Effects:
        Pure formatting with no I/O side effects.
    Failures:
        Raises `TypeError` on invalid argument types.
    """
    if not isinstance(report, ValidationReport):
        raise TypeError(f"report must be ValidationReport, got {type(report).__name__}")
    if not isinstance(skill_dir, str):
        raise TypeError(f"skill_dir must be str, got {type(skill_dir).__name__}")

    lines: list[str] = []
    for err in report.errors:
        loc = _format_location(err.path, err.line)
        lines.append(f"ERROR [{err.rule_id.value}] {loc}: {err.message}")
    for warn in report.warnings:
        loc = _format_location(warn.path, warn.line)
        lines.append(f"WARN [{warn.rule_id.value}] {loc}: {warn.message}")
    lines.append(
        f"errors={len(report.errors)} "
        f"warnings={len(report.warnings)} "
        f"suppressed={len(report.suppressed)}"
    )
    return "\n".join(lines)


def render_json(report: ValidationReport, skill_dir: str) -> str:
    """Render a `ValidationReport` as a schema-versioned JSON string (`schema_version: 1`).

    Preconditions:
        `report` must be a `ValidationReport` and `skill_dir` a `str`.
    Returns:
        Pretty-printed JSON string with keys `schema_version`, `skill_dir`,
        `errors`, `warnings`, and `suppressed`.
    Effects:
        Pure serialization with no I/O side effects.
    Failures:
        Raises `TypeError` on invalid argument types.
    """
    if not isinstance(report, ValidationReport):
        raise TypeError(f"report must be ValidationReport, got {type(report).__name__}")
    if not isinstance(skill_dir, str):
        raise TypeError(f"skill_dir must be str, got {type(skill_dir).__name__}")

    payload = {
        "schema_version": SCHEMA_VERSION,
        "skill_dir": skill_dir,
        "errors": [
            {
                "rule_id": err.rule_id.value,
                "path": err.path.value,
                "line": err.line.value if err.line is not None else None,
                "message": err.message,
            }
            for err in report.errors
        ],
        "warnings": [
            {
                "rule_id": warn.rule_id.value,
                "path": warn.path.value,
                "line": warn.line.value if warn.line is not None else None,
                "message": warn.message,
            }
            for warn in report.warnings
        ],
        "suppressed": [
            {
                "rule_id": sup.rule_id.value,
                "path": sup.path.value,
                "line": sup.line.value,
                "reason": sup.reason,
            }
            for sup in report.suppressed
        ],
    }
    return json.dumps(payload, indent=2, ensure_ascii=False)


def compute_exit_code(report: ValidationReport, fail_on_warn: bool) -> int:
    """Compute CLI exit code (`0` or `1`) from a `ValidationReport` and warning policy.

    Preconditions:
        `report` must be a `ValidationReport` and `fail_on_warn` a `bool`.
    Returns:
        `1` when `report.errors` is non-empty or when `fail_on_warn` is `True`
        and `report.warnings` is non-empty; otherwise `0`.
    Effects:
        Pure computation with no side effects.
    Failures:
        Raises `TypeError` on invalid argument types.
    """
    if not isinstance(report, ValidationReport):
        raise TypeError(f"report must be ValidationReport, got {type(report).__name__}")
    if not isinstance(fail_on_warn, bool):
        raise TypeError(f"fail_on_warn must be bool, got {type(fail_on_warn).__name__}")

    if report.errors:
        return 1
    if fail_on_warn and report.warnings:
        return 1
    return 0


def _build_arg_parser() -> argparse.ArgumentParser:
    """Construct the argument parser for the `validate_skill.py` CLI surface."""
    parser = argparse.ArgumentParser(
        prog="validate_skill.py",
        description="Static structural validator for standalone Agent Skills directories.",
    )
    parser.add_argument(
        "--format",
        choices=("text", "json"),
        default="text",
        help="Output format written to stdout (default: text).",
    )
    parser.add_argument(
        "--fail-on-warn",
        action="store_true",
        default=False,
        help="Exit with code 1 when one or more active warnings are reported.",
    )
    parser.add_argument(
        "skill_dir",
        help="Path to the skill directory to validate.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """Run the `validate_skill.py` CLI and return process exit code (`0`, `1`, or `2`).

    Preconditions:
        `argv` is either `None` (reads `sys.argv[1:]`) or a list of CLI argument
        strings.
    Returns:
        `0` on pass, `1` on structural error (or warning with `--fail-on-warn`),
        `2` on missing dependencies, invalid CLI arguments, missing/non-directory
        `<skill_dir>`, or unrecoverable I/O error.
    Effects:
        Reads `<skill_dir>` strictly read-only. Writes validation output only to
        `sys.stdout` and tool/argument/path errors only to `sys.stderr`.
    Failures:
        Never raises `OSError` or `SystemExit`; converts operational errors into
        stderr diagnostics with exit code `2`.
    """
    if _MISSING_DEPENDENCY is not None:
        print(
            f"Missing required dependency ({_MISSING_DEPENDENCY}). "
            "Run with `uv run scripts/validate_skill.py <skill_dir>` or install "
            "`pip install 'pyyaml>=6.0' 'markdown-it-py>=3.0'`.",
            file=sys.stderr,
        )
        return 2

    parser = _build_arg_parser()
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        return exc.code if isinstance(exc.code, int) else 2

    raw_skill_dir: str = args.skill_dir
    if not raw_skill_dir or not raw_skill_dir.strip():
        print("ERROR: <skill_dir> must be a non-empty directory path.", file=sys.stderr)
        return 2

    try:
        snapshot = load_skill_snapshot(Path(raw_skill_dir))
    except OSError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    report = validate_snapshot(snapshot)
    output = (
        render_json(report, raw_skill_dir)
        if args.format == "json"
        else render_text(report, raw_skill_dir)
    )
    print(output)
    return compute_exit_code(report, fail_on_warn=args.fail_on_warn)


if __name__ == "__main__":
    sys.exit(main())
