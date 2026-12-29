#!/bin/sh
set -eu
export DJANGO_SETTINGS_MODULE="${DJANGO_SETTINGS_MODULE:-core.settings.prod}"
# Local demo opts in; production migrations should be a deliberate one-shot
# release step, not automatic for every container replica.
if [ "${MIGRATE_ON_STARTUP:-false}" = "true" ]; then
    python manage.py migrate --noinput
fi
python manage.py collectstatic --noinput
exec gunicorn --config gunicorn-cfg.py core.wsgi:application
