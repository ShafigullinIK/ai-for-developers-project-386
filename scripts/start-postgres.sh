#!/bin/sh
set -eu

storage_dir="$PWD/.postgres"
data_dir="$storage_dir/data"

if [ ! -d "$data_dir" ]; then
    mkdir -p "$storage_dir"
    pending_dir=$(mktemp -d "$storage_dir/init.XXXXXX")
    trap 'rm -rf "$pending_dir"' EXIT
    trap 'exit 1' HUP INT TERM

    printf '%s\n' call_calendar | initdb -D "$pending_dir" \
        --username=call_calendar --encoding=UTF8 --auth=scram-sha-256 --pwfile=/dev/stdin
    printf '%s\n' 'CREATE DATABASE call_calendar;' | postgres --single -D "$pending_dir" postgres
    mv "$pending_dir" "$data_dir"

    trap - EXIT HUP INT TERM
fi

exec postgres -D "$data_dir" -h 127.0.0.1 -p "${POSTGRES_PORT:-5432}" -k '' -c lc_messages=C
