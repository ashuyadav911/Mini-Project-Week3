#!/usr/bin/env python3
import json
import os
import sys
from collections import Counter
from datetime import datetime, timezone


def read_jsonl(path):
    if not os.path.exists(path):
        return []
    entries = []
    with open(path) as f:
        for line in f:
            line = line.strip()
            if line:
                try:
                    entries.append(json.loads(line))
                except json.JSONDecodeError:
                    pass
    return entries


def main():
    raw = sys.stdin.read().strip()
    data = json.loads(raw) if raw else {}
    session_id = data.get("session_id", "unknown")
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    # Session-specific: filter prompts by session_id
    all_prompts = read_jsonl(".claude/audit/prompts.jsonl")
    session_prompts = [e["prompt"] for e in all_prompts if e.get("session_id") == session_id]

    # Cumulative: audit.jsonl has no session_id, report all
    audit_entries = read_jsonl(".claude/audit/audit.jsonl")
    tool_counts = Counter(e.get("tool_name", "unknown") for e in audit_entries)
    files_touched = sorted({
        e["tool_input"]["file_path"]
        for e in audit_entries
        if isinstance(e.get("tool_input"), dict) and e["tool_input"].get("file_path")
    })

    report = {
        "generated_at": timestamp,
        "session_id": session_id,
        "this_session": {
            "prompts_submitted": len(session_prompts),
            "prompts": session_prompts,
        },
        "cumulative_audit": {
            "note": "audit.jsonl is not session-scoped; these totals span all sessions",
            "total_tool_calls": sum(tool_counts.values()),
            "tools_breakdown": dict(tool_counts.most_common()),
            "files_touched": files_touched,
        },
    }

    os.makedirs(".claude/audit/sessions", exist_ok=True)
    safe_ts = timestamp.replace(":", "")
    report_path = f".claude/audit/sessions/report_{session_id}_{safe_ts}.json"
    with open(report_path, "w") as f:
        json.dump(report, f, indent=2)

    # Print path so it appears in the Claude Code transcript
    print(f"Session report written → {report_path}")


if __name__ == "__main__":
    main()
