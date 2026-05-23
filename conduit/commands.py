# -*- coding: utf-8 -*-
"""Click commands."""
import os
from glob import glob
from subprocess import call

import click
from flask import current_app
from flask.cli import with_appcontext
from werkzeug.exceptions import MethodNotAllowed, NotFound

HERE = os.path.abspath(os.path.dirname(__file__))
PROJECT_ROOT = os.path.join(HERE, os.pardir)
TEST_PATH = os.path.join(PROJECT_ROOT, 'tests')


@click.command()
def test():
    """Run the tests."""
    import pytest
    rv = pytest.main([TEST_PATH, '--verbose'])
    exit(rv)


@click.command()
@click.option('-f', '--fix-imports', default=False, is_flag=True,
              help='Fix imports using isort, before linting')
def lint(fix_imports):
    """Lint and check code style with flake8 and isort."""
    skip = ['requirements']
    root_files = glob('*.py')
    root_directories = [
        name for name in next(os.walk('.'))[1] if not name.startswith('.')]
    files_and_directories = [
        arg for arg in root_files + root_directories if arg not in skip]

    def execute_tool(description, *args):
        """Execute a checking tool with its arguments."""
        command_line = list(args) + files_and_directories
        click.echo('{}: {}'.format(description, ' '.join(command_line)))
        rv = call(command_line)
        if rv != 0:
            exit(rv)

    if fix_imports:
        execute_tool('Fixing import order', 'isort', '-rc')
    execute_tool('Checking code style', 'flake8')


@click.command()
def clean():
    """Remove *.pyc and *.pyo files recursively starting at current directory.

    Borrowed from Flask-Script, converted to use Click.
    """
    for dirpath, _, filenames in os.walk('.'):
        for filename in filenames:
            if filename.endswith('.pyc') or filename.endswith('.pyo'):
                full_pathname = os.path.join(dirpath, filename)
                click.echo('Removing {}'.format(full_pathname))
                os.remove(full_pathname)


@click.command()
@click.option('--output', '-o', default=None,
              help='Write summary to this file path instead of stdout')
