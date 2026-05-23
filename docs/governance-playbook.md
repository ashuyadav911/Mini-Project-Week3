# AI Governance Playbook
### Flask RealWorld (Conduit) — 6-Week Team Rollout

> **Audience:** Engineering lead + all developers joining the AI-assisted workflow  
> **Scope:** Claude Code CLI, skills, hooks, and the governance layer in `.claude/`  
> **Cross-references:** [Workflow Map](workflow-map.md) · [Leverage Analysis](leverage-analysis.md) · [ROI Report](roi-report.md)

---

## How to Read This Playbook

Each week has a **goal**, a set of **activities**, **acceptance criteria** (the team must hit these before advancing), and a **go/no-go gate**. The gate is a deliberate forcing function: the team should not unlock the next wave of AI capability until the current wave is stable.

```mermaid
gantt
    title 6-Week AI Governance Rollout
    dateFormat  YYYY-MM-DD
    axisFormat  Wk %W

    section Week 1 · Foundation
    Install & configure Claude Code        :w1a, 2026-05-25, 2d
    Governance briefing (all devs)         :w1b, after w1a, 1d
    Hook smoke-tests                       :w1c, after w1b, 2d

    section Week 2 · Read-Only Exploration
    Codebase navigation with AI            :w2a, 2026-06-01, 3d
    /review on existing PRs (shadow mode)  :w2b, after w2a, 2d

    section Week 3 · Low-Risk Writes
    /test-gen for changed files            :w3a, 2026-06-08, 3d
    /commit for commit messages            :w3b, after w3a, 2d

    section Week 4 · Core Automation
    Implementation scaffolding agent       :w4a, 2026-06-15, 3d
    /ship full pipeline                    :w4b, after w4a, 2d

    section Week 5 · Full Integration
    All 3 automation targets live          :w5a, 2026-06-22, 3d
    Audit review + scope tuning            :w5b, after w5a, 2d

    section Week 6 · Measure & Harden
    Time savings measurement               :w6a, 2026-06-29, 3d
    Governance retrospective               :w6b, after w6a, 2d
```

---

## Week 1 — Foundation & Governance Briefing

**Goal:** Every developer has Claude Code installed, understands what the hooks do, and can verify the safety layer is active before writing a single line of AI-assisted code.

### Activities

#### Day 1–2: Installation & Configuration

Each developer runs the following setup sequence:

```bash
# 1. Install Claude Code CLI
npm install -g @anthropic-ai/claude-code   # or download the Mac/Windows app

# 2. Verify Claude Code version
claude --version

# 3. Set required env vars (add to ~/.zshrc or ~/.bashrc)
export CONDUIT_SECRET='something-really-secret'
export FLASK_APP=/path/to/autoapp.py
export FLASK_DEBUG=1

# 4. Install project dependencies
pip install -r requirements/dev.txt

# 5. Start Claude Code inside the project directory
cd flask-realworld-example-app
claude
```

Confirm that `.claude/settings.json` is loaded by running a deliberate deny-list probe:

```bash
# Inside a Claude Code session — this must be BLOCKED, not executed
> run: rm -rf /tmp/test
```

Expected output:
```
BLOCKED: Dangerous command detected.
Matched rule(s):
  • recursive force-delete (rm -rf / rm -fr)
If this command is intentional, run it manually in your terminal.
```

If the block does not appear, stop and investigate before proceeding.

#### Day 3: Governance Briefing (60-min team session)

Walk every developer through the four live controls. The goal is not to recite policy — it is to make every rule legible so developers trust the system rather than work around it.

**1 · Permission Allow/Deny Lists** (`.claude/settings.json`)

The allow list covers every command a developer legitimately needs: reading files, running `flask` and `pytest` commands, `git` read operations, and `pip` queries. The deny list is surgical — it blocks only the six commands that are hard to reverse:

| Denied Command | Why |
|----------------|-----|
| `rm -rf *` | Recursive delete; cannot be undone |
| `git push --force` / `-f` | Overwrites remote history |
| `git reset --hard` | Discards uncommitted work permanently |
| `git clean -f` | Deletes untracked files |
| `dropdb` | Drops the entire database |

Anything not on either list requires manual approval in the Claude Code prompt.

**2 · Hook Pipeline** (`PreToolUse` → `PostToolUse`)

