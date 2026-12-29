# Task Manager — deployment companion

Django portfolio application for an internal team. This repository is the deployment-oriented derivative of [Task Manager](https://github.com/MindDevastation/task-manager), with separate development and production settings. Staff manage tasks; regular workers can view and toggle only assigned tasks. This revision is a local hardening candidate, not a released or commercially deployed service.

## Local demo (validated)

Use Python 3.12 and an isolated environment:

```sh
python -m venv .venv
source .venv/bin/activate  # Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Copy `env.sample` to `.env` and set a long local-only secret: `python -c 'import secrets; print(secrets.token_urlsafe(48))'`. Never commit it. The `manage.py` default is `core.settings.dev`, deliberately SQLite-only; no PostgreSQL connection is selected by development credentials. `DEBUG` is off by default. Without a key, development generates one per process, so sessions do not survive restart.

```sh
python manage.py migrate --noinput
python manage.py collectstatic --noinput
python manage.py createsuperuser
python manage.py runserver 127.0.0.1:8000
```

Use `/admin/` to create a worker and task type, then create/assign a task. The historical fixture with publicly known demo-account credentials has been omitted from this main-review tree. Historical public commits retain it; never import those accounts into a public or production instance. The Docker ignore rule also excludes accidentally copied fixtures.

## Test and smoke checks

```sh
python manage.py test -v 2
python manage.py makemigrations --check --dry-run
python -m pip check
```

See `PORTFOLIO_AUDIT.md` for exact dated evidence. Tests use only synthetic data; production settings tests prohibit network and PostgreSQL connections.

## Local Docker configuration (candidate, unverified)

Copy `env.sample` to `.env` with a generated key, then `docker compose up --build`. The demo binds only 127.0.0.1:5085 and uses SQLite in a named data volume. `MIGRATE_ON_STARTUP=true` is set for the local compose demo. The image is nonroot; no migrations run during build. The old nginx config is retained for history and is not used by this compose file. Docker runtime was unavailable in the audit environment.

## Production configuration (HOLD — not deployed)

Set `DJANGO_SETTINGS_MODULE=core.settings.prod` in the process environment. WSGI and ASGI entrypoints default to that strict module. Required values are `SECRET_KEY` (random, at least 50 characters), `ALLOWED_HOSTS` (explicit host list), and `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_HOST`, `POSTGRES_DB_PORT`. The optional `POSTGRES_SSLROOTCERT` points to a trusted CA root file. The PostgreSQL connection requires TLS hostname and certificate verification (`verify-full`). It will not silently switch to SQLite or lower TLS security. `.env.sample` documents fields only; use authorized secret storage for a real deployment. Never upload actual credentials to Git.

`DEBUG` is always false in production. Secure cookies, HTTPS redirects and HSTS are enabled. Set `TRUST_PROXY_SSL_HEADER=true` **only** after verifying that the trusted reverse proxy strips and rewrites `X-Forwarded-Proto` (otherwise there is spoofing or redirect-loop risk). The default production email backend does not send emails; configure and verify a real mail backend before allowing password reset.

After authorized disposable PostgreSQL and backup/restore validation, a production release operator should explicitly run a one-shot migration using `DJANGO_SETTINGS_MODULE=core.settings.prod` before starting `sh entrypoint.sh`. The entrypoint does not automatically migrate unless explicitly configured. `render.yaml` is a legacy candidate; do not activate hosting, incur costs or deploy until the production and rights gates are passed. `build.sh` installs dependencies only; runtime collects static assets.

## Credits and remaining gates

AppSeed and Creative Tim UI starter/assets; preserve `LICENSE.md` and attribution. The license includes redistribution restrictions. No claim of rights to sell an original theme or every bundled asset. Production database connectivity, TLS, rollback, server/container build, dependency-wide security scan, actual email, complete authentication/admin permission/rate-limiting review, accessibility and browser QA remain unverified or require separate authorization.
