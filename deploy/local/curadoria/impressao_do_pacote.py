# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
"""A impressão de um cenário: o que ele contém, independente de como foi empacotado.

Duas instalações rodam o mesmo cenário quando têm os mesmos desafios e a mesma
evidência. O nome do arquivo de evidência não entra na conta: ele carrega a
chave do pacote pelo qual foi importado e muda a cada importação e exportação,
sem que nada do cenário mude. O conteúdo da evidência entra, em JSON canônico.

Uso:

    python3 deploy/local/curadoria/impressao_do_pacote.py pacote.zip
"""

import hashlib
import json
import sys
import zipfile
from pathlib import Path
from typing import Dict

TAMANHO_DA_IMPRESSAO = 16


def canonico(valor) -> bytes:
    return json.dumps(valor, ensure_ascii=False, sort_keys=True).encode("utf-8")


def resumo(valor) -> str:
    return hashlib.sha256(canonico(valor)).hexdigest()


def conteudo_do_desafio(desafio: Dict, arquivo: zipfile.ZipFile) -> Dict:
    sem_nome_de_arquivo = {campo: valor for campo, valor in desafio.items() if campo != "log_file"}
    if desafio.get("log_file"):
        sem_nome_de_arquivo["evidencia"] = resumo(json.loads(arquivo.read(desafio["log_file"])))
    return sem_nome_de_arquivo


def impressao(pacote: Path) -> str:
    with zipfile.ZipFile(pacote) as arquivo:
        desafios = json.loads(arquivo.read("manifest.json"))["challenges"]
        conteudo = sorted((conteudo_do_desafio(desafio, arquivo) for desafio in desafios),
                          key=lambda desafio: desafio["key"])
    return resumo(conteudo)[:TAMANHO_DA_IMPRESSAO]


if __name__ == "__main__":
    print(impressao(Path(sys.argv[1])))
