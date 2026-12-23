#!/bin/sh
set -eu
python manage.py migrate --noinput
python manage.py createcachetable
python manage.py collectstatic --noinput
python manage.py check
exec gunicorn wsgi:application --bind "0.0.0.0:${PORT:-8000}" --workers 1 --timeout 120
