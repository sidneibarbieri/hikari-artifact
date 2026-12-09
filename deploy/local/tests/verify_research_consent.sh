#!/usr/bin/env bash
# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
# The research consent term, with HIKARI_RESEARCH_CONSENT=platform (default):
#   * registration without the box is refused and creates no account
#   * registration with the box records the accepted term version
#   * an account without acceptance meets the term page before any other page
#   * accepting on that page records it and sends the person where they were going

set -euo pipefail

CTFD_URL=${CTFD_URL:-http://localhost:8000}
SCRIPT_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
LOCAL_DIR=$(cd "$SCRIPT_DIR/.." && pwd)
source "$LOCAL_DIR/lib/compose.sh"

stamp=$(date +%s)$RANDOM
jar=$(mktemp); page=$(mktemp)
trap 'rm -f "$jar" "$page"' EXIT

consultar() {
  hikari_compose -f "$COMPOSE_FILE" exec -T db sh -c \
    "mariadb -uroot -p\"\$MARIADB_ROOT_PASSWORD\" ctfd -N -e \"$1\""
}

nonce_de() {
  python3 -c 'import re,sys; m=re.search(r"name=\"nonce\"[^>]*value=\"([^\"]+)\"", open(sys.argv[1]).read()); print(m.group(1) if m else "")' "$1"
}

curl -sS -c "$jar" -b "$jar" -o "$page" "$CTFD_URL/register"
grep -q 'name="hikari_termo_de_pesquisa"' "$page" \
  || { echo "FAIL: /register has no consent box"; exit 1; }
curl -sS -c "$jar" -b "$jar" -o /dev/null -X POST "$CTFD_URL/register" \
  --data-urlencode "name=sem_termo_$stamp" --data-urlencode "email=sem_termo_$stamp@hikari.local" \
  --data-urlencode "password=senha-$stamp" --data-urlencode "nonce=$(nonce_de "$page")"
[[ "$(consultar "SELECT COUNT(*) FROM users WHERE name='sem_termo_$stamp';")" == "0" ]] \
  || { echo "FAIL: registration without the box created an account"; exit 1; }
echo "PASS: registration without the box is refused"

curl -sS -c "$jar" -b "$jar" -o "$page" "$CTFD_URL/register"
curl -sS -c "$jar" -b "$jar" -o /dev/null -X POST "$CTFD_URL/register" \
  --data-urlencode "name=com_termo_$stamp" --data-urlencode "email=com_termo_$stamp@hikari.local" \
  --data-urlencode "password=senha-$stamp" --data-urlencode "nonce=$(nonce_de "$page")" \
  --data-urlencode "hikari_termo_de_pesquisa=aceito"
conta=$(consultar "SELECT id FROM users WHERE name='com_termo_$stamp';")
[[ -n "$conta" ]] || { echo "FAIL: registration with the box created no account"; exit 1; }
[[ "$(consultar "SELECT versao_do_termo FROM hikari_research_consents WHERE user_id=$conta;")" == "1" ]] \
  || { echo "FAIL: the accepted term version was not recorded"; exit 1; }
echo "PASS: registration with the box records term version 1"

consultar "DELETE FROM hikari_research_consents WHERE user_id=$conta;" >/dev/null
destino=$(curl -sS -b "$jar" -o /dev/null -w '%{redirect_url}' "$CTFD_URL/challenges")
[[ "$destino" == *"/hikari/termo"* ]] \
  || { echo "FAIL: an account without acceptance reached /challenges ($destino)"; exit 1; }
echo "PASS: an account without acceptance meets the term page first"

curl -sS -c "$jar" -b "$jar" -o "$page" "$CTFD_URL/hikari/termo?next=/challenges"
destino=$(curl -sS -c "$jar" -b "$jar" -o /dev/null -w '%{redirect_url}' -X POST \
  "$CTFD_URL/hikari/termo?next=/challenges" --data-urlencode "nonce=$(nonce_de "$page")" \
  --data-urlencode "hikari_termo_de_pesquisa=aceito")
[[ "$destino" == *"/challenges" ]] || { echo "FAIL: accepting did not continue to /challenges ($destino)"; exit 1; }
[[ "$(consultar "SELECT COUNT(*) FROM hikari_research_consents WHERE user_id=$conta;")" == "1" ]] \
  || { echo "FAIL: accepting on the term page recorded nothing"; exit 1; }
echo "PASS: accepting on the term page records it and continues"
