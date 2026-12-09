#!/usr/bin/env bash
# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
# O limite de integrantes é da execução, e vale em todo caminho de entrada.
#
# Uma competição interna pode limitar equipes a cinco e uma nacional pode não
# limitar. O operador define o número em Execuções; a plataforma o leva à regra
# que o CTFd já aplica em convites e entradas, e que o fluxo de pedido e
# aprovação pelo capitão também consulta.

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
capitao_jar=$(mktemp)
primeiro_jar=$(mktemp)
segundo_jar=$(mktemp)
pagina=$(mktemp)
trap 'rm -f "$admin_jar" "$capitao_jar" "$primeiro_jar" "$segundo_jar" "$pagina"' EXIT

consultar() {
  hikari_mariadb -N -B -e "$1" | tr -d '[:space:]'
}

nonce_da_pagina() {
  grep -oE 'name="nonce"[^>]*value="[^"]+"' "$1" | head -1 | sed -E 's/.*value="([^"]+)".*/\1/'
}

entrar() {
  local jar=$1 nome=$2 senha=$3
  curl -sS -c "$jar" -b "$jar" -o "$pagina" "$CTFD_URL/login"
  curl -sS -c "$jar" -b "$jar" -o /dev/null -X POST "$CTFD_URL/login" \
    --data-urlencode "name=$nome" --data-urlencode "password=$senha" \
    --data-urlencode "nonce=$(nonce_da_pagina "$pagina")"
}

cadastrar() {
  local jar=$1 nome=$2
  curl -sS -c "$jar" -b "$jar" -o "$pagina" "$CTFD_URL/register"
  curl -sS -c "$jar" -b "$jar" -o /dev/null -X POST "$CTFD_URL/register" \
    --data-urlencode "hikari_termo_de_pesquisa=aceito" \
    --data-urlencode "name=$nome" --data-urlencode "email=$nome@hikari.local" \
    --data-urlencode "password=senha-$stamp" --data-urlencode "nonce=$(nonce_da_pagina "$pagina")"
}

pedir_entrada() {
  local jar=$1 equipe=$2
  curl -sS -c "$jar" -b "$jar" -o "$pagina" "$CTFD_URL/hikari/teams/join"
  curl -sS -c "$jar" -b "$jar" -o /dev/null -X POST "$CTFD_URL/hikari/teams/$equipe/request" \
    --data-urlencode "nonce=$(nonce_da_pagina "$pagina")"
}

definir_limite() {
  execucao_acao "$admin_jar" "/admin/hikari/competitions/$1/team-size" \
    --data-urlencode "team_size_limit=$2" > /dev/null
}

entrar "$admin_jar" "$ADMIN_EMAIL" "$ADMIN_PASSWORD"
encerrar_execucoes_abertas "$admin_jar"

echo "== a execução guarda o limite e o leva à regra do CTFd =="
chave="teste-limite-$stamp"
codigo=$(execucao_acao "$admin_jar" "/admin/hikari/competitions" \
  --data-urlencode "key=$chave" --data-urlencode "name=Teste de limite $stamp" \
  --data-urlencode "scoring_mode=teams" --data-urlencode "duration_hours=1" \
  --data-urlencode "duration_minutes=0" --data-urlencode "team_size_limit=2")
[[ "$codigo" == "302" ]] || { echo "FAIL: criar a execução respondeu $codigo"; exit 1; }
execucao=$(consultar "SELECT id FROM hikari_competition_runs WHERE \`key\`='$chave';")
[[ "$(consultar "SELECT team_size_limit FROM hikari_competition_runs WHERE id=$execucao;")" == "2" ]] \
  || { echo "FAIL: a execução não guardou o limite"; exit 1; }
