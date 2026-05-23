You are performing an AI-first code review of the current changes in this Flask RealWorld (Conduit) repository.

## Step 1 — Get the diff

Run the following and use the output as the code to review:

```bash
git diff --cached
```

If the output is empty (nothing staged), fall back to:

```bash
git diff
```

If both are empty, report: "Nothing to review — no staged or unstaged changes found." and stop.

## Step 2 — Review against these three lenses

### A. CLAUDE.md Conventions

Check every changed file against the conventions defined in CLAUDE.md for this project:

- **Error handling:** Views must raise `InvalidUsage` (from `conduit/exceptions.py`) with a message and HTTP status code. Never return raw error dicts or use `abort()` for business-logic errors.
- **Authentication:** JWT via Flask-JWT-Extended. The `Authorization` header prefix must be `Token`, not `Bearer`. Use `@jwt_required` and `current_identity` from `conduit/utils.py` — not Flask-JWT internals directly.
- **Models:** All models must extend both `SurrogatePK` (for `id`) and `CRUDMixin` (for `.create()`, `.update()`, `.save()`, `.delete()`). Use `reference_col('tablename')` for FK columns, not bare `db.Column(db.Integer, db.ForeignKey(...))`.
- **Serializers:** Marshmallow schemas must use `pre_load` / `post_dump` hooks to wrap/unwrap request and response envelopes (e.g., `{"user": {...}}`, `{"article": {...}}`). Schemas that skip envelopes for nested/list responses are the only exception — note this explicitly.
- **Blueprints:** New endpoints must be registered on the correct blueprint (`users_blueprint`, `profiles_blueprint`, `articles_blueprint`). CORS is configured per-blueprint in `app.py` — new blueprints need explicit CORS registration.
- **Database:** Dev uses SQLite (`dev.db`), prod uses PostgreSQL via `DATABASE_URL`. Never hardcode connection strings. Test config must use in-memory SQLite.
- **Settings:** Config classes live in `conduit/settings.py`. New config values must be added there, not scattered across `app.py` or modules.

### B. Security

Check for:
- SQL injection via raw string queries (use SQLAlchemy ORM or parameterized queries)
- Missing authentication on endpoints that should require it (`@jwt_required` absent)
- Sensitive data (passwords, tokens, secrets) logged or returned in responses
- Unvalidated user input used in filesystem paths, shell commands, or redirects
- Overly broad CORS (`*`) or missing CORS restriction on sensitive endpoints
- Insecure direct object references (user can access/modify another user's resources without ownership check)

### C. Code Quality

Check for:
- Dead code, unused imports, or commented-out blocks
- Magic numbers or hardcoded strings that belong in config/constants
- Functions doing more than one thing (violation of single responsibility)
- Misleading variable/function names given this codebase's conventions
- Unnecessary complexity where a simpler SQLAlchemy query or Marshmallow pattern exists

## Step 3 — Output

Produce a structured markdown report using exactly this format. Omit a section entirely if it has no findings — do not write "None found."

```
## CLAUDE.md Violations
- `<file>:<line>` — <what is wrong and what the correct pattern is>

## Security Issues
- `<file>:<line>` — <issue and recommended fix>

## Code Quality
- `<file>:<line>` — <issue>

## Suggestions
- <optional improvements that aren't violations — keep this section brief>

---
**Summary:** <one sentence verdict — e.g., "2 convention violations and 1 security issue require fixes before merge.">
```

Be precise with file and line references. Quote the offending line when it helps clarify the issue. Do not praise code that is correct — only report findings.
