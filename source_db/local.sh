#!/bin/bash
# Manage only this project's PostgreSQL cluster.
set -euo pipefail
cd "$(dirname "$0")/.."
export PATH="${PG_BIN:-/Applications/Postgres.app/Contents/Versions/latest/bin}:$PATH"
export PGDATA="$PWD/data/postgres" PGUSER="$(id -un)" PGPORT=5433
unset PGHOSTADDR PGSERVICE PGOPTIONS
umask 077

start() {
    if [[ ! -f "$PGDATA/PG_VERSION" ]]; then
        mkdir -p "$PGDATA"
        initdb -D "$PGDATA" -E UTF8 --locale=C --auth-local=peer --auth-host=reject
    fi
    if ! pg_ctl status >/dev/null; then
        # A short socket path works even when the project path is long.
        mktemp -d /tmp/banking-pg.XXXXXXXX > "$PGDATA/socket-path"
        pg_ctl -l "$PGDATA/server.log" -o "-h '' -k $(cat "$PGDATA/socket-path") -p $PGPORT" -w start
    fi
}

case "${1:-}" in
    stop) pg_ctl -w stop; exit ;;
    status) pg_ctl status; exit ;;
    load) venv/bin/python -m data_generator.validate ;;
    start|check|sql) ;;
    *) echo "Usage: $0 {start|load|check|sql|status|stop}" >&2; exit 2 ;;
esac
start
export PGHOST="$(cat "$PGDATA/socket-path")"
export PGDATABASE=banking_source
if [[ "$(psql -XAt -d postgres -c "SELECT count(*) FROM pg_database WHERE datname='banking_source'")" = 0 ]]; then
    createdb banking_source
fi
case "$1" in
    load) psql -X -v ON_ERROR_STOP=1 -1 -f source_db/load.sql ;;
    check) psql -X -v ON_ERROR_STOP=1 -f source_db/check.sql ;;
    sql) shift; exec psql -X "$@" ;;
esac
