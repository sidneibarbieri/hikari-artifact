#!/usr/bin/env bash
# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
# Quem organiza encontra, numa página só, a solução de todo desafio da instalação.
#
# O competidor lê uma solução por vez, dentro do desafio e depois do fim. Quem
# confere o cenário antes do evento e conduz o debriefing depois precisa de
# todas: cada desafio visível com a resposta aceita e o raciocínio. Que a
# página fique fechada para competidor é conferido em verify_isolation.sh.

set -euo pipefail

CTFD_URL=${CTFD_URL:-http://localhost:8000}
ADMIN_EMAIL=${ADMIN_EMAIL:-admin@hikari.local}
ADMIN_PASSWORD=${ADMIN_PASSWORD:-hikari_comp@2026}
SCRIPT_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
LOCAL_DIR=$(cd "$SCRIPT_DIR/.." && pwd)
source "$LOCAL_DIR/lib/compose.sh"
source "$SCRIPT_DIR/lib/execucao.sh"

admin_jar=$(mktemp)
pagina=$(mktemp)
trap 'rm -f "$admin_jar" "$pagina"' EXIT

consultar() {
  hikari_mariadb -N -B -e "$1" | tr -d '[:space:]'
}

curl -sS -c "$admin_jar" -b "$admin_jar" -o "$pagina" "$CTFD_URL/login"
curl -sS -c "$admin_jar" -b "$admin_jar" -o /dev/null -X POST "$CTFD_URL/login" \
  --data-urlencode "name=$ADMIN_EMAIL" --data-urlencode "password=$ADMIN_PASSWORD" \
  --data-urlencode "nonce=$(execucao_nonce_da_pagina "$pagina")"

echo "== a página responde a quem administra =="
codigo=$(curl -sS -c "$admin_jar" -b "$admin_jar" -o "$pagina" -w '%{http_code}' "$CTFD_URL/admin/hikari/solucoes")
[[ "$codigo" == "200" ]] || { echo "FAIL: a página respondeu $codigo"; exit 1; }
echo "PASS: /admin/hikari/solucoes respondeu 200"

echo "== todo desafio visível aparece, com a resposta aceita =="
visiveis=$(consultar "SELECT COUNT(*) FROM challenges WHERE state='visible';")
listados=$(grep -c 'class="hikari-solucao" id="desafio-' "$pagina" || true)
[[ "$listados" == "$visiveis" ]] \
  || { echo "FAIL: a página lista $listados de $visiveis desafios visíveis"; exit 1; }
amostra=$(hikari_mariadb -N -B -e "SELECT f.content FROM flags f JOIN challenges c ON c.id=f.challenge_id
                                     WHERE c.state='visible' ORDER BY c.id LIMIT 1;")
python3 - "$pagina" "$amostra" <<'PY' || { echo "FAIL: a resposta aceita de um desafio não aparece"; exit 1; }
import html
import sys
pagina, resposta = sys.argv[1], sys.argv[2]
sys.exit(0 if f"<code>{html.escape(resposta)}</code>" in open(pagina, encoding="utf-8").read() else 1)
PY
echo "PASS: $listados desafios listados, com resposta"

echo "== desafio com solução mostra o raciocínio, com o que se digita marcado =="
com_licao=$(consultar "SELECT COUNT(*) FROM hikari_challenge_lessons l JOIN challenges c ON c.id=l.challenge_id
                       WHERE c.state='visible';")
raciocinios=$(grep -c '<dt>O raciocínio</dt>' "$pagina" || true)
[[ "$raciocinios" == "$com_licao" ]] \
  || { echo "FAIL: $raciocinios raciocínios para $com_licao soluções cadastradas"; exit 1; }
if [[ "$com_licao" != "0" ]] && grep -q '`' "$pagina"; then
  echo "FAIL: crases do texto chegaram cruas à página"; exit 1
fi
echo "PASS: $raciocinios raciocínios exibidos"

echo
echo "Catálogo de soluções verificado."
