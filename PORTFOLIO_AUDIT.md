# Deployment companion audit — 29 December 2026

Scope: `MindDevastation/task-manager-deploy`, exact develop base `e7c05149f5a949de856b869a10b656d282691cea`; local `dev/portfolio-task-manager-deploy-hardening`. This derivative was matched semantically to the original `task-manager` (develop `e6b625a83e9da0d9b79712d254b764e51a814896`); models, route names and view behavior were compared before reusing the verified upstream hardening changes. Deploy has a distinct settings package and PostgreSQL configuration: those were adapted independently rather than copied from the SQLite-only original. No production data or external DB was used.

## Verified changes

- Ported scoped staff/worker access control, dashboard/task priority/status/search filtering, valid task delete reverse, private worker details and correct POST status test. Removed duplicate `home-app` namespace and inaccessible management links.
- Split environment explicit: manage defaults to local-only SQLite dev; WSGI/ASGI default to production; `core.settings.prod` fails closed on blank/weak secret, missing/wildcard hosts, blank/placeholder PostgreSQL credentials and missing/invalid port. No SQLite fallback in production. Development ignores PostgreSQL config instead of silently connecting.
- PostgreSQL TLS `verify-full` preserves encryption while requiring certificate+hostname verification; optional CA path. No automatic downgrade. Explicit proxy trust, HTTPS redirect/secure cookies/HSTS; production password-reset tokens are no longer logged by default. Error logging no longer writes to unmanaged app file.
- Docker candidate uses nonroot Python 3.12, excludes env/fixture/database files, removes build-time migration and reload, supplies named local data volume and loopback bind. Actual container runtime unavailable. Entry startup's migration is explicit opt-in (local demo) rather than each production replica; static files at startup; PORT config supports deployment candidate. Render remains inactive.
- Django 4.2 unsupported since 7 April 2026, upgraded to tested LTS 5.2.20 (official https://www.djangoproject.com/download/). h11 0.14.0 affected by CVE-2025-43859; pinned fixed 0.16.0 (maintainer advisory https://github.com/python-hyper/h11/security/advisories/GHSA-vqfr-h8mv-ghfj). No claim of complete security scan. Official production settings reference: https://docs.djangoproject.com/en/5.2/howto/deployment/checklist/ .

## Test evidence

- Python 3.12.16, exact original pinned dependencies including Django 4.2: default `manage.py check` exit 1 (KeyError missing SECRET_KEY); explicit `DJANGO_SETTINGS_MODULE=core.settings.dev` original suite 12/12 PASS with duplicate namespace warning.
- 12 imported access regression cases on untouched deploy base: exit 1, 13 failed assertions/subcases and 2 errors; unauthorized status toggle modified synthetic DB, dashboard/worker detail raised exceptions. This reproduces original source findings.
- Local access checkpoint `5111c3533d1866f0790145612482a4cf23a8809b`: 24/24 PASS on Django 4.2, no namespace warning.
- Pinned Django 5.2.20 + h11 0.16.0: final 32/32 PASS, all synthetic. Eight split-config tests cover missing/weak key, invalid hosts, each missing DB setting, bad port, TLS setup, dev SQLite isolation, ASGI/WSGI production import, default WSGI failure without key. Fresh child processes mock socket connection and psycopg2 connect to reject any network/database attempt. PostgreSQL backend imported and `connections['default'].connection is None` confirmed.
- `makemigrations --check --dry-run` → no changes. `pip check` → no broken requirements. `sh -n entrypoint.sh`, `bash -n build.sh` PASS. Compose/Render YAML parsed as mappings, not schema/container verified.
- Production `check --deploy` under synthetic environment with network disabled: no fatal errors; two warnings W005 and W021 remain for HSTS subdomains/preload (domain-wide HTTPS and control unverified, not silently set). Actual TLS handshake and PG transactions NOT_RUN.
- Exact local shell entrypoint smoke: loopback temporary SQLite; migrated initial schema, collected 644 static files; Gunicorn `/accounts/login/` HTTP 200, `/tasks/` 302 to correct login, CSS 200; graceful process cleanup exit 0. Separate Uvicorn/h11 ASGI loopback after upgrade: login 200 and tasks 302; process terminated, temporary SQLite removed.
- `docker`, `podman`, `postgres`, `initdb`, `pg_ctl`, `psql` not available in environment; Docker build/compose, external or disposable PostgreSQL runtime & certificate validation NOT_RUN, no installs/paid resources requested. No publication/deployment or remote Git push. Remote write previously returned 403 on source repo; do not bypass.

## Production decision: HOLD

Source code/README and local demo suitable for portfolio review. This is not commercial-ready production. Required independent review includes real authorized disposable Postgres with verify-full trusted CA, migration and rollback/backup restore; image build/container permissions; proxy HTTPS/security headers and rate limits; authentication/registration/logout, admin permission and password reset email; dependency vulnerability scan and upstream asset rights; operational and browser accessibility QA. No real client orders, revenue, hosting or rollout. Existing AppSeed/Creative Tim licensing/attribution preserved; commercial redistribution of this derivative/theme/assets remains unverified.

## Main-review safety note

The final local main-review tree omits the existing demo fixture (20 synthetic workers, including 3 staff and 1 superuser, all using example-domain emails and known demo credentials). The parent public develop history is preserved, so historical records remain public; no credentials are added to the current default tree. The supported demo uses newly created user accounts. This is not a secret-rotation or history-purge operation.
