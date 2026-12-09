#!/usr/bin/env bash
# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
# Realização e apoio são da edição, e aparecem onde o público olha.
#
# Um evento de Estado mostra quem promove e quem apoia. O operador preenche os
# nomes no cartão da execução; a capa, o placar ao vivo e o pódio os exibem, e
# um nome longo demais volta com a explicação em vez de ser cortado.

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

consultar() {
  hikari_mariadb -N -B -e "$1"
}

curl -sS -c "$admin_jar" -b "$admin_jar" -o "$pagina" "$CTFD_URL/login"
curl -sS -c "$admin_jar" -b "$admin_jar" -o /dev/null -X POST "$CTFD_URL/login" \
  --data-urlencode "name=$ADMIN_EMAIL" --data-urlencode "password=$ADMIN_PASSWORD" \
  --data-urlencode "nonce=$(execucao_nonce_da_pagina "$pagina")"

echo "== a execução guarda realização e apoio =="
execucao=$(iniciar_execucao_de_teste "$admin_jar" "teste-creditos-$stamp")
codigo=$(execucao_acao "$admin_jar" "/admin/hikari/competitions/$execucao/credits" \
  --data-urlencode "organizers=Instituto Fictício de Defesa; Agência Aurora" \
  --data-urlencode "supporters=Laboratório Exemplo")
[[ "$codigo" == "302" ]] || { echo "FAIL: gravar realização e apoio respondeu $codigo"; exit 1; }
[[ "$(consultar "SELECT organizers FROM hikari_competition_runs WHERE id=$execucao;")" == "Instituto Fictício de Defesa; Agência Aurora" ]] \
  || { echo "FAIL: a execução não guardou a realização"; exit 1; }
echo "PASS: nomes guardados na execução"

echo "== capa, placar e pódio mostram os nomes =="
for caminho in / /hikari/live /hikari/live/podio; do
  curl -sS -o "$pagina" "$CTFD_URL$caminho"
  grep -q 'class="hikari-creditos' "$pagina" \
    || { echo "FAIL: $caminho não traz o bloco de realização e apoio"; exit 1; }
  grep -q '<span>Agência Aurora</span>' "$pagina" \
    || { echo "FAIL: $caminho não mostra a instituição realizadora"; exit 1; }
  grep -q '<span>Laboratório Exemplo</span>' "$pagina" \
    || { echo "FAIL: $caminho não mostra a instituição apoiadora"; exit 1; }
done
echo "PASS: realização e apoio na capa, no placar e no pódio"

echo "== um nome longo demais é recusado sem apagar o que estava =="
longo=$(printf 'X%.0s' $(seq 1 61))
execucao_acao "$admin_jar" "/admin/hikari/competitions/$execucao/credits" \
  --data-urlencode "organizers=$longo" --data-urlencode "supporters=" > /dev/null
[[ "$(consultar "SELECT organizers FROM hikari_competition_runs WHERE id=$execucao;")" == "Instituto Fictício de Defesa; Agência Aurora" ]] \
  || { echo "FAIL: um nome recusado alterou a realização gravada"; exit 1; }
echo "PASS: nome longo recusado, gravação anterior preservada"

echo "== campos vazios tiram o bloco das telas =="
execucao_acao "$admin_jar" "/admin/hikari/competitions/$execucao/credits" \
  --data-urlencode "organizers=" --data-urlencode "supporters=" > /dev/null
curl -sS -o "$pagina" "$CTFD_URL/"
if grep -q 'class="hikari-creditos' "$pagina"; then
  echo "FAIL: a capa mostra o bloco sem nomes cadastrados"; exit 1
fi
echo "PASS: sem nomes, sem bloco"

encerrar_execucoes_abertas "$admin_jar"