[[ "$(consultar "SELECT value FROM config WHERE \`key\`='team_size';")" == "2" ]] \
  || { echo "FAIL: o limite não chegou à configuração que o CTFd aplica"; exit 1; }
echo "PASS: limite de 2 guardado na execução e aplicado"

echo "== com a equipe completa, o pedido de entrada é recusado =="
cadastrar "$capitao_jar" "limite_capitao_$stamp"
curl -sS -c "$capitao_jar" -b "$capitao_jar" -o "$pagina" "$CTFD_URL/teams/new"
curl -sS -c "$capitao_jar" -b "$capitao_jar" -o /dev/null -X POST "$CTFD_URL/teams/new" \
  --data-urlencode "name=limite_equipe_$stamp" --data-urlencode "nonce=$(nonce_da_pagina "$pagina")"
equipe=$(consultar "SELECT id FROM teams WHERE name='limite_equipe_$stamp';")
[[ -n "$equipe" ]] || { echo "FAIL: a equipe não foi criada"; exit 1; }

cadastrar "$primeiro_jar" "limite_primeiro_$stamp"
pedir_entrada "$primeiro_jar" "$equipe"
primeiro=$(consultar "SELECT id FROM users WHERE name='limite_primeiro_$stamp';")
pedido=$(consultar "SELECT id FROM hikari_team_membership_requests WHERE team_id=$equipe AND user_id=$primeiro AND status='pending';")
[[ -n "$pedido" ]] || { echo "FAIL: o primeiro pedido não foi registrado"; exit 1; }
curl -sS -c "$capitao_jar" -b "$capitao_jar" -o "$pagina" "$CTFD_URL/hikari/team/requests"
curl -sS -c "$capitao_jar" -b "$capitao_jar" -o /dev/null -X POST \
  "$CTFD_URL/hikari/team/requests/$pedido/approve" --data-urlencode "nonce=$(nonce_da_pagina "$pagina")"
[[ "$(consultar "SELECT COUNT(*) FROM users WHERE team_id=$equipe;")" == "2" ]] \
  || { echo "FAIL: a equipe deveria ter 2 integrantes depois da aprovação"; exit 1; }

cadastrar "$segundo_jar" "limite_segundo_$stamp"
pedir_entrada "$segundo_jar" "$equipe"
segundo=$(consultar "SELECT id FROM users WHERE name='limite_segundo_$stamp';")
[[ "$(consultar "SELECT COUNT(*) FROM hikari_team_membership_requests WHERE team_id=$equipe AND user_id=$segundo;")" == "0" ]] \
  || { echo "FAIL: a equipe completa aceitou um pedido de entrada"; exit 1; }
curl -sS -L -c "$segundo_jar" -b "$segundo_jar" -o "$pagina" "$CTFD_URL/hikari/teams/join"
curl -sS -c "$segundo_jar" -b "$segundo_jar" -o "$pagina" -L -X POST "$CTFD_URL/hikari/teams/$equipe/request" \
  --data-urlencode "nonce=$(nonce_da_pagina "$pagina")"
grep -q "atingiu o limite de integrantes" "$pagina" \
  || { echo "FAIL: a recusa por equipe completa não aparece para quem pediu"; exit 1; }
echo "PASS: equipe com 2 de 2 recusa o terceiro pedido, e diz por quê"

echo "== um limite inválido é recusado com o motivo na tela =="
execucao_acao "$admin_jar" "/admin/hikari/competitions/$execucao/team-size" \
  --data-urlencode "team_size_limit=abc" > /dev/null
curl -sS -c "$admin_jar" -b "$admin_jar" -o "$pagina" "$CTFD_URL/admin/hikari/competitions"
grep -q 'class="alert alert-danger"' "$pagina" \
  || { echo "FAIL: a recusa do limite inválido não aparece para quem administra"; exit 1; }
echo "PASS: recusa de limite inválido exibida"

echo "== o guia do competidor informa o limite em vigor =="
curl -sS -o "$pagina" "$CTFD_URL/hikari/guide"
grep -q "no máximo 2 integrantes" "$pagina" \
  || { echo "FAIL: o guia não informa o limite de integrantes"; exit 1; }
echo "PASS: o guia informa o limite"

echo "== sem limite, o mesmo pedido passa =="
definir_limite "$execucao" ""
[[ "$(consultar "SELECT COALESCE(team_size_limit, 0) FROM hikari_competition_runs WHERE id=$execucao;")" == "0" ]] \
  || { echo "FAIL: o limite não foi removido da execução"; exit 1; }
[[ "$(consultar "SELECT value FROM config WHERE \`key\`='team_size';")" == "0" ]] \
  || { echo "FAIL: sem limite na execução, a configuração continuou limitando"; exit 1; }
pedir_entrada "$segundo_jar" "$equipe"
[[ "$(consultar "SELECT COUNT(*) FROM hikari_team_membership_requests WHERE team_id=$equipe AND user_id=$segundo AND status='pending';")" == "1" ]] \
  || { echo "FAIL: sem limite, o pedido de entrada foi recusado"; exit 1; }
echo "PASS: sem limite, a equipe volta a receber pedidos"

echo
echo "Limite de integrantes verificado."
