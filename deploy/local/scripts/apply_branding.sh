#!/usr/bin/env bash
# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
# Deixa a instalação com a cara do Hikari. A página inicial, a página do
# questionário e o rodapé saem de templates do plugin, no idioma de quem lê;
# este script só desfaz o que versões anteriores gravavam no banco e desliga o
# aviso de atualização do CTFd. Rodar de novo não muda nada.

set -euo pipefail

CTFD_URL=${CTFD_URL:-http://localhost:8000}
ADMIN_EMAIL=${ADMIN_EMAIL:-admin@hikari.local}
ADMIN_PASSWORD=${ADMIN_PASSWORD:-hikari_comp@2026}
# O rodapé que versões anteriores gravavam em theme_footer. Um rodapé escrito
# pela organização não tem esta classe e fica intocado.
RODAPE_ANTIGO='class="hikari-footer"'

cookies=$(mktemp)
pagina=$(mktemp)
trap 'rm -f "$cookies" "$pagina"' EXIT

falhar() { echo "FAIL: $1"; exit 1; }

entrar_como_admin() {
  curl -sS -c "$cookies" -b "$cookies" -o "$pagina" "$CTFD_URL/login"
  local nonce codigo
  nonce=$(grep -oE 'name="nonce"[^>]*value="[^"]+"' "$pagina" | head -1 | sed -E 's/.*value="([^"]+)".*/\1/')
  codigo=$(curl -sS -c "$cookies" -b "$cookies" -o /dev/null -w '%{http_code}' -X POST "$CTFD_URL/login" \
    --data-urlencode "name=$ADMIN_EMAIL" --data-urlencode "password=$ADMIN_PASSWORD" \
    --data-urlencode "nonce=$nonce")
  [[ "$codigo" == "302" ]] || falhar "login do admin respondeu $codigo"
}

nonce_da_api() {
  curl -sS -c "$cookies" -b "$cookies" -o "$pagina" -L "$CTFD_URL/admin"
  grep -oE "'csrfNonce':[[:space:]]*\"[^\"]+\"" "$pagina" | head -1 | sed -E 's/.*"([^"]+)".*/\1/'
}

gravar_configuracao() {
  local corpo=$1
  local resposta
  resposta=$(curl -sS -c "$cookies" -b "$cookies" -H "Content-Type: application/json" \
    -H "Csrf-Token: $CSRF" -X PATCH "$CTFD_URL/api/v1/configs" -d "$corpo")
  [[ "$(jq -r '.success' <<<"$resposta")" == "true" ]] || falhar "configuração recusada: $resposta"
}

retirar_rodape_antigo() {
  local atual
  atual=$(curl -sS -c "$cookies" -b "$cookies" "$CTFD_URL/api/v1/configs/theme_footer" | jq -r '.data.value // ""')
  if [[ "$atual" == *"$RODAPE_ANTIGO"* ]]; then
    gravar_configuracao '{"theme_footer": ""}'
    echo "rodapé antigo retirado do banco"
  fi
}

entrar_como_admin
CSRF=$(nonce_da_api)
[[ -n "$CSRF" ]] || falhar "o painel não entregou nonce"
retirar_rodape_antigo
gravar_configuracao '{"UPDATE_CHECK": "false"}'
echo "branding applied"
