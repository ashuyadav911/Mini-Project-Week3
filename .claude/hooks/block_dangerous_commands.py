#!/usr/bin/env python3
"""
PreToolUse hook: block dangerous bash commands before they execute.

Exit codes (Claude Code hook protocol):
  0  — allow the command through
  1  — block; reason is shown to Claude as a tool error
  2  — block; reason is shown directly to the user
"""

import json
import re
import sys

# ---------------------------------------------------------------------------
# Danger patterns
# Each entry: (regex_pattern, human_readable_reason)
# Patterns are matched case-insensitively against the full command string.
# ---------------------------------------------------------------------------
DANGEROUS_PATTERNS = [
    # Recursive / forced deletion
    # Both alternatives are anchored to \brm\b so they don't fire on unrelated flags (e.g. --force-with-lease)
    (r'\brm\b.*(-[a-zA-Z]*[rR][a-zA-Z]*[fF]|-[a-zA-Z]*[fF][a-zA-Z]*[rR])', "recursive force-delete (rm -rf / rm -fr)"),
    (r'\brm\b.*--force.*--recursive|\brm\b.*--recursive.*--force', "recursive force-delete (rm --force --recursive)"),

    # Disk / filesystem destruction
    (r'\bmkfs\b', "filesystem format (mkfs)"),
    (r'\bdd\b.+of=/dev/', "raw disk write (dd of=/dev/...)"),
    (r'>\s*/dev/s[db]', "direct disk overwrite (> /dev/sd*)"),
    (r'\bshred\b', "secure file wipe (shred)"),
    (r'\bwipefs\b', "wipe filesystem signatures (wipefs)"),

    # SQL destructive DDL/DML (any casing)
    (r'\bDROP\s+(TABLE|DATABASE|SCHEMA|INDEX)\b', "destructive SQL DDL (DROP TABLE/DATABASE/SCHEMA/INDEX)"),
    (r'\bTRUNCATE\s+TABLE\b', "destructive SQL DML (TRUNCATE TABLE)"),
    (r'\bDELETE\s+FROM\b(?!.*\bWHERE\b)', "unbounded DELETE FROM without WHERE clause"),

    # Dangerous git operations
    (r'\bgit\b.*push.*(-f\b|--force(?!-with-lease))', "force-push (git push --force)"),
    (r'\bgit\b.*reset\b.*--hard', "destructive reset (git reset --hard)"),
    (r'\bgit\b.*clean\b.*-[a-zA-Z]*f', "force-clean working tree (git clean -f)"),
    (r'\bgit\b.*branch\b.*-[a-zA-Z]*D', "force-delete branch (git branch -D)"),
    (r'\bgit\b.*rebase\b.*--root', "rebase from root commit (git rebase --root)"),

    # chmod / chown misuse
    (r'\bchmod\b.*(777|a\+rwx)', "world-writable permissions (chmod 777 / a+rwx)"),
    (r'\bchown\b.*-[a-zA-Z]*R.*root', "recursive chown to root"),

    # Fork bomb
    (r':\(\)\s*\{.*:\|:.*\}', "fork bomb"),

    # Pipe to shell (arbitrary remote code execution)
    (r'curl\b.+\|\s*(bash|sh|zsh|python|ruby|perl)\b', "curl pipe to shell (remote code execution)"),
    (r'wget\b.+\|\s*(bash|sh|zsh|python|ruby|perl)\b', "wget pipe to shell (remote code execution)"),

    # Credential / secret exposure
    (r'\benv\b.*AWS_SECRET|AWS_SECRET.*\benv\b', "AWS secret key in command"),
    (r'--password\s+\S+', "plaintext password on command line"),
]

# ---------------------------------------------------------------------------

def load_input() -> dict:
    try:
        return json.load(sys.stdin)
    except json.JSONDecodeError:
        return {}


def check_command(command: str) -> list[str]:
    """Return list of reasons the command is dangerous (empty = safe)."""
    reasons = []
    for pattern, reason in DANGEROUS_PATTERNS:
        if re.search(pattern, command, re.IGNORECASE):
            reasons.append(reason)
    return reasons


def main():
    payload = load_input()

    # Only inspect Bash tool calls
    if payload.get("tool_name") != "Bash":
        sys.exit(0)

    command = payload.get("tool_input", {}).get("command", "")
    if not command:
        sys.exit(0)

    reasons = check_command(command)
    if not reasons:
        sys.exit(0)

    # Build a clear, actionable block message
    lines = [
        "BLOCKED: Dangerous command detected.",
        "",
        f"Command: {command[:200]}{'...' if len(command) > 200 else ''}",
        "",
        "Matched rule(s):",
    ]
    for r in reasons:
        lines.append(f"  • {r}")
    lines += [
        "",
        "If this command is intentional, run it manually in your terminal.",
    ]

    print("\n".join(lines))   # stdout → shown to user (exit 2 protocol)
    sys.exit(2)


if __name__ == "__main__":
    main()
