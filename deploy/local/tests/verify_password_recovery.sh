#!/usr/bin/env bash
# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
# Verifies what a competitor meets when they forget their password mid-competition.
#
# The recovery page must match the active mail configuration. An installation
# without SMTP must not promise a link; one with SMTP must offer the form.

set -euo pipefail

CTFD_URL=${CTFD_URL:-http://localhost:8000}
pagina=$(mktemp)
trap 'rm -f "$pagina"' EXIT

curl -sS -o "$pagina" "$CTFD_URL/reset_password"
falhas=0
reprova() { echo "FAIL: $*"; falhas=1; }

grep -q "not configured to send email" "$pagina" \
  && reprova "a recusa ainda aparece em inglês"
if grep -q '<form' "$pagina"; then
  grep -q 'name="email"' "$pagina" \
    || reprova "o formulário não pede o endereço associado à conta"
  grep -q "para receber o link de redefinição" "$pagina" \
    || reprova "a página não explica o envio do link"
  grep -q "Esta competição não envia e-mails" "$pagina" \
    && reprova "a página promete e nega o e-mail ao mesmo tempo"
  modo="com envio por e-mail"
else
  grep -q "Esta competição não envia e-mails" "$pagina" \
    || reprova "a página não explica, em português, que não há link para receber"
  grep -q "Procure a organização" "$pagina" \
    || reprova "a página não diz o que o competidor deve fazer"
  grep -q "para receber o link de redefinição" "$pagina" \
    && reprova "a página ainda promete um link que não pode enviar"
  modo="sem envio por e-mail"
fi

[[ $falhas -eq 0 ]] || exit 1
echo "PASS: recuperação coerente com a configuração $modo"
