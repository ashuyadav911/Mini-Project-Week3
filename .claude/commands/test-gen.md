You are generating integration tests for recently changed files in this Flask RealWorld (Conduit) repository, then running them and reporting coverage.

---

## Step 1 — Identify changed files

Run:
```bash
git diff --cached --name-only
```

If the output is empty, fall back to:
```bash
git diff --name-only
```

If both are empty, report: "Nothing to generate tests for — no staged or unstaged changes found." and stop.

Filter the output to only Python files under `conduit/` (ignore migrations, config, `__init__.py`, `extensions.py`, `database.py`, `commands.py`). If no such files remain after filtering, report that and stop.

---

## Step 2 — Map changed files to test files

Use this mapping to find the target test file for each changed source file:

| Changed file matches | Append tests to |
|---|---|
| `conduit/articles/` | `tests/test_articles.py` |
| `conduit/user/` | `tests/test_authentication.py` |
| `conduit/profile/` | `tests/test_profile.py` |
| `conduit/*/models.py` (any module) | `tests/test_models.py` |

If a changed file does not match any of the above, skip it and note it in the final report.

---

## Step 3 — Read the source and test files

For each (source file → test file) pair:
1. Read the **full source file** to understand what functions, methods, and endpoints changed.
2. Read the **full existing test file** to understand:
   - What is already tested (do NOT duplicate existing test cases)
   - The class structure and naming conventions in use
   - What fixtures are imported and used

---

## Step 4 — Generate tests

### Patterns to follow (mandatory)

Study the existing tests carefully and follow these conventions exactly:

- **Test class:** Add new test methods to the existing `Test*` class in the file. Do not create a new class unless the file has no class yet.
- **Fixtures:** Use `testapp` (WebTest `TestApp`) and `user` (calls `user.get()` to create a `UserFactory` user with `password='myprecious'`). Import nothing new unless strictly necessary.
- **HTTP calls:** Use `testapp.post_json(url_for('blueprint.endpoint'), payload, headers={...})` and `testapp.get(url_for(...))`. Always use `url_for()` — never hardcode URL strings.
- **Auth header:** `'Authorization': 'Token {}'.format(token)` — always `Token`, never `Bearer`.
- **Token extraction:** Log in via `testapp.post_json(url_for('user.login_user'), {'user': {'email': user.email, 'password': 'myprecious'}})` then `token = str(resp.json['user']['token'])`.
- **Assertions:** Assert on `resp.json` keys and values. For status codes other than 200, use `expect_errors=True` and assert `resp.status_int`.
- **Test naming:** `test_<what_it_does>` — describe behaviour, not the function being tested.

### What to generate

For each changed function or endpoint, generate tests covering:
1. **Happy path** — valid input, authenticated where required, correct response structure and values
2. **Auth boundary** — if the endpoint requires `@jwt_required`, one test without a token should get a 401/422
3. **Validation / error path** — at least one test with invalid or missing input that triggers an `InvalidUsage` response; assert `resp.json` contains an `errors` key

Do not generate tests for private helpers, `__repr__`, or code paths that are purely internal with no HTTP surface.

Append the new test methods to the end of the appropriate test class, preceded by a blank line.

---

## Step 5 — Run tests and check coverage

After writing all test files, run:

```bash
python -m pytest tests/ --cov=conduit --cov-report=term-missing -v 2>&1
```

### If tests fail

1. Read the full failure output carefully.
2. If the failure is in a test you just generated (not a pre-existing failure): fix the generated test — correct the URL, payload structure, assertion, or fixture usage — then re-run the same command once.
3. If the failure is in a pre-existing test (not one you wrote): do NOT attempt to fix it. Note it in the report as a pre-existing failure.
4. If your fix still fails on the second run: leave the test in place but add a `pytest.mark.skip(reason="...")` to it and note it in the report.

---

## Step 6 — Report

Output a structured markdown report:

```
## Test Generation Report

### Files Processed
- `<source file>` → appended N test(s) to `<test file>`

### Skipped Files
- `<file>` — <reason, e.g., "no matching test file" or "only config changes">

### Tests Added
- `<test file>` — `test_<name>`: <one-line description of what it covers>

### Test Run Results
<paste the pytest summary lines here — the PASSED/FAILED/ERROR counts and any failure messages>

### Coverage
<paste the coverage table from pytest-cov output here>

### Pre-existing Failures (not caused by generated tests)
- <list if any, otherwise omit this section>

---
**Summary:** <one sentence — e.g., "Added 5 tests across 2 files; all pass; conduit/articles/views.py now at 78% coverage (was not measured before).">
```
