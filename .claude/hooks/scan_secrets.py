#!/usr/bin/env python3
"""
PreToolUse hook: scan file writes and edits for leaked secrets.

Intercepts Write and Edit tool calls and blocks them if the content
being written contains API keys, tokens, passwords, or private keys.

Exit codes (Claude Code hook protocol):
  0  — clean, allow the write
  2  — secret detected; message shown directly to the user
"""

import json
import re
import sys

# ---------------------------------------------------------------------------
# Secret patterns
# Each entry: (display_name, compiled_regex, severity)
# ---------------------------------------------------------------------------

# Patterns that indicate a value is a safe placeholder, not a real secret
_SAFE_INDICATORS = re.compile(
    r"""
    \b(?:your[-_]?|example[-_]?|placeholder|dummy|fake|sample|test[-_]?)
    | <[A-Z_]+>                   # <SECRET_HERE>
    | \$\{[^}]+\}                 # ${ENV_VAR}
    | %%[^%]+%%                   # %%TEMPLATE_VAR%%
    | \bxxx+\b                    # xxx / xxxx
    | (?:replace|insert|add|put|enter)[-_\s](?:your|here|key|token|secret)
    | os\.environ | os\.getenv | process\.env | ENV\[
    | (?:CONDUIT_SECRET|SECRET_KEY|DATABASE_URL)  # known config var names in this repo
    """,
    re.IGNORECASE | re.VERBOSE,
)

_PATTERNS: list[tuple[str, re.Pattern, str]] = [
    # ── Cloud providers ──────────────────────────────────────────────────────
    ("AWS Access Key ID",
     re.compile(r'\bAKIA[0-9A-Z]{16}\b'),
     "HIGH"),

    ("AWS Secret Access Key",
     re.compile(r'(?i)(?:aws[_\-\s]?secret|aws[_\-\s]?access[_\-\s]?key)\s*[=:]\s*["\']?[0-9a-zA-Z/+]{40}["\']?'),
     "HIGH"),

    ("GCP API Key",
     re.compile(r'\bAIza[0-9A-Za-z\-_]{35}\b'),
     "HIGH"),

    ("Azure Storage Account Key",
     re.compile(r'AccountKey=[a-zA-Z0-9+/]{88}=='),
     "HIGH"),

    # ── VCS / CI tokens ──────────────────────────────────────────────────────
    ("GitHub Personal Access Token (classic)",
     re.compile(r'\bghp_[a-zA-Z0-9]{36}\b'),
     "HIGH"),

    ("GitHub OAuth / App Token",
     re.compile(r'\bgho_[a-zA-Z0-9]{36}\b|\bghs_[a-zA-Z0-9]{36}\b|\bghu_[a-zA-Z0-9]{36}\b'),
     "HIGH"),

    ("GitHub Fine-grained PAT",
     re.compile(r'\bgithub_pat_[a-zA-Z0-9_]{82}\b'),
     "HIGH"),

    ("GitLab Personal Access Token",
     re.compile(r'\bglpat-[a-zA-Z0-9\-_]{20}\b'),
     "HIGH"),

    # ── Payment ──────────────────────────────────────────────────────────────
    ("Stripe Live Secret Key",
     re.compile(r'\bsk_live_[0-9a-zA-Z]{24,}\b'),
     "HIGH"),

    ("Stripe Live Publishable Key",
     re.compile(r'\bpk_live_[0-9a-zA-Z]{24,}\b'),
     "MEDIUM"),

    # ── Communications ───────────────────────────────────────────────────────
    ("Slack Bot Token",
     re.compile(r'\bxoxb-[0-9]{10,}-[0-9]{10,}-[a-zA-Z0-9]{24}\b'),
     "HIGH"),

    ("Slack User Token",
     re.compile(r'\bxoxp-[0-9]+-[0-9]+-[0-9]+-[a-zA-Z0-9]+\b'),
     "HIGH"),

    ("Slack Incoming Webhook URL",
     re.compile(r'https://hooks\.slack\.com/services/T[A-Z0-9]+/B[A-Z0-9]+/[a-zA-Z0-9]+'),
     "HIGH"),

    ("Twilio Auth Token",
     re.compile(r'(?i)twilio.{0,30}["\'][0-9a-fA-F]{32}["\']'),
     "HIGH"),

    ("SendGrid API Key",
     re.compile(r'\bSG\.[a-zA-Z0-9\-_]{22}\.[a-zA-Z0-9\-_]{43,}\b'),
     "HIGH"),

    # ── Private keys ─────────────────────────────────────────────────────────
    ("PEM Private Key Block",
     re.compile(r'-----BEGIN (?:RSA |EC |DSA |OPENSSH )?PRIVATE KEY-----'),
     "HIGH"),

    ("PGP Private Key Block",
     re.compile(r'-----BEGIN PGP PRIVATE KEY BLOCK-----'),
     "HIGH"),

    # ── Generic high-signal assignment patterns ───────────────────────────────
    # \b\w* lets these match compound names like GITHUB_TOKEN, APP_SECRET, etc.
    # Requires an assignment operator and a quoted value to avoid false positives.
    ("Generic Secret Assignment",
     re.compile(r'(?i)\b\w*(?:secret|api_secret|client_secret|app_secret)\s*[=:]\s*["\'][a-zA-Z0-9_\-/+@!]{16,}["\']'),
     "MEDIUM"),

    ("Generic API Key Assignment",
     re.compile(r'(?i)\b\w*(?:api_key|apikey|access_key|api[-_]key)\s*[=:]\s*["\'][a-zA-Z0-9_\-/+]{16,}["\']'),
     "MEDIUM"),

    ("Generic Token Assignment",
     re.compile(r'(?i)\b\w*(?:token|auth_token|access_token|bearer_token|refresh_token)\s*[=:]\s*["\'][a-zA-Z0-9_\-/+.]{20,}["\']'),
     "MEDIUM"),

    ("Hardcoded Password",
     re.compile(r'(?i)\b\w*password\s*[=:]\s*["\'][^"\']{8,}["\']'),
     "MEDIUM"),
]

