#!/bin/sh
set -e
cd "$(dirname "$0")"
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py createcachetable
python manage.py runserver 127.0.0.1:8000
