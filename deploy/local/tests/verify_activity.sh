#!/usr/bin/env bash
# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
# Drives a real admin login and asserts an activity record reached both the
# relational store (read via CTFd's own SQL container) and the Elasticsearch
# index 'hikari-activity'. Proves the full path: HTTP -> after_request hook
# -> DB + Kafka -> Logstash -> Elasticsearch.

set -euo pipefail

CTFD_URL=${CTFD_URL:-http://localhost:8000}
ADMIN_EMAIL=${ADMIN_EMAIL:-admin@hikari.local}
ADMIN_PASSWORD=${ADMIN_PASSWORD:-hikari_comp@2026}
SCRIPT_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
LOCAL_DIR=$(cd "$SCRIPT_DIR/.." && pwd)
source "$LOCAL_DIR/lib/compose.sh"

cookie_jar=$(mktemp)
trap 'rm -f "$cookie_jar"' EXIT

elasticsearch_get() {
  local path=$1
  hikari_compose exec -T elasticsearch \
    curl -sS "http://localhost:9200/$path"
}

before=$(date -u +%Y-%m-%dT%H:%M:%SZ)
echo "marker timestamp: $before"

login_page=$(mktemp)
curl -sS -c "$cookie_jar" -b "$cookie_jar" -o "$login_page" "$CTFD_URL/login"
nonce=$(grep -oE 'name="nonce"[^>]*value="[^"]+"' "$login_page" \
  | head -1 | sed -E 's/.*value="([^"]+)".*/\1/')
rm -f "$login_page"
[[ -n "$nonce" ]] || { echo "no nonce on /login"; exit 1; }

status=$(curl -sS -c "$cookie_jar" -b "$cookie_jar" \
  -o /dev/null -w '%{http_code}' \
  -X POST "$CTFD_URL/login" \
  --data-urlencode "name=$ADMIN_EMAIL" \
  --data-urlencode "password=$ADMIN_PASSWORD" \
  --data-urlencode "nonce=$nonce")
[[ "$status" == "302" ]] || { echo "login returned $status (expected 302)"; exit 1; }
echo "login submitted (status 302)"

echo "checking relational store ..."
db_query='SELECT COUNT(*) FROM hikari_activity WHERE event_type='\''user.login'\'' AND occurred_at >= '\'"$before"\'';'
db_hits=$(hikari_compose exec -T db \
  mariadb -u"$HIKARI_DB_USER" -p"$HIKARI_DB_PASSWORD" "$HIKARI_DB_NAME" -N -B -e "$db_query")
db_hits=${db_hits//[[:space:]]/}
if [[ "$db_hits" -lt 1 ]]; then
  echo "FAIL: no user.login row found in hikari_activity since $before"
  exit 1
fi
echo "PASS: $db_hits row(s) in hikari_activity for user.login since marker"

echo "polling Elasticsearch hikari-activity index ..."
deadline=$((SECONDS + 30))
es_hits=0
while (( SECONDS < deadline )); do
  resp=$(elasticsearch_get "hikari-activity/_search?q=event_type:user.login&size=1")
  es_hits=$(echo "$resp" | jq -r '.hits.total.value // 0')
  if [[ "$es_hits" -ge 1 ]]; then
    break
  fi
  sleep 2
done
if [[ "$es_hits" -lt 1 ]]; then
  echo "FAIL: hikari-activity index has no user.login document"
  elasticsearch_get "hikari-activity/_search?size=1" | jq .
  exit 1
fi
echo "PASS: hikari-activity index has $es_hits user.login document(s)"

# A carga de cada evento é livre: o Kibana manda "now-1y/d" em um filtro de tempo
# e o rótulo de um filtro que não é de tempo no mesmo campo. Se o índice inferir
# data a partir do primeiro documento, os seguintes são recusados e a telemetria
# de pesquisa se perde sem que ninguém veja.
tipo_gte=$(elasticsearch_get "hikari-activity/_mapping/field/payload.kibana.time_range_gte" \
  | jq -r '..|objects|select(has("time_range_gte")).time_range_gte.type // empty' | head -1)
if [[ -n "$tipo_gte" && "$tipo_gte" != "keyword" ]]; then
  echo "FAIL: payload.kibana.time_range_gte está mapeado como $tipo_gte; o Kibana envia texto livre"
  exit 1
fi
echo "PASS: a carga da telemetria é indexada como texto exato (${tipo_gte:-ainda sem campo})"

recusados=$(hikari_compose logs --since 10m logstash 2>/dev/null \
  | grep -c "Could not index event to Elasticsearch" || true)
if [[ "$recusados" -gt 0 ]]; then
  echo "FAIL: o Elasticsearch recusou $recusados evento(s) de atividade nos últimos 10 minutos"
  exit 1
fi
echo "PASS: nenhum evento de atividade recusado pelo Elasticsearch"

echo
echo "Activity logging end-to-end verified."
