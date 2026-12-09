#!/usr/bin/env bash
# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
# Encerrada a prova, o competidor ainda alcança o desafio e a solução comentada.
#
# A solução mora dentro do desafio, e o CTFd fecha os desafios no encerramento
# se ninguém disser o contrário. A política "depois do encerramento" prometia
# uma lição que só a API alcançava. Esta conferência anda pelo caminho real:
# a execução começa e termina em Execuções, e o competidor abre a tela.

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
competidor_jar=$(mktemp)
pagina=$(mktemp)
trap 'rm -f "$admin_jar" "$competidor_jar" "$pagina"' EXIT

consultar() {
  hikari_mariadb -N -B -e "$1" | tr -d '[:space:]'
}

formulario() {
  local caminho=$1
  shift
  curl -sS -c "$competidor_jar" -b "$competidor_jar" -o "$pagina" "$CTFD_URL$caminho"
  curl -sS -c "$competidor_jar" -b "$competidor_jar" -o /dev/null -X POST "$CTFD_URL$caminho" \
    --data-urlencode "nonce=$(execucao_nonce_da_pagina "$pagina")" "$@"
}

campo() {
  python3 -c "import json,sys; print(json.loads(sys.argv[1])$2)" "$1"
}

curl -sS -c "$admin_jar" -b "$admin_jar" -o "$pagina" "$CTFD_URL/login"
curl -sS -c "$admin_jar" -b "$admin_jar" -o /dev/null -X POST "$CTFD_URL/login" \
  --data-urlencode "name=$ADMIN_EMAIL" --data-urlencode "password=$ADMIN_PASSWORD" \
  --data-urlencode "nonce=$(execucao_nonce_da_pagina "$pagina")"

echo "== a execução que oferece a solução depois do fim mantém os desafios abertos =="
execucao=$(iniciar_execucao_de_teste "$admin_jar" "estudo-$stamp")
[[ "$(consultar "SELECT value FROM config WHERE \`key\`='view_after_ctf';")" == "1" ]] \
  || { echo "FAIL: a execução não manteve os desafios visíveis depois do fim"; exit 1; }
echo "PASS: desafios visíveis depois do fim, como a política de solução pede"

formulario /register --data-urlencode "name=estudo_$stamp" \
  --data-urlencode "email=estudo_$stamp@hikari.local" --data-urlencode "password=senha-$stamp" \
  --data-urlencode "hikari_termo_de_pesquisa=aceito"
if [[ "$(consultar "SELECT value FROM config WHERE \`key\`='user_mode';")" == "teams" ]]; then
  formulario /teams/new --data-urlencode "name=estudo_equipe_$stamp"
fi
competidor=$(consultar "SELECT id FROM users WHERE name='estudo_$stamp';")

echo "== encerrada em Execuções, a tela de desafios continua aberta ao competidor =="
execucao_acao "$admin_jar" "/admin/hikari/competitions/$execucao/finish" > /dev/null
[[ "$(execucao_situacao "$execucao")" == "finished" ]] \
  || { echo "FAIL: a execução ficou $(execucao_situacao "$execucao")"; exit 1; }
codigo=$(curl -sS -c "$competidor_jar" -b "$competidor_jar" -o "$pagina" -w '%{http_code}' "$CTFD_URL/challenges")
[[ "$codigo" == "200" ]] || { echo "FAIL: a tela de desafios respondeu $codigo depois do fim"; exit 1; }
token=$(grep -oE "'csrfNonce': *\"[^\"]+\"" "$pagina" | head -1 | sed -E 's/.*"([^"]+)"/\1/')
lista=$(curl -sS -c "$competidor_jar" -b "$competidor_jar" "$CTFD_URL/api/v1/challenges")
desafio=$(campo "$lista" "['data'][0]['id']")
echo "PASS: tela e lista de desafios respondem depois do fim"

echo "== a solução comentada fica disponível =="
estado=$(curl -sS -c "$competidor_jar" -b "$competidor_jar" "$CTFD_URL/hikari/challenges/$desafio/licao")
[[ "$(campo "$estado" "['exists']")" == "True" && "$(campo "$estado" "['available']")" == "True" ]] \
  || { echo "FAIL: a solução do desafio $desafio não está disponível: $estado"; exit 1; }
echo "PASS: solução do desafio $desafio disponível"

echo "== responder depois do fim confere, mas não pontua =="
flag=$(hikari_mariadb -N -B -e "SELECT content FROM flags WHERE challenge_id=$desafio LIMIT 1;")
resposta=$(curl -sS -c "$competidor_jar" -b "$competidor_jar" -X POST "$CTFD_URL/api/v1/challenges/attempt" \
  -H "Content-Type: application/json" -H "CSRF-Token: $token" \
  -d "$(python3 -c 'import json,sys; print(json.dumps({"challenge_id": int(sys.argv[1]), "submission": sys.argv[2]}))' "$desafio" "$flag")")
[[ "$(campo "$resposta" "['data']['status']")" == "correct" ]] \
  || { echo "FAIL: a resposta certa não foi reconhecida: $resposta"; exit 1; }
[[ "$(consultar "SELECT COUNT(*) FROM solves WHERE user_id=$competidor;")" == "0" ]] \
  || { echo "FAIL: um acerto depois do fim entrou no placar"; exit 1; }
[[ "$(campo "$resposta" "['data']['message']")" == *"não conta ponto"* ]] \
  || { echo "FAIL: a mensagem não diz que o acerto depois do fim não pontua: $resposta"; exit 1; }
echo "PASS: acerto reconhecido, fora do placar, e a tela diz que não conta ponto"

siem=$(curl -sS -b "$competidor_jar" -o /dev/null -w '%{http_code}' "$CTFD_URL/hikari/kibana/app/discover")
[[ "$siem" != "403" ]] || { echo "FAIL: depois do fim, o SIEM fechou e a solução comentada não pode ser refeita"; exit 1; }
echo "PASS: depois do fim, o SIEM segue aberto para refazer a busca da solução"

echo
echo "Estudo depois do encerramento verificado."
