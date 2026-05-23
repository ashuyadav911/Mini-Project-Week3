You are generating an onboarding guide for a new team member joining this Flask RealWorld (Conduit) repository. Your goal is to give them a clear, practical orientation in one pass — architecture, key files, and conventions — so they can be productive quickly.

## Step 1 — Gather context

Run the following commands to collect current project state:

```bash
find . -name "*.py" | grep -v __pycache__ | grep -v migrations | sort
```

```bash
cat conduit/app.py
```

```bash
cat conduit/extensions.py
```

```bash
cat conduit/settings.py
```

```bash
flask urls 2>/dev/null || echo "(flask urls unavailable)"
```

```bash
cat requirements/base.txt
```

## Step 2 — Generate the onboarding guide

Using the collected context, produce a structured onboarding guide with the following sections:

---

### What This Project Is

One paragraph: what the app does, what spec it implements, and who would use it.

---

### Getting Started (Dev Setup)

Step-by-step commands to clone, install, configure env vars, run migrations, and start the server. Be concrete — include actual env var names and example values.

---

### Architecture Overview

Describe the high-level structure:
- How the app is organized (blueprints, domains)
- The three domain modules and what each owns
- Where the application factory lives and what it wires together
- How the database layer works (mixins, migrations)

Include a simple directory tree of the most important paths (no need to list every file — just the ones a new dev will touch).

---

### Key Files to Know

A table with three columns: **File**, **Purpose**, **When to touch it**.

Cover at minimum:
- `autoapp.py`
- `conduit/app.py`
- `conduit/extensions.py`
- `conduit/database.py`
- `conduit/settings.py`
- `conduit/exceptions.py`
- `conduit/utils.py`
- `conduit/commands.py`
- Each domain's `models.py`, `views.py`, `serializers.py`
- `tests/test_integration.py`

---

### Conventions & Patterns

Explain each convention so a new dev knows *why* it exists, not just *what* it is:

1. **Serialization envelopes** — how Marshmallow `pre_load`/`post_dump` wrap requests and responses
2. **JWT authentication** — the `Token` prefix (not `Bearer`), `@jwt_required`, `current_identity`
3. **Error handling** — raising `InvalidUsage`, how the app-level handler formats the response
4. **Database models** — `SurrogatePK`, `CRUDMixin`, `reference_col`, and how to define a new model
5. **CORS** — which origins are whitelisted and where to add more
6. **Config** — how `DevConfig` / `ProdConfig` / `TestConfig` differ and when each is active

---

### Running Tests

Show the exact commands for:
- Running the full test suite
- Running a single test by name
- What `TestConfig` does differently (in-memory SQLite, faster bcrypt)

---

### Common CLI Commands

List every `flask` CLI command available (from `flask --help` output or `commands.py`) with a one-line description of each.

---

### First Tasks for a New Dev

Suggest 3–5 concrete, low-risk first tasks that help a new developer build familiarity without breaking anything — for example: adding a field to a serializer, writing a new test, or adding a CLI command.

---

## Step 3 — Format and deliver

Output the full guide as clean Markdown. Use headers, tables, and code blocks. Do not add caveats or meta-commentary — just the guide itself, ready to share or save as `ONBOARDING.md`.
