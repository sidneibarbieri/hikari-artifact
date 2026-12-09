#!/usr/bin/env bash
# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
set -euo pipefail

SCRIPT_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
LOCAL_DIR=$(cd "$SCRIPT_DIR/.." && pwd)
source "$LOCAL_DIR/lib/compose.sh"
CTFD_URL=${CTFD_URL:-http://localhost:8000}
ADMIN_NAME=${ADMIN_NAME:-admin}
ADMIN_PASSWORD=${ADMIN_PASSWORD:-hikari_comp@2026}

compose() {
  hikari_compose -f "$COMPOSE_FILE" "$@"
}

kibana() {
  compose exec -T kibana curl -sS "$@"
}

elasticsearch() {
  compose exec -T elasticsearch curl -sS "$@"
}

extract_nonce() {
  grep -oE 'name="nonce"[^>]*value="[^"]+"' "$1" \
    | head -1 | sed -E 's/.*value="([^"]+)".*/\1/'
}

echo "== validate SIEM saved objects =="
dashboard=$(kibana \
  -H "kbn-xsrf: true" \
  "http://localhost:5601/hikari/kibana/api/saved_objects/dashboard/hikari-siem")
title=$(echo "$dashboard" | jq -r '.attributes.title // empty')
[[ "$title" == "HIKARI SIEM" ]] \
  || { echo "FAIL: HIKARI SIEM dashboard not found"; exit 1; }
panels=$(echo "$dashboard" | jq -r '.attributes.panelsJSON | fromjson | length')
[[ "$panels" -eq 10 ]] \
  || { echo "FAIL: dashboard has $panels panels, expected 10"; exit 1; }
echo "PASS: HIKARI SIEM dashboard has $panels panels"

orphan_count=$(kibana \
  -H "kbn-xsrf: true" \
  "http://localhost:5601/hikari/kibana/api/saved_objects/_find?type=dashboard&per_page=100" \
  | jq -r '[.saved_objects[] | select(.attributes.title | test("SOC Dashboard"; "i"))] | length')
[[ "$orphan_count" == "0" ]] \
  || { echo "FAIL: legacy SOC Dashboard still present ($orphan_count copies)"; exit 1; }
echo "PASS: no legacy SOC dashboards lingering"

objeto() {
  kibana -H "kbn-xsrf: true" "http://localhost:5601/hikari/kibana/api/saved_objects/$1/$2"
}

assert_titulo() {
  local titulo
  titulo=$(objeto "$1" "$2" | jq -r '.attributes.title // empty')
  [[ "$titulo" == "$3" ]] || { echo "FAIL: $1/$2 tem título '$titulo'"; exit 1; }
}

assert_titulo visualization siem-orientacao "Como usar este painel"
assert_titulo visualization siem-fontes-no-tempo "Eventos por fonte ao longo do tempo"
assert_titulo visualization siem-tabela-de-fontes "Eventos por fonte"
assert_titulo visualization siem-severidade-no-tempo "Severidade ao longo do tempo"
assert_titulo visualization siem-indicador-eventos "Eventos"
assert_titulo visualization siem-indicador-severidade "Severidade alta ou crítica"
assert_titulo visualization siem-indicador-falhas "Eventos negados"
assert_titulo visualization siem-mapa-de-horario "Atividade de usuários e hosts por hora (horário de Brasília)"
assert_titulo visualization siem-autenticacao-no-tempo "Eventos negados ao longo do tempo"
assert_titulo visualization siem-resultado-por-fonte "Aprovados e negados por fonte"
assert_titulo search siem-eventos-ecs "Eventos no padrão ECS"
assert_titulo search siem-eventos-qradar "Eventos exportados do QRadar"
echo "PASS: painel e buscas salvas presentes com os títulos atuais"

# O painel listava os valores mais frequentes de IP, processo, porta e URL, e
# esses valores eram flags. Só forma pode ser agrupada: fonte, severidade,
# resultado, hora e dia. A fonte só pelos nomes de identificador, porque nomes de
# regra também respondiam; o resultado só como aceito ou recusado, porque em uma
# fonte o campo carrega a ação do produto de defesa, e ela respondia um desafio.
visualizacoes=$(kibana -H "kbn-xsrf: true" \
  "http://localhost:5601/hikari/kibana/api/saved_objects/_find?type=visualization&per_page=100")
agrupados=$(echo "$visualizacoes" | jq -r '[.saved_objects[].attributes.visState | fromjson | .aggs[] | select(.type == "terms") | .params.field] | unique | join(",")')
[[ "$agrupados" == "dia_da_semana,event.dataset.keyword,event.outcome.keyword,event.severity_label.keyword,hora_do_dia" ]] \
  || { echo "FAIL: o painel agrupa valores de campos que podem ser respostas: $agrupados"; exit 1; }
sem_filtro=$(echo "$visualizacoes" | jq '[.saved_objects[].attributes.visState | fromjson | .aggs[] | select(.type == "terms" and (.params.field == "event.dataset.keyword" or .params.field == "event.outcome.keyword") and (.params.include // "") == "")] | length')
[[ "$sem_filtro" == "0" ]] \
  || { echo "FAIL: $sem_filtro agrupamento(s) por fonte ou resultado sem filtro de valores"; exit 1; }
antigas=$(echo "$visualizacoes" | jq '[.saved_objects[] | select(.id | test("^siem-(top|kpi|heatmap|ioc|process|fortinet|countries|src-dst|sources|severity-)"))] | length')
[[ "$antigas" == "0" ]] || { echo "FAIL: $antigas visualização(ões) do painel anterior continuam salvas"; exit 1; }
echo "PASS: o painel só agrupa por forma: fonte, severidade, resultado, hora e dia"

data_view=$(kibana \
  -H "kbn-xsrf: true" \
  "http://localhost:5601/hikari/kibana/api/data_views/data_view/competition1")
for field in "@timestamp" "source.ip" "destination.ip" "destination.port" "event.severity_label" "message"; do
  echo "$data_view" | jq -e --arg field "$field" \
    '[.data_view.fields[].name] | index($field) != null' >/dev/null \
    || { echo "FAIL: data view is missing field: $field"; exit 1; }
done
echo "PASS: SIEM data view exposes core hunting fields"

# O gerador do painel já recriou as visualizações com os nomes de coluna do
# appliance de origem no lugar dos nomes ECS: o painel ficava em branco sem
# erro nenhum. Nenhuma agregação pode ler esses nomes; a busca salva do QRadar e
# a nota de orientação os citam de propósito.
antigos=$(kibana -H "kbn-xsrf: true" \
  "http://localhost:5601/hikari/kibana/api/saved_objects/_find?type=visualization&per_page=100" \
  | jq '[.saved_objects[].attributes.visState | fromjson | .aggs[].params.field // empty | select(test("Threat Severity|Source IP|Destination IP|Destination Port|Detect Name|Fortinet Message"))] | length')
[[ "$antigos" == "0" ]] || { echo "FAIL: $antigos objeto(s) do painel usam campos que o índice não tem"; exit 1; }
echo "PASS: painel usa só campos que o índice tem"

# Os campos que o painel lê precisam existir no mapeamento desde a criação do
# índice: antes da primeira onda não há documento que os crie, e sem mapeamento
# a visão de dados os esconde e as fichas acusam campo inexistente.
mapeamento=$(elasticsearch "http://localhost:9200/competition1/_mapping")
for campo in source.ip destination.ip destination.port event.severity_label event.action; do
  echo "$mapeamento" | jq -e --arg campo "$campo" '.competition1.mappings.properties[$campo] != null' >/dev/null \
    || { echo "FAIL: o índice não mapeia $campo, que o painel lê"; exit 1; }
done
echo "PASS: o índice mapeia os campos que o painel lê desde a criação"

count=$(elasticsearch "http://localhost:9200/competition1/_count" | jq -r '.count')
[[ "$count" -gt 0 ]] \
  || { echo "FAIL: competition1 index has no events"; exit 1; }
echo "PASS: competition1 contains $count events"

echo "== validate authenticated dashboard route =="
cookie_jar=$(mktemp)
page=$(mktemp)
trap 'rm -f "$cookie_jar" "$page"' EXIT

curl -sS -c "$cookie_jar" -b "$cookie_jar" -o "$page" "$CTFD_URL/login"
nonce=$(extract_nonce "$page")
[[ -n "$nonce" ]] || { echo "FAIL: login nonce missing"; exit 1; }

code=$(curl -sS -c "$cookie_jar" -b "$cookie_jar" -o /dev/null -w '%{http_code}' \
  -X POST "$CTFD_URL/login" \
  --data-urlencode "name=$ADMIN_NAME" \
  --data-urlencode "password=$ADMIN_PASSWORD" \
  --data-urlencode "nonce=$nonce")
[[ "$code" == "302" ]] || { echo "FAIL: admin login returned $code"; exit 1; }

code=$(curl -sS -c "$cookie_jar" -b "$cookie_jar" \
  -o "$page" -w '%{http_code}' \
  "$CTFD_URL/hikari/kibana/app/dashboards")
[[ "$code" == "200" ]] \
  || { echo "FAIL: dashboard app route returned $code"; exit 1; }
grep -q "kbn-injected-metadata" "$page" \
  || { echo "FAIL: Kibana dashboard app did not render shell"; exit 1; }
echo "PASS: dashboard route is reachable through the authenticated gateway"