@with_appcontext
def onboard(output):
    """Generate architecture summary, key files, and conventions for new team members."""
    lines = []

    def out(text=''):
        lines.append(text)

    out('=' * 70)
    out('CONDUIT (Flask RealWorld) — ONBOARDING GUIDE')
    out('=' * 70)
    out()

    out('OVERVIEW')
    out('-' * 70)
    out('A REST API implementing the RealWorld/Conduit spec: users, articles,')
    out('comments, tags, follows, and favorites.')
    out()

    out('TECH STACK')
    out('-' * 70)
    out('  Flask          — web framework + CLI (flask run / flask <cmd>)')
    out('  SQLAlchemy     — ORM (SQLite in dev/test, PostgreSQL in prod)')
    out('  Flask-Migrate  — Alembic-backed DB migrations')
    out('  Marshmallow    — request/response serialization & validation')
    out('  Flask-JWT-Extended — JWT auth (header prefix: Token, not Bearer)')
    out('  Flask-Bcrypt   — password hashing')
    out('  Flask-Caching  — response caching')
    out('  Flask-CORS     — CORS for localhost:4100/4200/4000/8000')
    out()

    out('DOMAIN MODULES  (conduit/<module>/)')
    out('-' * 70)
    domains = [
        ('user',     'Registration, login, get/update current user'),
        ('profile',  'User profiles, follow/unfollow'),
        ('articles', 'Articles, comments, favorites, tags, feed'),
    ]
    for name, desc in domains:
        out('  {:10s}  {}'.format(name + '/', desc))
    out()
    out('  Each module contains:')
    out('    models.py      — SQLAlchemy models')
    out('    views.py       — Flask blueprint + route handlers')
    out('    serializers.py — Marshmallow schemas (envelope wrapping)')
    out()

    out('KEY FILES')
    out('-' * 70)
    key_files = [
        ('autoapp.py',              'Entry point; calls create_app()'),
        ('conduit/app.py',          'App factory; wires extensions, blueprints, commands'),
        ('conduit/extensions.py',   'Extension instances (db, jwt, bcrypt, cache, cors, migrate)'),
        ('conduit/database.py',     'SurrogatePK mixin (int PK), reference_col() FK helper'),
        ('conduit/settings.py',     'DevConfig (SQLite), ProdConfig (PostgreSQL), TestConfig'),
        ('conduit/exceptions.py',   'InvalidUsage — raises JSON error responses'),
        ('conduit/commands.py',     'Click CLI commands registered to the app'),
        ('conduit/utils.py',        'JWT identity/payload helpers, current_identity'),
        ('tests/test_integration.py', 'Integration test suite (pytest)'),
        ('requirements/dev.txt',    'Dev dependencies'),
    ]
    col = max(len(f) for f, _ in key_files) + 2
    for path, desc in key_files:
        out('  {:{col}}  {}'.format(path, desc, col=col))
    out()

    out('CONVENTIONS')
    out('-' * 70)
    out('  Models')
    out('    - Extend SurrogatePK (auto int PK) and CRUDMixin (.create(),')
    out('      .update(), .save(), .delete())')
    out('    - Use reference_col("tablename") for FK columns')
    out()
    out('  Serialization')
    out('    - Marshmallow schemas use @pre_load / @post_dump to wrap/unwrap')
    out('      envelopes: {"user": {...}}, {"article": {...}}, etc.')
    out()
    out('  Authentication')
    out('    - Header:  Authorization: Token <jwt>')
    out('    - Decorator: @jwt_required  (from flask_jwt_extended)')
    out('    - Current user: current_identity  (from conduit/utils.py)')
    out()
    out('  Error handling')
    out('    - Raise InvalidUsage(message, status_code=422)')
    out('    - Response shape: {"errors": {"body": ["..."]}}'  )
    out()
    out('  Code style')
    out('    - flake8, max line length 120')
    out('    - Run: flask lint  |  flask lint --fix-imports')
    out()

    out('ENVIRONMENT VARIABLES')
    out('-' * 70)
    out('  CONDUIT_SECRET   — secret key (required)')
    out('  FLASK_APP        — path to autoapp.py')
    out('  FLASK_DEBUG      — set to 1 for dev')
    out('  DATABASE_URL     — PostgreSQL URL (prod only)')
    out()

    out('COMMON COMMANDS')
    out('-' * 70)
    out('  flask run --with-threads   Start dev server')
    out('  flask test                 Run test suite')
    out('  flask lint                 Check code style')
    out('  flask urls                 List all registered routes')
    out('  flask db migrate           Generate a new migration')
    out('  flask db upgrade           Apply pending migrations')
    out('  flask onboard              Print this guide')
    out()

    out('REGISTERED ROUTES')
    out('-' * 70)
    rules = sorted(current_app.url_map.iter_rules(), key=lambda r: r.rule)
    for rule in rules:
        methods = ','.join(sorted(m for m in rule.methods if m not in ('HEAD', 'OPTIONS')))
        out('  {:7s}  {}'.format(methods, rule.rule))
    out()

    out('=' * 70)

    summary = '\n'.join(lines)
    if output:
        with open(output, 'w') as f:
            f.write(summary + '\n')
        click.echo('Onboarding guide written to {}'.format(output))
    else:
        click.echo(summary)


@click.command()
@click.option('--url', default=None,
              help='Url to test (ex. /static/image.png)')
@click.option('--order', default='rule',
              help='Property on Rule to order by (default: rule)')
@with_appcontext
def urls(url, order):
    """Display all of the url matching routes for the project.

    Borrowed from Flask-Script, converted to use Click.
    """
    rows = []
    column_headers = ('Rule', 'Endpoint', 'Arguments')

    if url:
        try:
            rule, arguments = (
                current_app.url_map.bind('localhost')
                .match(url, return_rule=True))
            rows.append((rule.rule, rule.endpoint, arguments))
            column_length = 3
        except (NotFound, MethodNotAllowed) as e:
            rows.append(('<{}>'.format(e), None, None))
            column_length = 1
    else:
        rules = sorted(
            current_app.url_map.iter_rules(),
            key=lambda rule: getattr(rule, order))
        for rule in rules:
            rows.append((rule.rule, rule.endpoint, None))
        column_length = 2

    str_template = ''
    table_width = 0

    if column_length >= 1:
        max_rule_length = max(len(r[0]) for r in rows)
        max_rule_length = max_rule_length if max_rule_length > 4 else 4
        str_template += '{:' + str(max_rule_length) + '}'
        table_width += max_rule_length

    if column_length >= 2:
        max_endpoint_length = max(len(str(r[1])) for r in rows)
        max_endpoint_length = (
            max_endpoint_length if max_endpoint_length > 8 else 8)
        str_template += '  {:' + str(max_endpoint_length) + '}'
        table_width += 2 + max_endpoint_length

    if column_length >= 3:
        max_arguments_length = max(len(str(r[2])) for r in rows)
        max_arguments_length = (
            max_arguments_length if max_arguments_length > 9 else 9)
        str_template += '  {:' + str(max_arguments_length) + '}'
        table_width += 2 + max_arguments_length

    click.echo(str_template.format(*column_headers[:column_length]))
    click.echo('-' * table_width)

    for row in rows:
        click.echo(str_template.format(*row[:column_length]))
