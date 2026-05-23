# Development Workflow Map

```mermaid
flowchart TD
    A([🎫 Ticket Pickup]):::step --> B([🔍 Understanding]):::step
    B --> C([⚙️ Implementation]):::step
    C --> D([🧪 Testing]):::step
    D -->|failures| C
    D -->|passes| E([👀 Code Review]):::step
    E -->|changes requested| C
    E -->|approved| F([🔀 Merge]):::step
    F --> G([🚀 Deploy]):::step

    %% ── TICKET PICKUP ──────────────────────────────────────────────
    A:::step
    note_A["⏱ 5–15 min
    🛠 GitHub Issues / PR queue
    ⚠ Pain: vague acceptance criteria;
      no reproduction steps for bugs"]
    A --- note_A

    %% ── UNDERSTANDING ──────────────────────────────────────────────
    note_B["⏱ 15–30 min
    🛠 flask onboard · flask urls
       git log · grep / Explore agent
       CLAUDE.md
    ⚠ Pain: three separate domain modules
      (user / profile / articles) with
      cross-imports; no architecture doc
      beyond CLAUDE.md"]
    B --- note_B

    %% ── IMPLEMENTATION ─────────────────────────────────────────────
    note_C["⏱ 30–120 min
    🛠 $EDITOR (models / views / serializers)
       flask run --with-threads
       flask db migrate + flask db upgrade
       flask lint --fix-imports
    ⚠ Pain: marshmallow envelope boilerplate
      (@pre_load / @post_dump) on every schema;
      strict decorator order (@jwt_required →
      @use_kwargs → @marshal_with) easy to break;
      SQLite ↔ PostgreSQL dialect gaps in dev"]
    C --- note_C

    %% ── TESTING ────────────────────────────────────────────────────
    note_D["⏱ 20–45 min
    🛠 flask test · pytest -v
       factories.py (factory_boy)
       WebTest TestApp (testapp fixture)
    ⚠ Pain: in-memory SQLite resets each
      function — slow fixture teardown at scale;
      manual token login boilerplate in every
      integration test; no parallel test runner
      configured"]
    D --- note_D

    %% ── CODE REVIEW ────────────────────────────────────────────────
    note_E["⏱ 20–60 min
    🛠 GitHub PR · /review skill
       flask lint · flask test (CI gate)
    ⚠ Pain: checklist items easy to forget
      (envelope wrapping, InvalidUsage vs abort,
      reference_col vs raw FK); no automated
      schema snapshot diff to catch API breakage"]
    E --- note_E

    %% ── MERGE ──────────────────────────────────────────────────────
    note_F["⏱ 2–5 min
    🛠 GitHub 'Squash and merge'
       Conventional Commits message
       /commit skill
    ⚠ Pain: no branch-protection rule enforcing
      linear history; commit message quality
      depends on author discipline"]
    F --- note_F

    %% ── DEPLOY ─────────────────────────────────────────────────────
    note_G["⏱ 5–10 min (Heroku/Render)
    🛠 gunicorn (Procfile: web: gunicorn autoapp:app)
       flask db upgrade (post-deploy migration)
       DATABASE_URL + CONDUIT_SECRET env vars
    ⚠ Pain: migration must be run manually
      post-deploy; no health-check endpoint
      to confirm successful startup; CORS
      origins hardcoded in app.py"]
    G --- note_G

    %% ── STYLES ─────────────────────────────────────────────────────
    classDef step fill:#4A90D9,stroke:#2C5F8A,color:#fff,rx:8
    classDef default fill:#F5F5F5,stroke:#BDBDBD,color:#333,font-size:12px
```

## Step Summary

| Step | Time | Tools | Top Pain Point |
|------|------|-------|----------------|
| Ticket Pickup | 5–15 min | GitHub Issues / PR queue | Vague acceptance criteria |
| Understanding | 15–30 min | `flask onboard`, `flask urls`, `git log`, CLAUDE.md | Three domain modules with cross-imports |
| Implementation | 30–120 min | Editor, `flask run`, `flask db migrate`, `flask lint` | Marshmallow envelope boilerplate on every schema |
| Testing | 20–45 min | `flask test`, `pytest`, `factories.py`, WebTest | Manual token-login boilerplate in every integration test |
| Code Review | 20–60 min | GitHub PR, `/review` skill, `flask lint` CI gate | No automated API schema snapshot diff |
| Merge | 2–5 min | GitHub squash-merge, `/commit` skill | Commit message quality depends on author discipline |
| Deploy | 5–10 min | `gunicorn` (Procfile), `flask db upgrade`, env vars | Manual post-deploy migration step; no health-check endpoint |

**Total typical cycle:** ~2–5 hours for a small feature, ~1–2 days for a new endpoint with full test coverage.