# ---------------------------------------------------------------------------


def _is_safe_line(line: str) -> bool:
    """Return True if the line looks like a placeholder/env-var reference."""
    return bool(_SAFE_INDICATORS.search(line))


def scan(text: str) -> list[dict]:
    """Scan text for secret patterns; return one finding dict per match."""
    findings = []
    for line_no, line in enumerate(text.splitlines(), 1):
        if _is_safe_line(line):
            continue
        for name, pattern, severity in _PATTERNS:
            for m in pattern.finditer(line):
                findings.append({
                    "name": name,
                    "severity": severity,
                    "line_no": line_no,
                    "snippet": line.strip()[:120],
                    "matched": m.group()[:60],
                })
    return findings


def _redact(s: str, keep: int = 4) -> str:
    """Show only the first `keep` characters of a matched secret."""
    return s[:keep] + "*" * min(len(s) - keep, 12) if len(s) > keep else "****"


def main() -> None:
    try:
        payload = json.load(sys.stdin)
    except json.JSONDecodeError:
        sys.exit(0)

    tool_name = payload.get("tool_name", "")
    tool_input = payload.get("tool_input", {})

    if tool_name == "Write":
        file_path = tool_input.get("file_path", "")
        scan_text = tool_input.get("content", "")
    elif tool_name == "Edit":
        file_path = tool_input.get("file_path", "")
        # Scan only what is being *added*, not what is being removed
        scan_text = tool_input.get("new_string", "")
    else:
        sys.exit(0)

    if not scan_text.strip():
        sys.exit(0)

    findings = scan(scan_text)
    if not findings:
        sys.exit(0)

    # Deduplicate: same pattern + line_no counts once
    seen: set[tuple] = set()
    unique: list[dict] = []
    for f in findings:
        key = (f["name"], f["line_no"])
        if key not in seen:
            seen.add(key)
            unique.append(f)

    lines = [
        "BLOCKED: Potential secret detected before writing to disk.",
        "",
        f"File : {file_path}",
        f"Hits : {len(unique)}",
        "",
    ]

    for f in unique:
        lines.append(f"  [{f['severity']}] {f['name']}  (line {f['line_no']})")
        lines.append(f"         snippet : {f['snippet']}")
        lines.append(f"         matched : {_redact(f['matched'])}")
        lines.append("")

    lines += [
        "How to fix:",
        "  • Store real credentials in .env (already in .gitignore)",
        "  • Reference them with os.environ.get('VAR_NAME') in code",
        "  • Use an obviously-fake placeholder if this is test data",
        "    e.g.  api_key = 'test-key-xxx'  or  password = 'fake-pw'",
        "  • If the match is a false positive, make the value clearly",
        "    a placeholder so the hook knows to skip it.",
    ]

    print("\n".join(lines))
    sys.exit(2)


if __name__ == "__main__":
    main()
