#!/usr/bin/env bash
# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
# Verifies that a scheduled execution can have its start moved, in both
# directions, without passing through draft and without changing the duration.

set -euo pipefail

CTFD_URL=${CTFD_URL:-http://localhost:8000}
ADMIN_EMAIL=${ADMIN_EMAIL:-admin@hikari.local}
ADMIN_PASSWORD=${ADMIN_PASSWORD:-hikari_comp@2026}
SCRIPT_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
LOCAL_DIR=$(cd "$SCRIPT_DIR/.." && pwd)
source "$LOCAL_DIR/lib/compose.sh"
stamp=$(date +%s)
run_key="reschedule-${stamp}"

cookie_jar=$(mktemp)
page=$(mktemp)
trap 'rm -f "$cookie_jar" "$page"' EXIT

extract_nonce() {
  grep -oE 'name="nonce"[^>]*value="[^"]+"' "$1" \
    | head -1 | sed -E 's/.*value="([^"]+)".*/\1/'
}

campo_da_execucao() {
  hikari_mariadb -N \
    -e "SELECT $1 FROM hikari_competition_runs WHERE \`key\` = '$run_key';" \
    | tr -d '\r\n'
}

fetch() {
  curl -sS -c "$cookie_jar" -b "$cookie_jar" -o "$page" "$CTFD_URL$1"
}

post() {
  local caminho=$1; shift
  local argumentos=(--data-urlencode "nonce=$(extract_nonce "$page")")
  for par in "$@"; do argumentos+=(--data-urlencode "$par"); done
  curl -sS -c "$cookie_jar" -b "$cookie_jar" -o /dev/null -w '%{http_code}' \
    -X POST "$CTFD_URL$caminho" "${argumentos[@]}"
}

fetch /login
code=$(post /login "name=$ADMIN_EMAIL" "password=$ADMIN_PASSWORD")
[[ "$code" == "302" ]] || { echo "FAIL: admin login returned $code"; exit 1; }

# A previous local run of this test may have left its execution scheduled, and
# only one execution controls the installation at a time. An operator-owned
# execution is never touched: the test refuses to run instead.
fetch /admin/hikari/competitions
pendente=$(hikari_mariadb -N -e "SELECT id, \`key\` FROM hikari_competition_runs WHERE status IN ('scheduled','running','paused') ORDER BY id DESC LIMIT 1;" | tr -d '\r')
if [[ -n "$pendente" ]]; then
  IFS=$'\t' read -r pendente_id pendente_key <<< "$pendente"
  [[ "$pendente_key" == reschedule-* ]] \
    || { echo "FAIL: execução ativa '$pendente_key' impede o teste"; exit 1; }
  post "/admin/hikari/competitions/$pendente_id/cancel" >/dev/null
  fetch /admin/hikari/competitions
fi

code=$(post /admin/hikari/competitions "key=$run_key" "name=Reschedule $stamp" \
  "scoring_mode=teams" "duration_hours=4" "duration_minutes=0")
[[ "$code" == "302" ]] || { echo "FAIL: create run returned $code"; exit 1; }

run_id=$(campo_da_execucao id)
[[ -n "$run_id" ]] || { echo "FAIL: created run was not persisted"; exit 1; }

fetch /admin/hikari/competitions
code=$(post "/admin/hikari/competitions/$run_id/schedule" "starts_at=2099-01-01T14:00")
[[ "$code" == "302" ]] || { echo "FAIL: schedule returned $code"; exit 1; }
[[ "$(campo_da_execucao status)" == "scheduled" ]] || { echo "FAIL: run is not scheduled"; exit 1; }

# The control has to be reachable from the scheduled state. Before this test
# existed, moving the start meant reverting to draft and scheduling again.
fetch /admin/hikari/competitions
grep -q "Deslocamento do início em minutos" "$page" \
  || { echo "FAIL: start reschedule control missing while scheduled"; exit 1; }
grep -q "Positivo adia, negativo antecipa" "$page" \
  || { echo "FAIL: start reschedule guidance missing"; exit 1; }

esperado() {
  hikari_mariadb -N -e "SELECT TIMESTAMPDIFF(MINUTE, starts_at, ends_at) FROM hikari_competition_runs WHERE \`key\` = '$run_key';" | tr -d '\r\n'
}

inicio_antes=$(campo_da_execucao "CAST(UNIX_TIMESTAMP(starts_at) AS SIGNED)")

code=$(post "/admin/hikari/competitions/$run_id/reschedule" "reschedule_minutes=45")
[[ "$code" == "302" ]] || { echo "FAIL: postpone returned $code"; exit 1; }
inicio_depois=$(campo_da_execucao "CAST(UNIX_TIMESTAMP(starts_at) AS SIGNED)")
[[ $((inicio_depois - inicio_antes)) -eq 2700 ]] \
  || { echo "FAIL: postpone moved the start by $((inicio_depois - inicio_antes))s, expected 2700"; exit 1; }
[[ "$(esperado)" == "240" ]] || { echo "FAIL: postpone changed the duration to $(esperado)min"; exit 1; }
[[ "$(campo_da_execucao status)" == "scheduled" ]] \
  || { echo "FAIL: postpone left the run in $(campo_da_execucao status)"; exit 1; }

# CTFd's own window has to follow, or the platform would open at the old time.
janela=$(hikari_mariadb -N -e "SELECT value FROM config WHERE \`key\` = 'start';" | tr -d '\r\n')
[[ "$janela" == "$inicio_depois" ]] \
  || { echo "FAIL: CTFd window kept $janela while the run starts at $inicio_depois"; exit 1; }

fetch /admin/hikari/competitions
code=$(post "/admin/hikari/competitions/$run_id/reschedule" "reschedule_minutes=-45")
[[ "$code" == "302" ]] || { echo "FAIL: bring forward returned $code"; exit 1; }
[[ "$(campo_da_execucao "CAST(UNIX_TIMESTAMP(starts_at) AS SIGNED)")" == "$inicio_antes" ]] \
  || { echo "FAIL: bring forward did not restore the original start"; exit 1; }

# Guard rails: the same shape the deadline adjustment already enforces.
for invalido in 7 0 485 -9999; do
  fetch /admin/hikari/competitions
  post "/admin/hikari/competitions/$run_id/reschedule" "reschedule_minutes=$invalido" >/dev/null
  [[ "$(campo_da_execucao "CAST(UNIX_TIMESTAMP(starts_at) AS SIGNED)")" == "$inicio_antes" ]] \
    || { echo "FAIL: reschedule accepted $invalido minutes"; exit 1; }
done

# Bringing the start into the past is what "Iniciar" is for, and must be
# refused. The 2099 schedule above can never reach the past, so this case
# needs an execution that starts soon.
proximo=$(date -v+20M '+%Y-%m-%dT%H:%M' 2>/dev/null || date -d '+20 minutes' '+%Y-%m-%dT%H:%M')
fetch /admin/hikari/competitions
post "/admin/hikari/competitions/$run_id/revert" >/dev/null
fetch /admin/hikari/competitions
post "/admin/hikari/competitions/$run_id/schedule" "starts_at=$proximo" >/dev/null
[[ "$(campo_da_execucao status)" == "scheduled" ]] || { echo "FAIL: near-term schedule failed"; exit 1; }
inicio_proximo=$(campo_da_execucao "CAST(UNIX_TIMESTAMP(starts_at) AS SIGNED)")
fetch /admin/hikari/competitions
post "/admin/hikari/competitions/$run_id/reschedule" "reschedule_minutes=-30" >/dev/null
[[ "$(campo_da_execucao "CAST(UNIX_TIMESTAMP(starts_at) AS SIGNED)")" == "$inicio_proximo" ]] \
  || { echo "FAIL: reschedule moved the start into the past"; exit 1; }

fetch /admin/hikari/competitions
post "/admin/hikari/competitions/$run_id/cancel" >/dev/null
[[ "$(campo_da_execucao status)" == "cancelled" ]] || { echo "FAIL: cleanup did not cancel the run"; exit 1; }

# A run that is not scheduled has no start to move.
fetch /admin/hikari/competitions
grep -q "/admin/hikari/competitions/$run_id/reschedule" "$page" \
  && { echo "FAIL: reschedule control still offered after cancelling"; exit 1; }

echo "PASS: o início de uma execução agendada se move nos dois sentidos, com a duração preservada"
