#!/usr/bin/env bash
# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
# Exporta o pacote científico de uma edição para uma pasta do servidor.
#
# Uso:  bash scripts/exportar_dados_da_edicao.sh <chave-da-execução> <pasta-de-destino>
#
# Gera dois arquivos na pasta de destino:
#   hikari-<chave>-dados-v<esquema>.zip         o pacote para os pesquisadores
#   hikari-<chave>-correspondencia-PRIVADA.csv  pseudônimo → conta; fica com o operador

set -euo pipefail
umask 077

CHAVE=${1:?informe a chave da execução}
DESTINO=${2:?informe a pasta de destino}
SCRIPT_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
source "$SCRIPT_DIR/../lib/compose.sh"

NO_CONTEINER="/tmp/exportacao-$(date +%s)"
trap 'hikari_compose exec -T -u root ctfd rm -rf "$NO_CONTEINER"' EXIT

mkdir -p "$DESTINO"
hikari_compose cp "$SCRIPT_DIR/exportar_dados_da_edicao.py" ctfd:/tmp/exportar_dados_da_edicao.py > /dev/null
hikari_compose exec -T ctfd env PYTHONPATH=/opt/CTFd \
  python /tmp/exportar_dados_da_edicao.py --execucao "$CHAVE" --destino "$NO_CONTEINER" | grep '^PACOTE '
hikari_compose cp "ctfd:$NO_CONTEINER/." "$DESTINO/"
ls -l "$DESTINO" | grep "hikari-$CHAVE"
