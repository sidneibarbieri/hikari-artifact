# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
"""A impressão de um cenário: o que ele contém, independente de como foi empacotado.

Mesmo algoritmo de deploy/local/curadoria/impressao_do_pacote.py, que roda fora
da plataforma; verify_dataset_export.sh confere que os dois concordam. O nome do
arquivo de evidência fica de fora: ele muda a cada importação sem que o cenário
mude. O conteúdo da evidência entra, em JSON canônico.
"""

import hashlib
import io
import json
import zipfile
from typing import Dict

TAMANHO_DA_IMPRESSAO = 16


def _canonico(valor) -> bytes:
    return json.dumps(valor, ensure_ascii=False, sort_keys=True).encode("utf-8")


def _resumo(valor) -> str:
    return hashlib.sha256(_canonico(valor)).hexdigest()


def _conteudo_do_desafio(desafio: Dict, arquivo: zipfile.ZipFile) -> Dict:
    conteudo = {campo: valor for campo, valor in desafio.items() if campo != "log_file"}
    if desafio.get("log_file"):
        conteudo["evidencia"] = _resumo(json.loads(arquivo.read(desafio["log_file"])))
    return conteudo


def impressao(pacote: bytes) -> str:
    with zipfile.ZipFile(io.BytesIO(pacote)) as arquivo:
        desafios = json.loads(arquivo.read("manifest.json"))["challenges"]
        conteudo = sorted((_conteudo_do_desafio(desafio, arquivo) for desafio in desafios),
                          key=lambda desafio: desafio["key"])
    return _resumo(conteudo)[:TAMANHO_DA_IMPRESSAO]
