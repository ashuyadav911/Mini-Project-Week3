#!/usr/bin/env bash
INPUT=$(cat)
TIMESTAMP=$(date -u +"%Y-%m-%dT%H:%M:%SZ")
mkdir -p .claude/audit
echo "$INPUT" | jq -c --arg ts "$TIMESTAMP" \
  '{timestamp: $ts, session_id: .session_id, prompt: .prompt}' \
  >> .claude/audit/prompts.jsonl