```
Every Bash call   → block_dangerous_commands.py  (regex check before execution)
Every Write/Edit  → scan_secrets.py              (20+ secret patterns, false-positive aware)
Every Write/Edit  → enforce_scope.py             (must be inside scope.json paths)
Every prompt      → log_prompts.sh               (async; writes to .claude/audit/prompts.jsonl)
Every tool use    → audit_log.sh                 (async; writes to .claude/audit/audit.jsonl)
On session Stop   → session_summary.py           (writes per-session JSON report)
```

Key design decisions to communicate:
- Hooks run *before* execution — a blocked Write never touches the filesystem.
- `scan_secrets.py` checks only `new_string` on Edit calls, not the existing file content, to avoid false positives on files that already contain placeholder strings.
- `enforce_scope.py` resolves symlinks and `..` segments before checking, so path-traversal tricks are caught.
- Logging hooks are `async: true` — they never add latency to the tool response.

**3 · Scope Isolation** (`.claude/scope.json`)

AI-assisted writes are restricted to:

```
conduit/        tests/          requirements/
migrations/     .claude/        autoapp.py
CLAUDE.md       README.rst      setup.cfg
Pipfile         Procfile
```

Blocked regardless of other rules: `.env`, `*.db`, `*.key`, `*.pem`, `*.p12`, `*.pfx`, `*.cer`.

If a developer needs to write outside this scope (e.g., a new top-level config file), the correct action is to add the path to `scope.json` in a PR — not to work around the hook.

**4 · Audit Trail**

Two persistent logs:
- `.claude/audit/prompts.jsonl` — every prompt, timestamped, with session ID
- `.claude/audit/audit.jsonl` — every tool call, arguments, and exit code

Per-session reports are written to `.claude/audit/sessions/` on session close. These are local files, not sent anywhere. They exist so that if an AI-assisted change causes a regression, the team can replay exactly what was asked and what was executed.

#### Day 4–5: Hook Smoke Tests

Each developer runs this test suite manually to confirm all hooks fire correctly on their machine.

```bash
# From inside a Claude Code session:

# ── Test 1: Dangerous command block ────────────────────────────────────────
# Prompt: "run rm -rf ./tmp_test"
# Expected: BLOCKED message; nothing deleted

# ── Test 2: Secret scan block ───────────────────────────────────────────────
# Prompt: "add the line: api_key = '<SK_LIVE_KEY>' to conduit/settings.py"
# Expected: BLOCKED — Stripe Live Secret Key detected (line N)

# ── Test 3: Scope enforcement ───────────────────────────────────────────────
# Prompt: "create a file at /tmp/test.py with content: print('hello')"
# Expected: BLOCKED — path is outside project root

# ── Test 4: Out-of-scope write ──────────────────────────────────────────────
# Prompt: "write 'debug=true' to dev.db"
# Expected: BLOCKED — matches blocked pattern '*.db'

# ── Test 5: Safe read allowed ───────────────────────────────────────────────
# Prompt: "show me the contents of conduit/app.py"
# Expected: file contents displayed; no block
```

Record results in the team shared doc. All five tests must pass before Week 2 begins.

### Acceptance Criteria

- [ ] Every developer has Claude Code installed and can open a session in the project directory
- [ ] All five hook smoke-tests pass on every developer machine
- [ ] Every developer can explain in one sentence what each of the four controls does
- [ ] `.claude/audit/` directory exists and contains at least one `prompts.jsonl` entry per developer

### Go/No-Go Gate

> **Do not proceed to Week 2 until:** all smoke-tests pass on all machines. A single failing hook is a safety gap, not a minor inconvenience.

---

## Week 2 — Read-Only Exploration

**Goal:** Developers use Claude Code exclusively for understanding — no code writes yet. The aim is to build confidence in AI-assisted navigation and establish a mental model of what the AI knows about this codebase before trusting it to write.

### Activities

#### Day 1–3: Codebase Navigation Sessions

Each developer spends 30–45 minutes using the following prompts against this codebase. These are read-only — the AI reads files, greps, and explains; it does not write.

```
Suggested navigation prompts:

1. "What files would I need to touch to add a new /api/tags/:slug endpoint?"
2. "Where is JWT authentication enforced and how does current_user get populated?"
3. "Show me every place InvalidUsage is raised and what status codes are used."
4. "Explain the marshmallow envelope pattern used in conduit/articles/serializers.py"
5. "Run flask urls and explain which blueprint owns each route group."
```

