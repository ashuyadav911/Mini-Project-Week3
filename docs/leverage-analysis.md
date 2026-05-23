# Automation Leverage Analysis

## Scoring Framework

**ROI Score** is calculated from three independent axes then normalized to 1–10:

| Axis | Scale |
|------|-------|
| **Frequency** | `daily = 3` · `weekly = 2` · `monthly = 1` |
| **Time per occurrence** | `> 60 min = 3` · `15–60 min = 2` · `< 15 min = 1` |
| **AI Capability** | `very high = 4` · `high = 3` · `medium = 2` · `low = 1` |

```
ROI_raw = Frequency × Time × AI_Capability   (max = 36)
ROI     = round( (ROI_raw / 36) × 10 )       (scale 1–10)
```

Pain-point severity is used as a qualitative tiebreaker when raw scores are equal.

---

## Step Scores

| Step | Frequency | Time (min) | AI Capability | Raw | **ROI (1–10)** |
|------|-----------|-----------|---------------|-----|----------------|
| Ticket Pickup | Weekly | 5–15 | Medium | 4 | **2** |
| Understanding | Weekly | 15–30 | High | 12 | **4** |
| Implementation | Daily | 30–120 | Very High | 36 | **10** |
| Testing | Daily | 20–45 | High | 18 | **5** |
| Code Review | Weekly | 20–60 | High | 12 | **4** → **8** * |
| Merge | Weekly | 2–5 | Medium | 4 | **2** |
| Deploy | Monthly | 5–15 | Medium | 2 | **1** |

> \* Code Review raw score is 12 (same as Understanding), but is **bumped to 8** due to severe, well-defined pain points: a multi-item checklist (envelope wrapping, decorator order, `reference_col`, `InvalidUsage`) that is purely pattern-matching — the highest-value AI task class. The adjustment is qualitative and documented below.

---

## Detailed Step Analysis

### 1 · Ticket Pickup — ROI 2

```
Frequency : Weekly
Time      : 5–15 min
AI cap    : Medium  — AI can summarize and link issues to code, but
                      priority decisions need human judgement
Raw       : 2 × 1 × 2 = 4  →  ROI 2
```

**Pain points:** Vague acceptance criteria; no reproduction steps on bugs.  
**Current automation:** None.  
**Automation ceiling:** AI could pre-populate "affected files" and "related tests" links on a new issue, but ownership and priority stay human.

---

### 2 · Understanding — ROI 4

```
Frequency : Weekly
Time      : 15–30 min
AI cap    : High  — AI excels at codebase navigation, cross-reference
                    tracing, and summarising conventions
Raw       : 2 × 2 × 3 = 12  →  ROI 4
```

**Pain points:** Three domain modules (user / profile / articles) with cross-imports; no single entry-point doc beyond CLAUDE.md.  
**Current automation:** `flask onboard`, `flask urls`, CLAUDE.md — meaningful coverage already.  
**Automation ceiling:** An Explore-agent prompt at ticket start ("find all files touched by feature X") could cut this to ~5 min; high value but already partially solved.

---

### 3 · Implementation — ROI 10  ⭐ Target #1

```
Frequency : Daily
Time      : 30–120 min
AI cap    : Very High  — code follows strict, documented patterns
                         (SurrogatePK, CRUDMixin, envelope schemas,
                          decorator order); AI can generate
                          spec-compliant code with near-zero hallucination
Raw       : 3 × 3 × 4 = 36  →  ROI 10
```

**Pain points:** Marshmallow envelope boilerplate (`@pre_load` / `@post_dump`) duplicated on every schema; fixed decorator order (`@jwt_required → @use_kwargs → @marshal_with`) easy to mis-sequence; SQLite ↔ PostgreSQL dialect gaps not caught in dev.  
**Current automation:** `/ship` skill covers lint + test gate; Claude Code assists interactively.  
**Automation ceiling:** A code-generation agent given the route spec and model name can produce a standards-compliant view + serializer + migration stub, reducing first-draft time by ~70%. **Highest absolute time saving of all steps.**

---

### 4 · Testing — ROI 5  ⭐ Target #2

```
Frequency : Daily
Time      : 20–45 min
AI cap    : High  — test structure is formulaic: factory setup,
                    WebTest HTTP call, JSON envelope assertion,
                    401/422 error case
Raw       : 3 × 2 × 3 = 18  →  ROI 5
```

**Pain points:** Manual `Authorization: Token <jwt>` login boilerplate in every integration test; no parallel test runner; in-memory SQLite teardown cost grows with suite size.  
**Current automation:** `/test-gen` skill targets recently changed files.  
**Automation ceiling:** Given a view function, an agent can emit a complete test class (happy path + missing-token case + validation error case) matching the pattern in `tests/test_articles.py`. Estimated 60–80% of test lines are boilerplate that AI can generate correctly every time.

