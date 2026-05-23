#!/usr/bin/env bash
INPUT=$(cat)
TIMESTAMP=$(date -u +"%Y-%m-%dT%H:%M:%SZ")
mkdir -p .claude/audit
echo "$INPUT" | jq -c --arg ts "$TIMESTAMP" \
  '{timestamp: $ts, tool_name: .tool_name, tool_input: .tool_input, tool_response: .tool_response}' \
  >> .claude/audit/audit.jsonl
