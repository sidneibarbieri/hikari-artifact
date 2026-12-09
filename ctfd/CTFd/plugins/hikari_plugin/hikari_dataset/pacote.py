# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
"""Grava o pacote: uma tabela JSONL por arquivo, a ficha da edição, o dicionário e o manifesto."""

import hashlib
import json
import zipfile
from pathlib import Path
from typing import Dict, Iterable, List, Type

from .esquema import TABELAS, VERSAO_DO_ESQUEMA, Cenario, Edicao, Plataforma, Registro

LEIAME = """# Dados da edição {nome}

Pacote científico exportado pela plataforma Hikari, esquema {esquema}. Cada
tabela é um arquivo JSONL, um registro por linha; `dicionario.md` descreve cada
campo e `edicao.json` identifica a prova, o cenário e a versão da plataforma.

## Privacidade

Equipes são `E01`, `E02`… e pessoas são `C001`, `C002`…, os mesmos rótulos em
todas as tabelas. Nomes, e-mails, organizações e endereços de rede não entram
no pacote. Administradores e contas ocultas ou banidas ficam de fora. Os campos
de texto livre do questionário e as respostas digitadas podem conter
identificação espontânea: revise-os antes de publicar trechos.

## Comparar edições

- Momentos estão em UTC; `segundos_de_prova` mede o tempo desde o início da
  prova e alinha edições de durações e horários diferentes.
- `chave` em `desafios.jsonl` identifica o mesmo desafio em edições distintas;
  `cenario.impressao` em `edicao.json` é igual quando o cenário é o mesmo.
- Edições com o mesmo `esquema` têm os mesmos arquivos e campos.

## Integridade

`manifesto.json` traz o SHA-256 e o número de linhas de cada arquivo.
"""


def escrever_tabela(destino: Path, registros: Iterable[Registro]) -> int:
    linhas = 0
    with destino.open("w", encoding="utf-8") as arquivo:
        for registro in registros:
            arquivo.write(registro.json(ensure_ascii=False) + "\n")
            linhas += 1
    return linhas


def escrever_tabelas(pasta: Path, tabelas: Dict[str, Iterable[Registro]]) -> Dict[str, int]:
    pasta.mkdir(parents=True, exist_ok=True)
    return {nome: escrever_tabela(pasta / f"{nome}.jsonl", registros) for nome, registros in tabelas.items()}


def _linha_do_dicionario(nome: str, propriedade: dict, obrigatorios: List[str]) -> str:
    referencia = propriedade.get("$ref") or (propriedade.get("allOf") or [{}])[0].get("$ref", "objeto")
    tipo = propriedade.get("type") or referencia.split("/")[-1]
    if propriedade.get("format") == "date-time":
        tipo = "data-hora ISO 8601"
    opcional = "" if nome in obrigatorios else " (opcional)"
    return f"| `{nome}` | {tipo}{opcional} | {propriedade.get('description', '')} |"


def _secao_do_dicionario(arquivo: str, modelo: Type[Registro]) -> List[str]:
    esquema = modelo.schema()
    obrigatorios = esquema.get("required", [])
    linhas = [f"## {arquivo}", "", "| Campo | Tipo | Significado |", "| --- | --- | --- |"]
    linhas += [_linha_do_dicionario(nome, propriedade, obrigatorios)
               for nome, propriedade in esquema["properties"].items()]
    return linhas + [""]


def dicionario() -> str:
    linhas = [f"# Dicionário de dados — esquema {VERSAO_DO_ESQUEMA}", ""]
    linhas += _secao_do_dicionario("edicao.json", Edicao)
    linhas += _secao_do_dicionario("edicao.json → cenario", Cenario)
    linhas += _secao_do_dicionario("edicao.json → plataforma", Plataforma)
    for nome, modelo in TABELAS.items():
        linhas += _secao_do_dicionario(f"{nome}.jsonl", modelo)
    return "\n".join(linhas)


def escrever_documentos(pasta: Path, edicao: Edicao) -> None:
    (pasta / "edicao.json").write_text(edicao.json(ensure_ascii=False, indent=2), encoding="utf-8")
    (pasta / "dicionario.md").write_text(dicionario(), encoding="utf-8")
    (pasta / "LEIAME.md").write_text(LEIAME.format(nome=edicao.nome, esquema=edicao.esquema), encoding="utf-8")


def _sha256(caminho: Path) -> str:
    resumo = hashlib.sha256()
    with caminho.open("rb") as arquivo:
        for bloco in iter(lambda: arquivo.read(1 << 20), b""):
            resumo.update(bloco)
    return resumo.hexdigest()


def _linhas(caminho: Path) -> int:
    with caminho.open("rb") as arquivo:
        return sum(1 for _ in arquivo)


def escrever_manifesto(pasta: Path) -> None:
    arquivos = {
        caminho.name: {"bytes": caminho.stat().st_size, "linhas": _linhas(caminho), "sha256": _sha256(caminho)}
        for caminho in sorted(pasta.iterdir())
    }
    manifesto = {"esquema": VERSAO_DO_ESQUEMA, "arquivos": arquivos}
    (pasta / "manifesto.json").write_text(json.dumps(manifesto, ensure_ascii=False, indent=2), encoding="utf-8")


def compactar(pasta: Path) -> Path:
    destino = pasta.parent / f"{pasta.name}.zip"
    with zipfile.ZipFile(destino, "w", zipfile.ZIP_DEFLATED) as arquivo:
        for caminho in sorted(pasta.iterdir()):
            arquivo.write(caminho, f"{pasta.name}/{caminho.name}")
    return destino