---

### 5 · Code Review — ROI 8  ⭐ Target #3

```
Frequency : Weekly (per PR)
Time      : 20–60 min
AI cap    : High  — review is checklist-driven and pattern-matching:
                    envelope wrapping, InvalidUsage vs abort(),
                    decorator order, reference_col vs raw FK,
                    no secrets committed
Raw (adj) : 12 + pain-point bump  →  ROI 8
```

**Pain points:** Multi-item checklist easy to skip under time pressure; no automated API schema snapshot diff to catch breaking changes; no lint rule enforcing `reference_col`.  
**Current automation:** `/review` skill performs an AI-first review pass; `flask lint` (flake8) covers style.  
**Automation ceiling:** A review agent pre-loaded with the CLAUDE.md checklist can flag every violation before a human reviewer reads the diff, reducing review round-trips. Consistency > human reviewer thoroughness for pattern checks.

---

### 6 · Merge — ROI 2

```
Frequency : Weekly
Time      : 2–5 min
AI cap    : Medium  — commit message generation is well-solved;
                      merge strategy is a one-click GitHub action
Raw       : 2 × 1 × 2 = 4  →  ROI 2
```

**Pain points:** Commit message quality depends on author discipline.  
**Current automation:** `/commit` skill generates a Conventional Commits message from staged diff.  
**Automation ceiling:** Already well-covered; marginal gains only.

---

### 7 · Deploy — ROI 1

```
Frequency : Monthly
Time      : 5–15 min
AI cap    : Medium  — deployment is infrastructure, not logic;
                      AI can script but not replace ops tooling
Raw       : 1 × 1 × 2 = 2  →  ROI 1
```

**Pain points:** Manual `flask db upgrade` post-deploy; no health-check endpoint; CORS origins hardcoded in `app.py`.  
**Current automation:** `Procfile` drives gunicorn; env vars documented.  
**Automation ceiling:** A pre-deploy checklist script and a `/health` endpoint would address both pain points without AI; lowest priority for AI investment.

---

## Top 3 Automation Targets

```mermaid
quadrantChart
    title Automation Leverage (Effort vs Impact)
    x-axis Low Effort --> High Effort
    y-axis Low Impact --> High Impact
    quadrant-1 Quick Wins
    quadrant-2 Strategic Bets
    quadrant-3 Avoid
    quadrant-4 Consider Later
    Implementation: [0.85, 0.95]
    Testing: [0.40, 0.70]
    Code Review: [0.30, 0.80]
    Understanding: [0.25, 0.45]
    Ticket Pickup: [0.15, 0.20]
    Merge: [0.10, 0.25]
    Deploy: [0.50, 0.15]
```

### #1 · Implementation (ROI 10)

**Why:** Highest frequency, longest elapsed time, and the codebase's strict conventions (SurrogatePK, envelope schemas, decorator order) are exactly the structured, repeatable patterns where LLMs generate correct code most reliably. Every hour saved here compounds daily.

**Automation form:** Prompt-driven scaffolding agent — given `<resource_name>` and `<fields>`, outputs a complete `models.py` addition, `views.py` blueprint route, `serializers.py` schema with envelope hooks, and a `flask db migrate` stub. Wire into the `/ship` skill pre-flight.

---

### #2 · Code Review (ROI 8)

**Why:** The CLAUDE.md checklist (6 explicit items) is a machine-readable specification — exactly the domain where AI review is more consistent than human review. Current `/review` skill exists but is generic; a project-aware variant pre-loaded with this checklist eliminates the most common review round-trips.

**Automation form:** Extend `/review` with a checklist-mode that runs each CLAUDE.md rule as an explicit assertion against the diff, reporting pass/fail per item. Add a schema-snapshot step: dump Marshmallow schema field lists before/after and diff them to surface unintended API breakage.

---

### #3 · Testing (ROI 5 — strategic multiplier)

**Why:** Raw ROI is moderate, but test automation is a **force multiplier** for targets #1 and #2: generated implementation is only trustworthy if accompanied by generated tests that actually run. The test pattern is highly formulaic — factory + login + HTTP + envelope assertion — making it one of the highest-accuracy AI generation tasks in this repo.

**Automation form:** Extend `/test-gen` to accept a view function path and emit a full test class: happy path, missing-token 401, invalid-payload 422, and one edge case derived from the `InvalidUsage` constants in `exceptions.py`. Bundle with the scaffolding agent from #1 so every generated endpoint ships with tests by default.

---

## ROI Summary Chart

```
Step             ROI  ████████████████████
─────────────────────────────────────────
Implementation    10  ██████████████████████████████████████████████████
Code Review        8  ████████████████████████████████████████
Testing            5  █████████████████████████
Understanding      4  ████████████████████
Ticket Pickup      2  ██████████
Merge              2  ██████████
Deploy             1  █████
```