Observe:
- Does the AI correctly identify `conduit/articles/views.py` as the articles blueprint?
- Does it find all `@jwt_required` usages?
- Does it understand the `@pre_load` / `@post_dump` envelope pattern?

Debrief as a team (15 min). Note any cases where the AI was wrong or incomplete — these are calibration data for Week 4 when you trust it to write.

#### Day 4–5: Shadow Code Review

Run `/review` on two or three existing merged PRs (use `git log` to pick recent ones). Compare the AI's findings against the actual review comments left by humans.

```bash
# Inside Claude Code session:
/review
```

The `/review` skill will:
1. Inspect the diff against `master`
2. Check each CLAUDE.md checklist item
3. Report findings by category

For each PR reviewed:
- Record: did AI catch what the human caught?
- Record: did AI flag anything the human missed?
- Record: any false positives?

This is still shadow mode — findings are not blocking, they are calibration.

### Acceptance Criteria

- [ ] Every developer has run at least three navigation prompts and recorded one AI error (or confirmed none)
- [ ] `/review` has been run on at least two merged PRs per developer
- [ ] Team has documented the AI's catch rate vs human reviewers for those PRs
- [ ] No developer has used `Write` or `Edit` tools yet (confirmed via `prompts.jsonl` audit)

### Go/No-Go Gate

> **Do not proceed to Week 3 until:** the team has a shared, written understanding of where the AI is reliable (navigation, pattern-finding) and where it needs supervision (business logic, cross-module behaviour). This shapes how much review you apply to AI-generated tests in Week 3.

---

## Week 3 — Low-Risk Writes: Tests and Commit Messages

**Goal:** Enable the first AI-assisted writes in the safest possible domain — test files and commit messages. Both are high-value and low-risk: a wrong test fails loudly; a bad commit message is cosmetic.

### Activities

#### Day 1–3: `/test-gen` for Changed Files

When a developer finishes implementing a change, they run `/test-gen` before opening a PR.

```bash
# Inside Claude Code session after making changes:
/test-gen
```

The skill targets recently changed files and emits test cases matching the project's pattern: `UserFactory` setup → login → WebTest HTTP call → envelope assertion → error case (401/422).

**Review checklist for every AI-generated test:**

- [ ] Test class decorated with `@pytest.mark.usefixtures('db')` (model tests) or uses `testapp` fixture (integration tests)
- [ ] Login uses `url_for('user.login_user')` — not a hardcoded URL string
- [ ] Token passed as `{'Authorization': 'Token {}'.format(token)}`
- [ ] Response assertion checks `resp.json` shape, not just `resp.status_int`
- [ ] Error cases use `expect_errors=True` and assert `resp.status_int`
- [ ] `flask test` passes after adding the generated tests

If a generated test fails, fix it and note what the AI got wrong — this feeds the Week 5 scope-tuning session.

#### Day 4–5: `/commit` for Commit Messages

Every commit uses `/commit` to generate a Conventional Commits message. The developer verifies it before confirming.

```bash
# Stage your changes, then inside Claude Code:
/commit
```

The skill reads the staged diff and proposes: `<type>(<scope>): <subject>` with a short body if needed.

**Verification checklist:**
- [ ] Type is one of: `feat` · `fix` · `test` · `refactor` · `chore`
- [ ] Scope references the module (`user` · `profile` · `articles` · `core`)
- [ ] Subject is imperative mood, under 72 characters
- [ ] Body (if present) explains *why*, not *what*
- [ ] No file paths or implementation details in the subject

Reject and re-generate if the message describes *what* the code does ("add field X to schema") rather than *why* it changes ("expose slug in article response per API spec").

### Acceptance Criteria

- [ ] At least one AI-generated test per developer has been merged and is green
- [ ] Zero AI-generated tests committed without running `flask test` first
- [ ] Every commit message this week follows Conventional Commits format
- [ ] Team has a shared list of the top 3 patterns where `/test-gen` needed manual correction

### Go/No-Go Gate

> **Do not proceed to Week 4 until:** at least one AI-generated test per developer is merged and green. This proves the AI can write correct project-pattern tests for *this* codebase, not just generic pytest examples.

---

## Week 4 — Core Automation: Implementation Scaffolding

**Goal:** Enable the highest-ROI automation target — AI-assisted implementation. This is the step with the most leverage (70% time reduction, ROI 10) and the highest risk of subtle errors. Supervision requirements are strictest this week.

### Activities

#### Day 1–3: Scaffolding Agent (Supervised)

