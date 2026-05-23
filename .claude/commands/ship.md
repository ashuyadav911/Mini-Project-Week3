You are running the full **ship pipeline** for this Flask RealWorld (Conduit) repository. The pipeline runs four sequential phases. A blocking failure in any phase stops the pipeline — do not skip ahead.

Print a status header before each phase:
```
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
PHASE <N>/4 — <PHASE NAME>
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
```

---

## Pre-flight checks

Run these first. Stop immediately if any fail.

```bash
git branch --show-current
```
- Current branch is `master` → **STOP**: "You are on master. Create a feature branch (`git checkout -b <branch-name>`) and re-run /ship."

```bash
git diff --cached --name-only
```
- Nothing staged → **STOP**: "Nothing is staged. Run `git add <files>` and re-run /ship."

```bash
gh auth status 2>&1
```
- Not authenticated → **STOP**: "GitHub CLI is not authenticated. Run `gh auth login` and re-run /ship."

Print: "✓ Pre-flight passed. Starting pipeline on branch `<branch-name>`." then proceed.

---

## PHASE 1/4 — Review

Read the full contents of `.claude/commands/review.md` and execute every instruction in it exactly as written.

After the review completes, apply this gate:
- **CLAUDE.md Violations or Security Issues found** → **STOP**: "Pipeline blocked at Phase 1. Fix the violations above and re-run /ship."
- **Warnings only** → print "✓ Phase 1 passed (warnings noted)." Save the warnings text — it will be included in the PR body.
- **No findings** → print "✓ Phase 1 passed — no violations found." and continue.

---

## PHASE 2/4 — Test Generation

Read the full contents of `.claude/commands/test-gen.md` and execute every instruction in it exactly as written.

After test-gen completes, apply this gate:
- **Pre-existing tests failing** (failures in tests you did not write) → **STOP**: "Pipeline blocked at Phase 2. Pre-existing test failures detected — fix them and re-run /ship."
- **All tests pass** (skipped generated tests are acceptable) → print "✓ Phase 2 passed." and continue.

Save the following for the PR in Phase 4:
- Names of test files modified and number of tests added
- The full pytest-cov coverage table output
- Any tests that were skipped (with their skip reasons)

---

## PHASE 3/4 — Commit

Read the full contents of `.claude/commands/commit.md` and execute every instruction in it exactly as written.

After the commit step, apply this gate:
- **User replied "no"** → **STOP**: "Pipeline aborted by user at commit step."
- **Pre-commit hook rejected the commit** → **STOP**: "Pipeline blocked at Phase 3. Fix the hook failure above and re-run /ship."
- **Commit succeeded** → print "✓ Phase 3 passed — `<hash> <subject>`." Save the commit subject line for use as the PR title in Phase 4. Then continue.

---

## PHASE 4/4 — Pull Request

### Push
```bash
git push -u origin HEAD 2>&1
```
If the push fails → **STOP**: show the error. Do not force-push.

### Build the PR body

Assemble the body from data collected in Phases 1–3:

```markdown
## Summary
<3–5 bullet points from the diff — what changed and why, written for a reviewer>

## Test Plan
<one checkbox line per test added in Phase 2, e.g.:>
- [x] `test_create_article_happy_path` — valid payload returns 201 with article envelope
- [x] `test_create_article_no_auth` — missing token returns 422

## Coverage
<paste the per-file coverage lines from Phase 2's pytest-cov output>

## Review Notes
<Phase 1 warnings, if any — omit this section entirely if Phase 1 was clean>
<Phase 2 skipped tests, if any>

---
🤖 Generated with [Claude Code](https://claude.ai/code)
```

### Create the PR
```bash
gh pr create --base master --title "<commit subject from Phase 3>" --body "$(cat <<'PR_BODY'
<full body from above>
PR_BODY
)"
```

Print the PR URL.

---

## Final summary

```
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
SHIP COMPLETE
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
✓ Phase 1 — Review:   <passed clean / passed with N warnings>
✓ Phase 2 — Tests:    <N tests added across M files; all passing>
✓ Phase 3 — Commit:   <hash> <subject>
✓ Phase 4 — PR:       <PR URL>
```
