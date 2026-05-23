# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Overview

This is a Flask implementation of the [RealWorld Conduit](https://github.com/gothinkster/realworld) spec — a blogging platform API with users, articles, comments, tags, follows, and favorites.

---

## Development Setup

```bash
export CONDUIT_SECRET='something-really-secret'
export FLASK_APP=/path/to/autoapp.py
export FLASK_DEBUG=1
pip install -r requirements/dev.txt

flask db init
flask db migrate
flask db upgrade
flask run --with-threads
```

---

## Commands

```bash
flask test               # Run test suite
flask lint               # Check code style (flake8, max-line-length=120)
flask lint --fix-imports # Auto-fix imports with isort, then lint
flask clean              # Remove .pyc/.pyo files
flask urls               # Display all registered routes
flask onboard            # Print architecture summary for new team members
```

---

## Workflow Rules

### Branching
- Branch from `master`. Name branches `feature/<slug>`, `fix/<slug>`, or `chore/<slug>`.
- Keep branches short-lived; open a PR as soon as the change is reviewable.

### Commits
- Use [Conventional Commits](https://www.conventionalcommits.org/): `feat:`, `fix:`, `test:`, `refactor:`, `chore:`.
- One logical change per commit. Don't bundle unrelated fixes.

### Pull Requests
- Every PR must pass `flask lint` and `flask test` before merge.
- New endpoints require at least one integration test in `tests/test_*.py`.
- New models require unit tests in `tests/test_models.py`.
- Do not merge with failing tests or lint errors.

### Code Review Checklist
- Envelope wrapping in place for new serializers?
- `InvalidUsage` raised (not bare exceptions) for all error paths?
- JWT decorator order correct: `@jwt_required` before `@use_kwargs` / `@marshal_with`?
- New FK columns use `reference_col()` not raw `db.Column(db.Integer, db.ForeignKey(...))`?
- No secrets, credentials, or `.env` files committed.

---

## Architecture

The app uses Flask blueprints organized into three domain modules:

```
conduit/
├── app.py              # Application factory
├── extensions.py       # Extension instances
├── database.py         # SurrogatePK, reference_col
├── settings.py         # DevConfig / ProdConfig / TestConfig
├── exceptions.py       # InvalidUsage + named error constants
├── commands.py         # Click CLI commands
├── utils.py            # JWT identity helpers
├── user/               # Registration, login, get/update current user
│   ├── models.py
│   ├── views.py
│   └── serializers.py
├── profile/            # User profiles, follow/unfollow
│   ├── models.py
│   ├── views.py
│   └── serializers.py
└── articles/           # Articles, comments, favorites, tags, feed
    ├── models.py
    ├── views.py
    └── serializers.py
```

Each module owns its SQLAlchemy models, Flask blueprint with routes, and Marshmallow schemas. Cross-module imports are allowed (e.g., `articles` imports from `profile`) but must not create circular dependencies.

**Core files:**
- `autoapp.py` — entry point; calls `create_app()`
- `conduit/app.py` — application factory; registers extensions, blueprints, error handlers, shell context
- `conduit/extensions.py` — Flask extensions (SQLAlchemy with `CRUDMixin`, Bcrypt, JWT, Cache, CORS, Migrate)
- `conduit/database.py` — `SurrogatePK` (int PK mixin), `reference_col` helper
- `conduit/settings.py` — `DevConfig` (SQLite dev.db), `ProdConfig` (PostgreSQL via `DATABASE_URL`), `TestConfig` (in-memory SQLite, faster bcrypt)
- `conduit/exceptions.py` — `InvalidUsage` exception + named error constants for consistent error responses
- `conduit/commands.py` — Click CLI commands registered to the app
- `conduit/utils.py` — JWT identity/payload helpers

---

## Architecture Conventions

### Models
- Every model extends `SurrogatePK` (adds `id` int PK) and `CRUDMixin` (adds `.create()`, `.update()`, `.save()`, `.delete()`).
- Use `reference_col('tablename')` for FK columns — not raw `db.Column(db.Integer, db.ForeignKey(...))`.
- Relationships belong on the owning model; back-references are optional but must be consistent.

### Views (blueprints)
Decorator order on every route handler is fixed:

```python
@blueprint.route('/api/path', methods=('POST',))
@jwt_required          # 1. auth
@use_kwargs(schema)    # 2. deserialize + validate input
@marshal_with(schema)  # 3. serialize output
def handler(...):
```

- `@jwt_optional` instead of `@jwt_required` for endpoints that allow anonymous access.
- Return the model object (or list); `@marshal_with` handles serialization.
- Raise `InvalidUsage` for all error conditions — never return raw error dicts or use `abort()`.

### Serializers (Marshmallow)
Every schema that is used as a request/response envelope must implement `@pre_load` and `@post_dump`:

```python
@pre_load
def unwrap(self, data, **kwargs):
    return data['article']          # strip the envelope on input

@post_dump
def wrap(self, data, **kwargs):
    return {'article': data}        # re-add the envelope on output
```

For collection schemas, inherit the single-item schema and override `@post_dump(pass_many=True)` to wrap the list:

```python
@post_dump(pass_many=True)
def wrap_list(self, data, many, **kwargs):
    return {'articles': data, 'articlesCount': len(data)}
```

Singleton schema instances are created at module level and imported by views:

```python
article_schema = ArticleSchema()
articles_schema = ArticleSchemas(many=True)
```

### Error Handling
- Use named constructors on `InvalidUsage` where one exists: `raise InvalidUsage.user_not_found()`.
- For new error types, add a named constant + classmethod to `conduit/exceptions.py`:

```python
MY_ERROR = template(['Descriptive message'], code=422)

@classmethod
def my_error(cls):
    return cls(**MY_ERROR)
```

- Never raise bare `Exception` or call `abort()` — the app-level handler only catches `InvalidUsage`.
- Response shape is always: `{"errors": {"body": ["..."]}}`

### Authentication
- Header: `Authorization: Token <jwt>` — the prefix is `Token`, **not** `Bearer`.
- Use `@jwt_required` (mandatory auth) or `@jwt_optional` (anonymous allowed).
- Access the authenticated user via `current_user` from `flask_jwt_extended` (already loaded by the JWT loader in `utils.py`).
- Do not access `request.headers` directly for auth — let the decorators handle it.

### Configuration
- `DevConfig` — SQLite (`dev.db`), `DEBUG=True`, standard bcrypt rounds.
- `ProdConfig` — PostgreSQL (requires `DATABASE_URL` env var), `DEBUG=False`.
- `TestConfig` — in-memory SQLite, bcrypt rounds set to `4` for speed, `TESTING=True`.
- Never hardcode config values in application code; read from the config object or env vars.

### CORS
Origins whitelisted: `localhost:4100`, `4200`, `4000`, `8000`. To add an origin, update `app.py` where blueprints are registered with `flask_cors`.

---

## Testing Standards

### Test Layout
```
tests/
├── conftest.py         # pytest fixtures: app, testapp, db, user
├── factories.py        # factory_boy model factories
├── test_models.py      # unit tests — models, no HTTP
├── test_authentication.py  # integration — /api/users endpoints
├── test_articles.py    # integration — /api/articles endpoints
├── test_profile.py     # integration — /api/profiles endpoints
└── test_config.py      # config tests
```

### Fixtures (conftest.py)
- `app` — creates a fresh app with `TestConfig`; scope is `function`.
- `db` — creates all tables, yields the DB, then drops everything. Always use `db` for model tests.
- `testapp` — WebTest `TestApp` wrapping the Flask app; use for HTTP-level tests.
- `user` — a `User()` helper object; call `.get()` to create and persist a user with a `UserProfile`.

### Factories (factories.py)
Use `UserFactory` to create test users without spelling out all fields:

```python
user = UserFactory(password='myprecious')
db.session.commit()
```

Add new factories here when adding new models. Always extend `BaseFactory`.

### Writing Model Tests
- Mark the class with `@pytest.mark.usefixtures('db')`.
- Create models directly (no HTTP); test persistence, relationships, and domain logic.
- Example pattern:

```python
@pytest.mark.usefixtures('db')
class TestMyModel:
    def test_something(self, user):
        u = user.get()
        obj = MyModel(u.profile, 'value')
        obj.save()
        assert obj.field == 'value'
```

### Writing Integration Tests
- Use `testapp` (WebTest) for HTTP; always assert on `resp.json` shape, not just status.
- Auth pattern — every test that needs a token must login first:

```python
resp = testapp.post_json(url_for('user.login_user'), {'user': {
    'email': user.email, 'password': 'myprecious'
}})
token = str(resp.json['user']['token'])
# then pass: headers={'Authorization': 'Token {}'.format(token)}
```

- Use `expect_errors=True` on requests expected to return 4xx, then assert `resp.status_int`.
- Use `url_for()` for all URLs — never hardcode `/api/...` strings in tests.

### What Must Be Tested
| Change | Required tests |
|---|---|
| New model | Unit tests in `test_models.py` for creation, relationships, domain methods |
| New endpoint | Integration test covering happy path + at least one error case |
| New serializer field | Integration test that the field appears in the response envelope |
| Auth-required endpoint | Test that a request without a token returns 401/422 |
| Bug fix | Regression test that fails before the fix and passes after |

### Running Tests

```bash
flask test                                          # full suite
python -m pytest tests/test_models.py -v           # one file
python -m pytest tests/test_articles.py::TestArticleViews::test_make_article -v  # one test
```

Always set env vars before running tests directly with pytest:

```bash
export CONDUIT_SECRET='something-really-secret'
export FLASK_APP=/path/to/autoapp.py
python -m pytest tests/ -v
```

---

## Database

- Dev: SQLite (`dev.db` in project root)
- Prod: PostgreSQL (`DATABASE_URL` env var)
- Test: in-memory SQLite (`TestConfig`) — recreated fresh for every test function
- Migrations: `flask db migrate` / `flask db upgrade` (Flask-Migrate/Alembic)
- Never edit migration files by hand; regenerate with `flask db migrate` after changing models.