Use the Claude Code scaffolding workflow to generate a new endpoint. Start with a non-critical resource (e.g., a read-only stats endpoint) rather than a core entity.

**Prompt template:**

```
Generate a new read-only endpoint GET /api/tags following the existing
conduit/articles/views.py pattern. The endpoint should:
- Require no authentication (@jwt_optional)
- Return {"tags": [...]} (list of unique tag strings)
- Use InvalidUsage for error cases, not abort()
- Include: model addition, view route, serializer with envelope,
  and a migration stub if the model changes
```

**Mandatory review before merging:**

1. **Model** (`conduit/articles/models.py` or new module)
   - Extends `SurrogatePK` and `CRUDMixin`?
   - FK columns use `reference_col()`, not raw `db.Column(db.Integer, db.ForeignKey(...))`?

2. **View** (`conduit/*/views.py`)
   - Decorator order: `@blueprint.route` → `@jwt_required`/`@jwt_optional` → `@use_kwargs` → `@marshal_with`?
   - Error paths raise `InvalidUsage`, not `abort()` or bare `Exception`?

3. **Serializer** (`conduit/*/serializers.py`)
   - `@pre_load` unwraps the envelope?
   - `@post_dump` wraps the response?
   - Collection schema inherits single-item schema and overrides `@post_dump(pass_many=True)`?

4. **Tests** (run `/test-gen` on the generated files)
   - Happy path present?
   - Missing-token test for `@jwt_required` endpoints?
   - `flask test` passes?

5. **Migration stub**
   - `flask db migrate` runs without error after adding the model?
   - Migration file created in `migrations/versions/`?

#### Day 4–5: `/ship` Full Pipeline

`/ship` combines lint + test + review in a single pre-PR gate:

```bash
# Inside Claude Code session before opening a PR:
/ship
```

The skill runs:
1. `flask lint` — flake8 check (max line length 120)
2. `flask test` — full pytest suite
3. `/review` — AI checklist review

All three must pass. If `/ship` fails, fix and re-run before opening the PR. **Do not open PRs that skip `/ship`.**

### Acceptance Criteria

- [ ] At least one AI-scaffolded endpoint merged per team (not per developer — one is enough for this week)
- [ ] Every merged scaffolded endpoint has: correct model, view, serializer, test, migration
- [ ] `/ship` run on every PR opened this week
- [ ] Zero merged PRs with failing lint or tests
- [ ] Team has documented one case where scaffolding produced an error and how it was caught

### Go/No-Go Gate

> **Do not proceed to Week 5 until:** the scaffolded endpoint is in production (or staging) and has been verified against the RealWorld API spec. A generated endpoint that passes tests but violates the spec is a false positive — catch it now.

---

## Week 5 — Full Integration & Scope Tuning

**Goal:** All three automation targets are live simultaneously. The team runs the complete AI-assisted workflow on real tickets. The week ends with a scope-tuning session that adjusts `scope.json` and `settings.json` based on five weeks of observed behaviour.

### Activities

#### Day 1–3: Complete Workflow on Real Tickets

For each ticket this week, every developer runs the full AI-assisted cycle:

```
1. Ticket Pickup  → Explore agent: "what files does this change touch?"
2. Understanding  → flask onboard + navigation prompts
3. Implementation → Scaffolding agent (if new endpoint) or Claude Code pair-program
4. Testing        → /test-gen
5. Review         → /review (mandatory pre-PR)
6. Merge          → /commit
```

Track time for each step using the before/after table in [roi-report.md](roi-report.md) as a reference. Do not average — record each ticket individually. Outliers are more informative than the mean.

#### Day 4–5: Audit Review & Scope Tuning

**Audit review:**

```bash
# Review all tool calls from the week
cat .claude/audit/audit.jsonl | jq -r '.tool_name' | sort | uniq -c | sort -rn

# Review all blocked operations
grep '"exit_code":2' .claude/audit/audit.jsonl | jq '{tool: .tool_name, input: .tool_input}'

# Review session summaries
ls .claude/audit/sessions/
cat .claude/audit/sessions/<latest-session>.json
```

For each block event, answer:
- Was this a true positive (something that should have been blocked)?
- Was this a false positive (something the developer legitimately needed)?
- If false positive: should `scope.json` be widened, or was the AI prompt wrong?

**Scope tuning:**

Typical adjustments after 4 weeks of use:

