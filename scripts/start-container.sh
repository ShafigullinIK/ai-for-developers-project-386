#!/bin/bash
set -euo pipefail

stop_children() {
    if [[ -n ${web_pid:-} ]]; then
        kill -TERM "$web_pid" 2>/dev/null || true
        wait "$web_pid" || true
    fi
    kill -INT "$postgres_pid" 2>/dev/null || true
    wait "$postgres_pid" || true
}

if [[ -z ${DATABASE_URL:-} && -z ${POSTGRES_HOST:-} ]]; then
    export DJANGO_SECRET_KEY=${DJANGO_SECRET_KEY:-$(python -c 'from secrets import token_urlsafe; print(token_urlsafe(48))')}
    export POSTGRES_HOST="$PWD/.postgres"
    database_port=${POSTGRES_PORT:-5432}
    sh scripts/start-postgres.sh "$database_port" "" "$POSTGRES_HOST" &
    postgres_pid=$!
    trap stop_children EXIT
    trap 'exit 0' TERM INT

    deadline=$((SECONDS + 30))
    until pg_isready --host="$POSTGRES_HOST" --port="$database_port" --quiet; do
        if (( SECONDS >= deadline )) || ! kill -0 "$postgres_pid" 2>/dev/null; then
            echo "Embedded PostgreSQL failed to start." >&2
            exit 1
        fi
        sleep 0.2
    done
fi

python manage.py migrate --noinput
set -- gunicorn --bind "0.0.0.0:${PORT:-8000}" call_calendar.wsgi:application
if [[ -z ${postgres_pid:-} ]]; then
    exec "$@"
fi
"$@" &
web_pid=$!
wait -n "$postgres_pid" "$web_pid"
