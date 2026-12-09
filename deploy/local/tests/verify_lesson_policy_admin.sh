#!/usr/bin/env bash
# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
# A regra das soluções comentadas é escolhida no cartão da execução, antes da largada.
#
# Ela decide se o gabarito pode vazar durante a prova: competição fecha até o
# fim, treino abre ao custo dos pontos. Depois da largada a regra já foi
# anunciada e entra nos dados da pesquisa, então não muda mais.

set -euo pipefail

CTFD_URL=${CTFD_URL:-http://localhost:8000}
ADMIN_EMAIL=${ADMIN_EMAIL:-admin@hikari.local}
ADMIN_PASSWORD=${ADMIN_PASSWORD:-hikari_comp@2026}
SCRIPT_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
LOCAL_DIR=$(cd "$SCRIPT_DIR/.." && pwd)
source "$LOCAL_DIR/lib/compose.sh"
source "$SCRIPT_DIR/lib/execucao.sh"

stamp=$(date +%s)
admin_jar=$(mktemp)
pagina=$(mktemp)
trap 'rm -f "$admin_jar" "$pagina"' EXIT

politica() {
  hikari_mariadb -N -B -e "SELECT lesson_policy FROM hikari_competition_runs WHERE id=$1;" | tr -d '[:space:]'
}

curl -sS -c "$admin_jar" -b "$admin_jar" -o "$pagina" "$CTFD_URL/login"
curl -sS -c "$admin_jar" -b "$admin_jar" -o /dev/null -X POST "$CTFD_URL/login" \
  --data-urlencode "name=$ADMIN_EMAIL" --data-urlencode "password=$ADMIN_PASSWORD" \
  --data-urlencode "nonce=$(execucao_nonce_da_pagina "$pagina")"

encerrar_execucoes_abertas "$admin_jar"
chave="teste-aulas-$stamp"
modalidade=$(hikari_mariadb -N -B -e "SELECT value FROM config WHERE \`key\`='user_mode';" | tr -d '[:space:]')
execucao_acao "$admin_jar" "/admin/hikari/competitions" \
  --data-urlencode "key=$chave" --data-urlencode "name=Teste $chave" \
  --data-urlencode "scoring_mode=${modalidade:-teams}" \
  --data-urlencode "duration_hours=1" --data-urlencode "duration_minutes=0" > /dev/null
execucao=$(hikari_mariadb -N -B -e "SELECT id FROM hikari_competition_runs WHERE \`key\`='$chave';" | tr -d '[:space:]')
[[ -n "$execucao" ]] || { echo "FAIL: a execução de teste não foi criada"; exit 1; }

echo "== a execução nova nasce no modo competição =="
[[ "$(politica "$execucao")" == "after_end" ]] || { echo "FAIL: regra inicial $(politica "$execucao")"; exit 1; }
curl -sS -b "$admin_jar" -o "$pagina" "$CTFD_URL/admin/hikari/competitions"
grep -q "/admin/hikari/competitions/$execucao/lesson-policy" "$pagina" \
  || { echo "FAIL: o cartão em rascunho não oferece a regra das soluções"; exit 1; }
echo "PASS: rascunho com soluções só depois do encerramento, e o cartão oferece a troca"

echo "== no rascunho, a regra muda e um valor desconhecido é recusado =="
execucao_acao "$admin_jar" "/admin/hikari/competitions/$execucao/lesson-policy" \
  --data-urlencode "lesson_policy=during" > /dev/null
[[ "$(politica "$execucao")" == "during" ]] || { echo "FAIL: a regra não mudou para during"; exit 1; }
execucao_acao "$admin_jar" "/admin/hikari/competitions/$execucao/lesson-policy" \
  --data-urlencode "lesson_policy=sempre" > /dev/null
[[ "$(politica "$execucao")" == "during" ]] || { echo "FAIL: um valor desconhecido alterou a regra"; exit 1; }
echo "PASS: regra trocada antes da largada; valor desconhecido recusado"

echo "== depois da largada a regra fica =="
execucao_acao "$admin_jar" "/admin/hikari/competitions/$execucao/lesson-policy" \
  --data-urlencode "lesson_policy=after_end" > /dev/null
execucao_acao "$admin_jar" "/admin/hikari/competitions/$execucao/start" --data-urlencode "start_mode=now" > /dev/null
[[ "$(execucao_situacao "$execucao")" == "running" ]] || { echo "FAIL: a execução não largou"; exit 1; }
execucao_acao "$admin_jar" "/admin/hikari/competitions/$execucao/lesson-policy" \
  --data-urlencode "lesson_policy=during" > /dev/null
[[ "$(politica "$execucao")" == "after_end" ]] || { echo "FAIL: a regra mudou com a prova em andamento"; exit 1; }
echo "PASS: com a prova em andamento, a regra não muda"

encerrar_execucoes_abertas "$admin_jar"