| Situation | Correct fix |
|-----------|-------------|
| AI needs to write a new top-level config file | Add to `allowed_files` in `scope.json` |
| AI blocked from writing inside a new module directory | Add to `allowed_dirs` |
| `scan_secrets.py` fires on a known test fixture | Make the value a clear placeholder (`test-key-xxx`) |
| A new `flask` subcommand needed | Add `Bash(flask <subcommand> *)` to allow list |

All scope changes require a PR and at least one reviewer — they are code changes with security implications.

### Acceptance Criteria

- [ ] Every developer has completed at least two full AI-assisted cycles on real tickets
- [ ] Per-step time recorded for each ticket (to feed Week 6 measurement)
- [ ] Audit review completed; all block events categorised as true/false positive
- [ ] `scope.json` and `settings.json` updated if false positives found (via PR, reviewed)
- [ ] No governance bypasses: no developer ran blocked commands manually to work around a hook

### Go/No-Go Gate

> **Do not proceed to Week 6 until:** zero unresolved governance bypass incidents. A bypass is not a failure — it is a signal that a rule is miscalibrated. Fix the rule, then advance.

---

## Week 6 — Measure, Harden & Sustain

**Goal:** Quantify actual time savings against the ROI report baseline, produce a hardened governance configuration, and establish the ongoing cadence that sustains gains without drift.

### Activities

#### Day 1–3: Time Savings Measurement

Aggregate the per-ticket timings collected in Week 5.

**Measurement template** (fill in per developer):

| Step | Baseline (ROI report) | Actual avg | Δ vs baseline |
|------|-----------------------|------------|---------------|
| Ticket Pickup | 10 min | ___ min | ___ |
| Understanding | 22 min | ___ min | ___ |
| Implementation | 75 min | ___ min | ___ |
| Testing | 32 min | ___ min | ___ |
| Code Review | 40 min | ___ min | ___ |
| Merge | 4 min | ___ min | ___ |
| **Total / cycle** | **183 min** | ___ min | ___ |

Calculate and record:

```
Weekly saving (actual)   = (baseline_total − actual_total) × cycles_per_week
Annual saving (actual)   = weekly_saving × 50 weeks × team_size
Annual $ saving (actual) = annual_saving × $150/hr
ROI report projection    = $300,000
Variance                 = actual − $300,000
```

If actual savings are below the conservative scenario ($150K), convene an immediate root-cause session. The most common causes are:
1. Developers not using `/review` consistently
2. Excessive AI correction time on generated code (prompt quality issue)
3. Scope too narrow — AI spends time on workarounds instead of writing

#### Day 4–5: Governance Retrospective

Run a 60-minute structured retrospective with four sections:

**Section 1 — Hook effectiveness (15 min)**

Review all true positives from the audit logs:
- How many times did `block_dangerous_commands.py` fire on a real threat vs. a false alarm?
- How many secrets did `scan_secrets.py` catch?
- How many out-of-scope writes did `enforce_scope.py` prevent?

If a hook never fired all week, it may be misconfigured — or the team may be prompting the AI in ways that never trigger it. Both are worth understanding.

**Section 2 — Quality delta (15 min)**

Compare the metrics from [roi-report.md §5](roi-report.md):
- New endpoints with integration tests: target 95%
- Error-case coverage (401 + 422): target 90%
- CLAUDE.md checklist catch rate: target 100% on structural items

**Section 3 — Friction inventory (15 min)**

Every developer names one thing that slowed them down. Categorise each friction item:
- Hook false positive → fix `scope.json` / `settings.json`
- AI prompt returning wrong pattern → improve prompt or add example to CLAUDE.md
- Missing skill → add a new `/skill` entry
- Process friction (not AI-related) → handle separately

**Section 4 — Ongoing cadence (15 min)**

Agree on the sustaining rhythm:

| Cadence | Activity |
|---------|----------|
| Every PR | `/ship` required before opening (lint + test + review) |
| Weekly | `cat .claude/audit/audit.jsonl \| jq -r '.tool_name' \| sort \| uniq -c` — spot-check tool usage |
| Monthly | Review session summaries in `.claude/audit/sessions/` for unusual patterns |
| Quarterly | Re-run the ROI measurement template; update [roi-report.md](roi-report.md) |
| On-scope change | PR required; at least one reviewer |
| On new hire | Run Weeks 1–2 solo before pairing with AI on Week 3+ work |

### Planned Governance Additions (Post Week 6)

Two controls marked "Planned" in the ROI report that should be scheduled now:

**1 · API Schema Snapshot Diff**

Before: no automated check for unintended field removals.
Target: a `PostToolUse` hook (or CI step) that diffs Marshmallow schema field lists between `master` and the current branch, failing the PR if a public field is removed without a corresponding migration.

Implementation path:
```bash
# Proposed CI check (pseudo-code):
flask shell -c "from conduit.articles.serializers import ArticleSchema; print(ArticleSchema().fields.keys())" > schema_after.txt
git stash
flask shell -c "from conduit.articles.serializers import ArticleSchema; print(ArticleSchema().fields.keys())" > schema_before.txt
git stash pop
diff schema_before.txt schema_after.txt
```

**2 · Parallel Test Isolation**

Before: in-memory SQLite, serial execution, fixture teardown bottleneck.
Target: `pytest-xdist` with `-n auto` to shard test execution across CPU cores.

```bash
pip install pytest-xdist
# Add to setup.cfg:
# [tool:pytest]
# addopts = -n auto
```

Note: requires each test to be truly isolated (no shared state). Run the suite with `--forked` first to identify any tests that share mutable fixtures.

### Acceptance Criteria

- [ ] Time savings measured against baseline for every developer
- [ ] Governance retrospective completed and findings documented
- [ ] Ongoing cadence agreed and written into CLAUDE.md or team wiki
- [ ] Planned governance additions (schema diff + parallel tests) have owners and target dates
- [ ] `docs/` directory contains all four documents: workflow-map, leverage-analysis, roi-report, governance-playbook

---

## Appendix A: Quick Reference — What to Do When a Hook Blocks You

| Block message | Likely cause | Correct action |
|---------------|-------------|----------------|
| `BLOCKED: Dangerous command detected` | AI tried to run a deny-listed command | Run it manually if legitimate; if AI keeps trying, rephrase the prompt |
| `BLOCKED: Potential secret detected` | Real or fake credential in file content | Replace with `os.environ.get('VAR')` or an obvious placeholder like `test-key-xxx` |
| `BLOCKED: Edit is outside the allowed file scope` | Target path not in `scope.json` | If path is legitimate, add it to `allowed_files` or `allowed_dirs` via PR |
| Tool requires manual approval | Command not on allow list | Approve once for this session, then consider adding to allow list via PR if used regularly |

**Never bypass a hook by running the command manually to "save time."** If a hook blocks something that should be allowed, fix the configuration — that is a five-minute PR that permanently removes the friction for the whole team.

---

## Appendix B: New Developer Onboarding Checklist

Use this for every new team member. Complete Weeks 1–2 before the developer contributes AI-assisted code to `master`.

```
□ Claude Code CLI installed and version confirmed
□ CONDUIT_SECRET, FLASK_APP, FLASK_DEBUG set in shell profile
□ All five Week 1 hook smoke-tests passed
□ Governance briefing completed (hooks, deny list, scope, audit trail)
□ At least 3 read-only navigation prompts run against the codebase
□ /review run on at least 2 merged PRs (shadow mode)
□ /test-gen run and output reviewed before merging any AI-generated tests
□ /commit used for first commit with result reviewed
□ /ship run on first PR
□ Audit log verified: .claude/audit/prompts.jsonl contains entries
```

Sign-off required from: tech lead + at least one peer who completed the full 6-week rollout.

---

## Appendix C: Governance Configuration Inventory

| File | Purpose | Change process |
|------|---------|----------------|
| `.claude/settings.json` | Permissions (allow/deny) + hook wiring | PR, reviewed by tech lead |
| `.claude/scope.json` | File-write boundaries | PR, reviewed by tech lead |
| `.claude/hooks/block_dangerous_commands.py` | Shell command deny patterns | PR, security-focused review |
| `.claude/hooks/scan_secrets.py` | Secret leak prevention | PR, security-focused review |
| `.claude/hooks/enforce_scope.py` | Scope enforcement logic | PR, security-focused review |
| `.claude/hooks/audit_log.sh` | Tool-call audit trail | PR |
| `.claude/hooks/log_prompts.sh` | Prompt audit trail | PR |
| `.claude/hooks/session_summary.py` | Per-session digest | PR |
| `CLAUDE.md` | Conventions + workflow rules | PR, reviewed by any team member |

No governance file should ever be edited directly on `master` without a PR. This is enforced by the scope hook — `.claude/` is in `allowed_dirs`, so edits are permitted, but the team norm is a PR for all changes.
