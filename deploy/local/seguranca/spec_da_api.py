# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
"""Grava o Swagger da API do CTFd com o prefixo /api/v1 dentro de cada caminho.

O CTFd publica Swagger 2 com basePath /api/v1, e o HawkScan monta as rotas sem
aplicá-lo: a primeira varredura testou /statistics/users em vez de
/api/v1/statistics/users, e varreu páginas 404. Levar o prefixo para os
caminhos deixa o spec sem ambiguidade para qualquer scanner.

Uso:  python3 deploy/local/seguranca/spec_da_api.py http://localhost:8000
"""

import json
import sys
import urllib.request
from pathlib import Path

DESTINO = Path(__file__).parent / "ctfd-api.swagger.json"


def com_prefixo(spec: dict) -> dict:
    base = spec.get("basePath", "").rstrip("/")
    return {**spec, "basePath": "/", "paths": {f"{base}{caminho}": rota for caminho, rota in spec["paths"].items()}}


def main(host: str) -> None:
    with urllib.request.urlopen(f"{host.rstrip('/')}/api/v1/swagger.json") as resposta:
        spec = json.load(resposta)
    DESTINO.write_text(json.dumps(com_prefixo(spec), indent=1))
    print(f"{DESTINO} com {len(spec['paths'])} rotas")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8000")
