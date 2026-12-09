#!/usr/bin/env bash
# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
# Confere as soluções comentadas de um pacote: cada busca que uma lição manda
# digitar é aceita pelo analisador de KQL do próprio Kibana e encontra eventos
# no índice.
#
# O índice precisa estar com a evidência inteira do cenário, porque a lição é
# lida depois do encerramento, quando todas as ondas já caíram.
#
# Uso: deploy/local/scripts/conferir_licoes.sh caminho/do/pacote.zip

set -euo pipefail

SCRIPT_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
LOCAL_DIR=$(cd "$SCRIPT_DIR/.." && pwd)
source "$LOCAL_DIR/lib/compose.sh"

PACOTE=${1:?informe o pacote a conferir}
NODE_DO_KIBANA=/usr/share/kibana/node/glibc-217/bin/node
buscas=$(mktemp)
trap 'rm -f "$buscas"' EXIT

python3 "$LOCAL_DIR/curadoria/extrair_buscas.py" --pacote "$PACOTE" > "$buscas"
echo "$(wc -l < "$buscas" | tr -d ' ') busca(s) extraídas das soluções comentadas"

hikari_compose cp "$LOCAL_DIR/curadoria/validar_buscas.js" kibana:/tmp/validar_buscas.js
hikari_compose exec -T kibana "$NODE_DO_KIBANA" /tmp/validar_buscas.js \
  http://elasticsearch:9200/competition1 < "$buscas"
