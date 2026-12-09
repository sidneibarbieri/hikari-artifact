#!/usr/bin/env bash
# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
# Abre, fecha ou mostra o cadastro de novas contas da prova.
#
# Uso:  sudo bash deploy/production/cadastro.sh abrir | fechar | situacao
#
# Com o cadastro fechado, ninguém cria conta, nem pelo formulário nem pelo
# Google; quem já tem conta, como os administradores, continua entrando. A
# mudança passa pela própria plataforma, que limpa o cache da configuração.

set -euo pipefail

SCRIPT_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
# O treino do minicurso roda no mesmo servidor; sem projeto definido, a stack
# da prova é a que o arquivo de ambiente da produção nomeia.
if [[ -z "${COMPOSE_PROJECT_NAME:-}" && -r "$SCRIPT_DIR/.compose.env" ]]; then
  COMPOSE_PROJECT_NAME=$(sed -n 's/^COMPOSE_PROJECT_NAME=//p' "$SCRIPT_DIR/.compose.env" | tr -d '"')
  export COMPOSE_PROJECT_NAME
fi
source "$SCRIPT_DIR/../local/lib/compose.sh"

case "${1:-}" in
  abrir) visibilidade=public ;;
  fechar) visibilidade=private ;;
  situacao) visibilidade= ;;
  *) echo "uso: $0 abrir | fechar | situacao" >&2; exit 2 ;;
esac

hikari_compose exec -T ctfd env PYTHONPATH=/opt/CTFd VISIBILIDADE="$visibilidade" python - <<'PY' 2>/dev/null \
  | grep '^CADASTRO'
import os
from CTFd import create_app

app = create_app()
with app.app_context():
    from CTFd.models import Users
    from CTFd.utils import get_config, set_config

    if os.environ["VISIBILIDADE"]:
        set_config("registration_visibility", os.environ["VISIBILIDADE"])
    situacao = "aberto" if get_config("registration_visibility") == "public" else "fechado"
    competidores = Users.query.filter_by(type="user").count()
    print(f"CADASTRO {situacao}; {competidores} conta(s) de competidor")
PY
