#!/bin/sh
# Encrypted backups of the database and recordings. Settings: PG* or DATABASE_URL, RESTIC_*, BACKUP_CRON.
set -eu -o pipefail

run() {
    restic cat config >/dev/null 2>&1 || restic init
    restic backup --host medvoice --tag database --stdin-filename medvoice.sql \
        --stdin-from-command -- pg_dump --no-owner --no-table-access-method ${DATABASE_URL:+"--dbname=$DATABASE_URL"}
    # The recordings come second, so every recording in the database dump is among them.
    restic backup --host medvoice --tag media /data/media
    restic forget --host medvoice --group-by host,tags --prune \
        --keep-daily 7 --keep-weekly 4 --keep-monthly 6
    restic check
    touch /tmp/last-backup
    echo "Backup finished"
}

# Only into a new, empty system: existing tables make the whole restore fail without changes.
restore() {
    restic dump --host medvoice --tag database latest medvoice.sql |
        grep -vE '^(CREATE SCHEMA tde;|CREATE EXTENSION IF NOT EXISTS pg_tde |COMMENT ON EXTENSION pg_tde )' |
        psql --quiet --single-transaction -v ON_ERROR_STOP=1 ${DATABASE_URL:+"--dbname=$DATABASE_URL"} >/dev/null
    restic restore latest --host medvoice --tag media --target /
    echo "Restore finished"
}

case "$1" in
run | restore) "$1" ;;
schedule)
    [ -d /data/media ] || install -d -o 1000 -g 1000 /data/media
    backup run || echo "Backup FAILED"
    echo "${BACKUP_CRON:-0 3 * * *} backup run >/proc/1/fd/1 2>&1 || echo 'Backup FAILED' >/proc/1/fd/1" | crontab -
    exec crond -f
    ;;
*) exec restic "$@" ;;
esac
