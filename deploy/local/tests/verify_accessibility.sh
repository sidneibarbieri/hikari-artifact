#!/usr/bin/env bash
# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
# Verifies the accessibility floor of the screens a competitor meets before the
# competition starts: the page declares its language, every field of the entry
# forms has an accessible name, and no interface control announces itself in
# English to a screen reader.

set -euo pipefail

CTFD_URL=${CTFD_URL:-http://localhost:8000}
cd "$(dirname "$0")/../../.."

falhas=0
reprova() { echo "FAIL: $*"; falhas=1; }

pagina=$(mktemp)
trap 'rm -f "$pagina"' EXIT

for rota in / /register /login /reset_password /hikari/guide /hikari/live; do
  curl -sS -o "$pagina" "$CTFD_URL$rota"
  grep -q '<html lang="pt-BR">' "$pagina" \
    || reprova "$rota não declara o idioma da página"
  grep -qE 'aria-label="(Close|Toggle navigation)"' "$pagina" \
    && reprova "$rota tem controle que se anuncia em inglês ao leitor de tela"
done

# Um campo sem nome acessível é lido como "campo de edição, vazio". O cadastro
# é o formulário mais importante do evento: sem ele ninguém compete.
# O bash desta máquina não tem array associativo, então a tabela é uma linha
# por rota: caminho seguido dos rótulos que precisam existir.
conferir_formulario() {
  local rota=$1; shift
  curl -sS -o "$pagina" "$CTFD_URL$rota"
  local visiveis nomeados
  # `grep` sem correspondência sai com 1, e sob `set -e` isso mataria a
  # conferência antes de ela dizer o que encontrou.
  visiveis=$(grep -coE '<input[^>]*type="(text|email|password)"' "$pagina" || true)
  nomeados=$(grep -oE '<input[^>]*aria-label="[^"]+"[^>]*>' "$pagina" \
    | grep -cE 'type="(text|email|password)"' || true)
  [[ "$visiveis" -gt 0 ]] || reprova "$rota não tem campo de entrada algum"
  [[ "$visiveis" == "$nomeados" ]] \
    || reprova "$rota tem $visiveis campo(s) e apenas $nomeados com nome acessível"
  local rotulo
  for rotulo in "$@"; do
    grep -qF "aria-label=\"$rotulo\"" "$pagina" || reprova "$rota não nomeia o campo '$rotulo'"
  done
}

conferir_formulario /register "Nome de usuário" "E-mail" "Senha"
conferir_formulario /login "Nome de usuário ou e-mail" "Senha"
# /reset_password não tem formulário nesta instalação: sem servidor de e-mail
# não há link para enviar, e a tela apenas explica o que fazer. Quem cobre essa
# página é verify_password_recovery.sh.

# O placar é projetado para a plateia. O aviso de fuso ficava em 4.26:1.
grep -q 'color: var(--hikari-text-muted);' ctfd/CTFd/plugins/hikari_plugin/assets/theme.css \
  || reprova "o aviso de fuso do placar voltou a um tom abaixo do AA"

[[ $falhas -eq 0 ]] || exit 1
echo "PASS: idioma declarado, campos de entrada nomeados e controles anunciados em português"
