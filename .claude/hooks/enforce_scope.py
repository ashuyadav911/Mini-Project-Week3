#!/usr/bin/env python3
"""
PreToolUse hook: enforce file-edit scope.

Allowed directories and file patterns are configured in .claude/scope.json.
Any Write, Edit, or NotebookEdit that targets a path outside the declared
scope is blocked before it reaches the filesystem.

Resolution order:
  1. Path outside project root           → always block
  2. Path matches a blocked_pattern      → always block (overrides allowed_dirs)
  3. Relative path matches allowed_files → allow
  4. Path is under an allowed_dirs entry → allow
  5. Anything else                       → block

Exit codes (Claude Code hook protocol):
  0  — allow
  2  — block; message shown directly to the user
"""

from __future__ import annotations

import fnmatch
import json
import sys
from pathlib import Path


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _project_root() -> Path:
    """
    Walk up from this script's location until we find the directory that
    contains .claude/settings.json — that is the project root.
    Falls back to cwd() if not found (e.g., during tests).
    """
    here = Path(__file__).resolve()
    for parent in here.parents:
        if (parent / ".claude" / "settings.json").exists():
            return parent
    return Path.cwd()


def _load_scope(project_root: Path) -> dict | None:
    """Return parsed scope.json, or None if the file doesn't exist."""
    scope_file = project_root / ".claude" / "scope.json"
    if not scope_file.exists():
        return None
    with scope_file.open() as fh:
        return json.load(fh)


def _matches_any(name: str, rel_path: str, patterns: list[str]) -> str | None:
    """
    Return the first matching pattern from `patterns`, or None.
    Patterns are matched against both the filename (basename) and the
    full relative path string.
    """
    for pat in patterns:
        if fnmatch.fnmatch(name, pat) or fnmatch.fnmatch(rel_path, pat):
            return pat
    return None


def check_path(file_path: str, scope: dict, project_root: Path) -> tuple[bool, str]:
    """
    Return (allowed: bool, reason: str).
    `reason` is empty when allowed=True.
    """
    # Resolve to an absolute, normalised path (handles .., symlinks, etc.)
    try:
        resolved = (project_root / file_path).resolve()
    except (ValueError, OSError) as exc:
        return False, f"Cannot resolve path '{file_path}': {exc}"

    # ── 1. Must be inside the project root ──────────────────────────────────
    try:
        rel_path = resolved.relative_to(project_root)
    except ValueError:
        return (
            False,
            f"Path '{resolved}' is outside the project root ({project_root}).",
        )

    rel_str = str(rel_path)       # e.g. "conduit/settings.py"
    name    = resolved.name       # e.g. "settings.py"

    # ── 2. blocked_patterns override everything ──────────────────────────────
    blocked_pat = _matches_any(name, rel_str, scope.get("blocked_patterns", []))
    if blocked_pat:
        return (
            False,
            f"'{rel_str}' matches the blocked pattern '{blocked_pat}'.\n"
            "Blocked files cannot be written regardless of allowed dirs.",
        )

    # ── 3. Explicit allowed files (relative path or glob) ───────────────────
    for af in scope.get("allowed_files", []):
        if rel_str == af or fnmatch.fnmatch(rel_str, af):
            return True, ""

    # ── 4. Allowed directories ───────────────────────────────────────────────
    for ad in scope.get("allowed_dirs", []):
        allowed_abs = (project_root / ad).resolve()
        try:
            resolved.relative_to(allowed_abs)
            return True, ""
        except ValueError:
            continue

    # ── 5. Outside scope ─────────────────────────────────────────────────────
    allowed_summary = scope.get("allowed_dirs", []) + scope.get("allowed_files", [])
    return (
        False,
        f"'{rel_str}' is outside the allowed scope.\n\n"
        f"Allowed dirs  : {', '.join(scope.get('allowed_dirs', [])) or '(none)'}\n"
        f"Allowed files : {', '.join(scope.get('allowed_files', [])) or '(none)'}\n\n"
        "To extend scope, edit .claude/scope.json.",
    )


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> None:
    try:
        payload = json.load(sys.stdin)
    except json.JSONDecodeError:
        sys.exit(0)

    tool_name  = payload.get("tool_name", "")
    tool_input = payload.get("tool_input", {})

    # Derive file path based on tool
    if tool_name in ("Write", "Edit"):
        file_path = tool_input.get("file_path", "")
    elif tool_name == "NotebookEdit":
        file_path = tool_input.get("notebook_path", "")
    else:
        sys.exit(0)

    if not file_path:
        sys.exit(0)

    project_root = _project_root()
    scope = _load_scope(project_root)

    if scope is None:
        # No scope.json → hook is a no-op (opt-in behaviour)
        sys.exit(0)

    allowed, reason = check_path(file_path, scope, project_root)
    if allowed:
        sys.exit(0)

    lines = [
        "BLOCKED: Edit is outside the allowed file scope.",
        "",
        f"File    : {file_path}",
        f"Reason  : {reason}",
        "",
        "If this path should be editable, add it to .claude/scope.json:",
        '  • A directory  →  "allowed_dirs": ["your/dir"]',
        '  • A single file →  "allowed_files": ["path/to/file.py"]',
    ]
    print("\n".join(lines))
    sys.exit(2)


if __name__ == "__main__":
    main()
