#!/usr/bin/env bash
# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
# O que muda de instalação para instalação — domínio, porta, quem assina — vem
# da configuração. Nenhum domínio de instalação fica escrito no código, e cada
# modelo do Nginx sai completo ou não sai.

set -euo pipefail

SCRIPT_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
RAIZ=$(cd "$SCRIPT_DIR/../../.." && pwd)
source "$RAIZ/deploy/local/lib/modelos.sh"

falhar() { echo "FAIL: $1"; exit 1; }

DOMINIO=prova.exemplo.org
PORTA=8123
for modelo in deploy/production/nginx-www.conf deploy/production/nginx-www-http.conf \
              deploy/treino/nginx-treino.conf deploy/treino/nginx-treino-http.conf; do
  preenchido=$(preencher_modelo "$RAIZ/$modelo" DOMINIO PORTA)
  grep -q "$DOMINIO" <<<"$preenchido" || falhar "$modelo não recebeu o domínio"
done
grep -q "127.0.0.1:$PORTA" <<<"$(preencher_modelo "$RAIZ/deploy/treino/nginx-treino.conf" DOMINIO PORTA)" \
  || falhar "o modelo do treino não recebeu a porta"
echo "PASS: os modelos do Nginx saem preenchidos com domínio e porta da instalação"

if preencher_modelo "$RAIZ/deploy/treino/nginx-treino.conf" DOMINIO 2>/dev/null >/dev/null; then
  falhar "um modelo saiu com marcador sem valor"
fi
PORTA=
if preencher_modelo "$RAIZ/deploy/treino/nginx-treino.conf" DOMINIO PORTA 2>/dev/null >/dev/null; then
  falhar "uma variável vazia preencheu o modelo"
fi
echo "PASS: marcador sem valor e variável vazia são recusados"

[[ "$(HIKARI_DOMAIN=outra.exemplo.org dominio_da_prova)" == "outra.exemplo.org" ]] \
  || falhar "o domínio da prova não vem de HIKARI_DOMAIN"
echo "PASS: o domínio da prova vem da configuração"

fixos=$(cd "$RAIZ" && git grep -n -i -E "hikari\.seg\.br|Instituto Tecnológico de Aeronáutica" -- \
  ctfd/CTFd/plugins ctfd/CTFd/themes/hikari-theme/templates deploy \
  ':!*.md' ':!deploy/local/tests' ':!deploy/local/curadoria' || true)
[[ -z "$fixos" ]] || falhar "valor de instalação escrito no código:
$fixos"
echo "PASS: nenhum domínio ou instituição de instalação está escrito no código"
