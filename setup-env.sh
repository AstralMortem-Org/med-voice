#!/bin/sh
# Creates .env, or adds what is missing to an existing one. Never changes values that are already set.
# Usage: ./setup-env.sh med-voice.com
set -eu
cd "$(dirname "$0")"
umask 077
touch .env

add() {
    grep -q "^$1=." .env && return
    # Drop the line with an empty value, if there is one.
    grep -v "^$1=" .env >.env.new || true
    [ -z "$(tail -c1 .env.new)" ] || echo >>.env.new
    echo "$1=$2" >>.env.new
    mv .env.new .env
    echo "added $1"
}
key() { od -An -tx1 -N32 /dev/urandom | tr -d ' \n'; }

grep -q '^BASE_DOMAIN=.' .env || add BASE_DOMAIN "${1:?Usage: ./setup-env.sh med-voice.com}"
for name in BACKUP_PASSWORD DATA_ENCRYPTION_KEY POSTGRES_PASSWORD JWT_SECRET_KEY LANGFUSE_INTERNAL_KEY LANGFUSE_ADMIN_PASSWORD; do
    add "$name" "$(key)"
done
# An existing LANGFUSE_URL line, even an empty one, is the owner's choice.
if ! grep -q '^LANGFUSE_URL=' .env; then
    add COMPOSE_PROFILES langfuse
    add LANGFUSE_URL http://langfuse-web:3000
fi
add LANGFUSE_PUBLIC_KEY "pk-lf-$(key)"
add LANGFUSE_SECRET_KEY "sk-lf-$(key)"
echo "Keep copies of BACKUP_PASSWORD and DATA_ENCRYPTION_KEY from .env outside this server."
