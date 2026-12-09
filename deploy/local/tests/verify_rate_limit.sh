#!/usr/bin/env bash
# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
# Verifies what a competitor meets when the rate limit refuses a request.
#
# A whole team logging in at the same second, from the same corporate network,
# is the normal case at the start of a competition — not an attack. The refusal
# has to be readable and say that waiting is enough. Before this, the browser
# received a JSON blob in English in place of the page.

set -euo pipefail

CTFD_URL=${CTFD_URL:-http://localhost:8000}

pote=$(mktemp); pagina=$(mktemp); resposta=$(mktemp)
trap 'rm -f "$pote" "$pagina" "$resposta"' EXIT

nonce() { grep -oE 'name="nonce"[^>]*value="[^"]+"' "$pagina" | head -1 | sed -E 's/.*value="([^"]+)".*/\1/'; }

bateu=0
for i in $(seq 1 45); do
  curl -sS -c "$pote" -b "$pote" -o "$pagina" "$CTFD_URL/login"
  codigo=$(curl -sS -c "$pote" -b "$pote" -o "$resposta" -w '%{http_code}' \
    -H 'Accept: text/html,application/xhtml+xml' \
    -X POST "$CTFD_URL/login" \
    --data-urlencode "name=nao-existe-$i" --data-urlencode "password=x" \
    --data-urlencode "nonce=$(nonce)")
  if [[ "$codigo" == "429" ]]; then bateu=$i; break; fi
done

[[ "$bateu" -gt 0 ]] || { echo "FAIL: o limite de taxa não foi alcançado em 45 tentativas"; exit 1; }
echo "  limite alcançado na tentativa $bateu"

# O teto precisa comportar um escritório inteiro entrando junto.
[[ "$bateu" -gt 20 ]] \
  || { echo "FAIL: o limite barra em $bateu tentativas, apertado para uma equipe na mesma rede"; exit 1; }
echo "PASS: o teto comporta várias pessoas entrando do mesmo endereço"

grep -q "Muitas tentativas seguidas" "$resposta" \
  || { echo "FAIL: a recusa não é uma página legível"; head -c 200 "$resposta"; echo; exit 1; }
grep -q "Aguarde alguns segundos" "$resposta" \
  || { echo "FAIL: a recusa não diz o que fazer"; exit 1; }
grep -qE '^\{"code": *429' "$resposta" \
  && { echo "FAIL: o navegador ainda recebe JSON cru"; exit 1; }
echo "PASS: o navegador recebe uma página em português dizendo que basta esperar"

# Um cliente de API continua recebendo JSON, que é o que ele sabe interpretar.
codigo=$(curl -sS -o "$resposta" -w '%{http_code}' -H 'Accept: application/json' \
  -X POST "$CTFD_URL/login" --data-urlencode "name=x" --data-urlencode "password=x")
if [[ "$codigo" == "429" ]]; then
  grep -q '"code"' "$resposta" \
    || { echo "FAIL: o cliente de API deixou de receber JSON"; exit 1; }
  echo "PASS: cliente de API segue recebendo JSON"
else
  echo "  (janela do limite já expirou; contrato de JSON conferido no código)"
fi
