#!/usr/bin/env bash
# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
# Configurações que mudam de instalação para instalação — domínio, porta — vivem
# em modelos com marcadores __NOME__, e não escritas nos arquivos.

set -euo pipefail

# Imprime o modelo com cada __NOME__ trocado pelo valor da variável NOME.
# Um marcador que sobra é erro: o arquivo não sai pela metade.
preencher_modelo() {
  local modelo=$1 nome
  shift
  local trocas=()
  for nome in "$@"; do
    [[ -n "${!nome:-}" ]] || { echo "preencher_modelo: $nome está vazio" >&2; return 1; }
    trocas+=(-e "s|__${nome}__|${!nome}|g")
  done
  local preenchido
  preenchido=$(sed "${trocas[@]}" "$modelo")
  if grep -qE '__[A-Z_]+__' <<<"$preenchido"; then
    echo "preencher_modelo: marcador sem valor em $modelo: $(grep -oE '__[A-Z_]+__' <<<"$preenchido" | sort -u | tr '\n' ' ')" >&2
    return 1
  fi
  printf '%s\n' "$preenchido"
}

# Lê uma variável de um arquivo de ambiente sem executá-lo.
valor_no_ambiente() {
  local nome=$1 arquivo=$2
  [[ -r "$arquivo" ]] || return 0
  sed -n "s/^${nome}=//p" "$arquivo" | tail -1 | tr -d '"'
}

# O domínio da prova, na ordem em que a instalação o declara.
dominio_da_prova() {
  local producao
  producao=$(cd "$(dirname "${BASH_SOURCE[0]}")/../../production" && pwd)
  local dominio=${HIKARI_DOMAIN:-}
  [[ -n "$dominio" ]] || dominio=$(valor_no_ambiente HIKARI_DOMAIN "$producao/.compose.env")
  [[ -n "$dominio" ]] || dominio=$(valor_no_ambiente HIKARI_DOMAIN "$producao/.env.production")
  [[ -n "$dominio" ]] || { echo "HIKARI_DOMAIN não definido: informe o domínio da prova" >&2; return 1; }
  printf '%s\n' "$dominio"
}
