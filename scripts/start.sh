#!/bin/sh
# Container entrypoint: apply migrations, then serve.
set -e
alembic upgrade head
exec uvicorn app.main:create_app --factory --host 0.0.0.0 --port "${PORT:-8000}" \
    --proxy-headers --forwarded-allow-ips="*" --no-server-header --no-access-log
