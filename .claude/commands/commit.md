You are generating a smart Conventional Commits message from staged changes in this Flask RealWorld (Conduit) repository, then committing after user confirmation.

---

## Step 1 — Get the staged diff

Run:
```bash
git diff --cached
```

Also run:
```bash
git diff --cached --stat
```

If `git diff --cached` is empty, stop and report: "Nothing staged. Use `git add <files>` to stage changes before running /commit."

---

## Step 2 — Analyse the diff

Read the full diff carefully. Identify:

1. **What changed** — which files, which functions/classes/routes, what was added/removed/modified
2. **Why it changed** — infer intent from the diff (new feature, bug fix, refactoring, test addition, dependency update, config change, etc.)
3. **Scope** — use this project's module structure to determine the scope:
   - `conduit/articles/` → `articles`
   - `conduit/user/` → `user`
   - `conduit/profile/` → `profile`
   - `conduit/extensions.py`, `conduit/app.py` → `app`
   - `conduit/settings.py` → `config`
   - `conduit/database.py`, `conduit/exceptions.py`, `conduit/utils.py` → *(no scope — core utilities)*
   - `tests/` → `tests`
   - `requirements/` → `deps`
   - Multiple unrelated modules → use `*` as scope
   - If all changes are in one clearly named area, use that area's name

4. **Breaking change** — does the diff remove or rename a public API endpoint, change a response schema, or alter auth behaviour in a backwards-incompatible way?

---

## Step 3 — Draft the commit message

Follow the **Conventional Commits** spec exactly:

```
<type>(<scope>): <subject>

<body>

<footer>
```

### Type — pick exactly one:

| Type | When to use |
|---|---|
| `feat` | A new endpoint, feature, or user-visible behaviour |
| `fix` | Corrects a bug or incorrect behaviour |
| `refactor` | Code restructuring with no behaviour change |
| `test` | Adding or fixing tests only |
| `chore` | Tooling, deps, config, migrations, cleanup |
| `docs` | Documentation only |
| `perf` | Performance improvement |
| `style` | Formatting, whitespace, import order — no logic change |

### Subject line rules:
- Imperative mood: "add", "fix", "remove" — not "added", "fixes", "removing"
- No capital first letter, no trailing period
- 50 characters or fewer (hard limit — trim ruthlessly if needed)
- Describe the **effect**, not the mechanism: "add JWT expiry to profile endpoints" not "add @jwt_required decorator to profile views"

### Body (include only when useful):
- Explain **why**, not what — the diff already shows what
- Wrap at 72 characters per line
- Separate from subject with a blank line
- Omit entirely for trivial one-liner changes (typo fixes, import cleanup, single-line bug fixes)

### Footer:
- Breaking change: `BREAKING CHANGE: <description of what breaks and migration path>`
- Only include if a breaking change was detected in Step 2
- Omit otherwise — do not add `Co-Authored-By` or other boilerplate

### Examples matching this repo's style:
```
feat(articles): add slug auto-generation on article create
fix(user): return 422 when email already taken
refactor(articles): replace raw FK column with reference_col helper
test(profile): add auth boundary test for follow endpoint
chore(deps): pin marshmallow to 3.x in requirements
fix(*): correct Token prefix check across all jwt_required views
```

---

## Step 4 — Present the draft and ask for confirmation

Show the user the full draft message in a code block, then ask:

> **Does this commit message look right?**
> - Reply **yes** (or just press Enter) to commit
> - Reply **edit: \<your message\>** to replace it entirely with your own
> - Reply **tweak: \<instruction\>** to ask for a specific change (e.g. "tweak: make the subject shorter")
> - Reply **no** to abort

Wait for the user's response before proceeding.

If the user replies **edit:** — use their provided message verbatim.
If the user replies **tweak:** — apply the requested change, show the revised message, and ask for confirmation again (one revision round only).
If the user replies **no** — stop without committing.

---

## Step 5 — Commit

Once the message is confirmed, run:

```bash
git commit -m "$(cat <<'COMMIT_MSG'
<the approved message here>
COMMIT_MSG
)"
```

Then run `git log --oneline -1` and show the user the resulting commit hash and subject line to confirm it landed.

If the commit fails (e.g. a pre-commit hook rejects it), show the hook output and stop — do not retry or bypass the hook. Report what needs to be fixed.
