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

Preconditions:
    Requires Python >= 3.10 and PyYAML >= 6.0 (declared via PEP 723 metadata).
Effects:
    Importing this module performs no filesystem writes. If required runtime
    dependencies are absent, prints installation guidance to stderr and exits
    with code 2.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import os
from pathlib import Path
import re
import stat
import sys
from typing import Any

try:
    import yaml
except ImportError as exc:
    print(
        f"Missing required dependency ({exc.name}). "
        "Run with `uv run scripts/validate_skill.py <skill_dir>` or install "
        "`pip install 'pyyaml>=6.0' 'markdown-it-py>=3.0'`.",
        file=sys.stderr,
    )
    raise SystemExit(2) from exc


TEXT_LIMIT: int = 2 * 1024 * 1024
BINARY_SNIFF_BYTES: int = 8192
MAX_NAME_LENGTH: int = 64
MAX_DESCRIPTION_LENGTH: int = 1024
SKILL_NAME_RE: re.Pattern[str] = re.compile(r"\A[a-z0-9]+(-[a-z0-9]+)*\Z")
FRONTMATTER_FIRST_CONTENT_LINE: int = 2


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


def validate_snapshot(snapshot: SkillSnapshot) -> ValidationReport:
    """Validate an immutable `SkillSnapshot` using pure core rules.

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

    skill_md_text = snapshot.text_files.get("SKILL.md")
    if skill_md_text is None:
        if "SKILL.md" in snapshot.unreadable_files:
            msg = (
                "SKILL.md is unreadable as UTF-8 text (binary, invalid UTF-8, "
                "exceeds 2 MiB limit, or I/O error)."
            )
        else:
            msg = "SKILL.md is missing from the skill root directory."
        return ValidationReport(
            errors=(
                ErrorFinding(
                    rule_id=ErrorRuleId.E001,
                    path=SKILL_MD_PATH,
                    line=None,
                    message=msg,
                ),
            ),
            warnings=(),
            suppressed=(),
        )

    errors, warnings = _validate_frontmatter(snapshot, skill_md_text)
    return ValidationReport(
        errors=tuple(errors),
        warnings=tuple(warnings),
        suppressed=(),
    )
