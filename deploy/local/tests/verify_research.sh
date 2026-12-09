#!/usr/bin/env bash
# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
# Asserts that the researcher surface is reachable to admins and returns
# both the HTML dashboard and the JSONL export. Validates beyond HTTP 200
# by checking that the rendered HTML contains the expected sections and
# that the export body is valid JSONL whose first line parses as JSON.

set -euo pipefail

CTFD_URL=${CTFD_URL:-http://localhost:8000}
ADMIN_EMAIL=${ADMIN_EMAIL:-admin@hikari.local}
ADMIN_PASSWORD=${ADMIN_PASSWORD:-hikari_comp@2026}
SCRIPT_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
LOCAL_DIR=$(cd "$SCRIPT_DIR/.." && pwd)
source "$LOCAL_DIR/lib/compose.sh"

# A chave de uma execução que de fato recebeu feedback. A chave em vigor na
# configuração muda sempre que outro teste inicia uma execução, e filtrar por ela
# reprovaria o export por um motivo que não tem nada a ver com o export.
# O export se limita a uma execução por desenho: pesquisa é por edição. Filtrar
# por tipo de evento sem dizer a execução usa a corrente, que muda sempre que
# outro teste inicia uma, e pode não ter aquele tipo de evento.
# A superfície de pesquisa só conta atividade de competidores, então a chave
# precisa ter atividade de uma conta de competidor, não de quem administra.
competition_key_with_event() {
  local condicao=${1:+"AND a.event_type = '$1'"}
  hikari_compose exec -T db mariadb -N -u"$HIKARI_DB_USER" -p"$HIKARI_DB_PASSWORD" "$HIKARI_DB_NAME" \
    -e "SELECT a.competition_key FROM hikari_activity a JOIN users u ON u.id = a.actor_id
        WHERE u.type = 'user' $condicao ORDER BY a.id DESC LIMIT 1;" \
    | tr -d '\r\n'
}

competition_key_with_feedback() {
  hikari_compose exec -T db mariadb -N -u"$HIKARI_DB_USER" -p"$HIKARI_DB_PASSWORD" "$HIKARI_DB_NAME" \
    -e "SELECT competition_key FROM hikari_feedback_responses ORDER BY id DESC LIMIT 1;" \
    | tr -d '\r\n'
}

cookie_jar=$(mktemp)
trap 'rm -f "$cookie_jar" /tmp/hikari-research-*' EXIT

page=/tmp/hikari-research-login.html
curl -sS -c "$cookie_jar" -b "$cookie_jar" -o "$page" "$CTFD_URL/login"
nonce=$(grep -oE 'name="nonce"[^>]*value="[^"]+"' "$page" \
  | head -1 | sed -E 's/.*value="([^"]+)".*/\1/')
code=$(curl -sS -c "$cookie_jar" -b "$cookie_jar" -o /dev/null -w '%{http_code}' \
  -X POST "$CTFD_URL/login" \
  --data-urlencode "name=$ADMIN_EMAIL" \
  --data-urlencode "password=$ADMIN_PASSWORD" \
  --data-urlencode "nonce=$nonce")
[[ "$code" == "302" ]] || { echo "admin login returned $code"; exit 1; }
echo "PASS: admin authenticated"

dashboard=/tmp/hikari-research-dashboard.html
code=$(curl -sS -c "$cookie_jar" -b "$cookie_jar" -o "$dashboard" \
  -w '%{http_code}' "$CTFD_URL/admin/hikari/research")
[[ "$code" == "200" ]] \
  || { echo "FAIL: dashboard returned $code"; exit 1; }
echo "PASS: /admin/hikari/research returned 200"

# Content-level assertions: the rendered page contains the metric block,
# filter controls, and structured sections.
grep -q "Análise científica" "$dashboard" \
  || { echo "FAIL: dashboard heading missing"; exit 1; }
grep -q "Total de eventos" "$dashboard" \
  || { echo "FAIL: dashboard missing total events metric"; exit 1; }
grep -q "Aplicar filtros" "$dashboard" \
  || { echo "FAIL: dashboard missing filter controls"; exit 1; }
grep -q "Eventos por tipo" "$dashboard" \
  || { echo "FAIL: dashboard missing events-by-type section"; exit 1; }
grep -q "Eventos recentes" "$dashboard" \
  || { echo "FAIL: dashboard missing recent events section"; exit 1; }
grep -q "Respostas do questionário" "$dashboard" \
  || { echo "FAIL: dashboard missing feedback summary"; exit 1; }
grep -q "Médias do questionário" "$dashboard" \
  || { echo "FAIL: dashboard missing feedback metrics section"; exit 1; }
grep -q "Panorama do feedback" "$dashboard" \
  || { echo "FAIL: dashboard missing feedback overview"; exit 1; }
grep -q "Participantes com resposta" "$dashboard" \
  || { echo "FAIL: dashboard missing feedback coverage"; exit 1; }
grep -q "Status por equipe" "$dashboard" \
  || { echo "FAIL: dashboard missing team feedback status"; exit 1; }
grep -q "Exportar feedback desta competição" "$dashboard" \
  || { echo "FAIL: dashboard missing competition feedback export"; exit 1; }
grep -q "Padrão de submissões" "$dashboard" \
  || { echo "FAIL: dashboard missing submission-pattern section"; exit 1; }
grep -q "Postura de submissão por equipe" "$dashboard" \
  || { echo "FAIL: dashboard missing team posture section"; exit 1; }
grep -q "Profundidade de hunting" "$dashboard" \
  || { echo "FAIL: dashboard missing Kibana hunting depth section"; exit 1; }
if grep -q "A new CTFd version is available" "$dashboard"; then
  echo "FAIL: admin dashboard still renders the upstream version banner"
  exit 1
fi
echo "PASS: dashboard rendered with all expected sections"

export_file=/tmp/hikari-research-export.jsonl
activity_key=$(competition_key_with_event "")
[[ -n "$activity_key" ]] || { echo "FAIL: no activity exists to export"; exit 1; }
code=$(curl -sS -c "$cookie_jar" -b "$cookie_jar" -o "$export_file" \
  -w '%{http_code}' "$CTFD_URL/admin/hikari/research/export.jsonl?competition_key=$activity_key")
[[ "$code" == "200" ]] \
  || { echo "FAIL: export returned $code"; exit 1; }

line_count=$(wc -l < "$export_file" | tr -d '[:space:]')
if [[ "$line_count" -lt 1 ]]; then
  echo "FAIL: export contained 0 lines; activity log is empty?"
  exit 1
fi

# Validate the first line is well-formed JSON with the activity record shape.
head -1 "$export_file" | jq -e '.event_type and .occurred_at' >/dev/null \
  || { echo "FAIL: first export line is not a valid activity record"; head -3 "$export_file"; exit 1; }
echo "PASS: JSONL export has $line_count parseable records (sample line valid)"

feedback_file=/tmp/hikari-research-feedback.jsonl
competition_key=$(competition_key_with_feedback)
[[ -n "$competition_key" ]] \
  || { echo "FAIL: no feedback response exists to filter by; verify_feedback.sh must run first"; exit 1; }
code=$(curl -sS -c "$cookie_jar" -b "$cookie_jar" -o "$feedback_file" \
  -w '%{http_code}' "$CTFD_URL/admin/hikari/research/feedback.jsonl?competition_key=$competition_key")
[[ "$code" == "200" ]] \
  || { echo "FAIL: feedback export returned $code"; exit 1; }
feedback_lines=$(wc -l < "$feedback_file" | tr -d '[:space:]')
if [[ "$feedback_lines" -lt 1 ]]; then
  echo "FAIL: filtered feedback export contained 0 lines"
  exit 1
fi
head -1 "$feedback_file" | jq -e --arg key "$competition_key" '.competition_key == $key and .payload' >/dev/null \
  || { echo "FAIL: filtered feedback export has wrong shape"; head -3 "$feedback_file"; exit 1; }
echo "PASS: competition feedback export has $feedback_lines parseable records"

filtered_file=/tmp/hikari-research-export-filtered.jsonl
login_key=$(competition_key_with_event "user.login")
[[ -n "$login_key" ]] || { echo "FAIL: no user.login activity exists to filter by"; exit 1; }
code=$(curl -sS -c "$cookie_jar" -b "$cookie_jar" -o "$filtered_file" \
  -w '%{http_code}' "$CTFD_URL/admin/hikari/research/export.jsonl?competition_key=$login_key&event_type=user.login")
[[ "$code" == "200" ]] \
  || { echo "FAIL: filtered export returned $code"; exit 1; }
head -1 "$filtered_file" | jq -e '.event_type == "user.login"' >/dev/null \
  || { echo "FAIL: filtered export returned another event type"; head -3 "$filtered_file"; exit 1; }
echo "PASS: filtered export returns matching event records"

echo
echo "Research surface verified."
