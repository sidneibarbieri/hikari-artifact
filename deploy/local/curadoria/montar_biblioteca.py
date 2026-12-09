# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
"""Monta uma biblioteca portátil a partir da telemetria e do inventário de desafios.

O desafio é escrito uma vez, neutro de setor, e vestido aqui. A telemetria é
reancorada na fase que a registra. As ondas nascem da própria cadeia do
incidente: uma fase só abre quando alguém resolve o portão da anterior.

Nada disto acontece em tempo de execução. O que sai é um pacote com texto puro e
eventos datados, que o importador valida antes de criar qualquer registro — e
que as conferências de determinismo leem exatamente como o competidor leria.
"""

import argparse
import json
import re
import sys
import unicodedata
import zipfile
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

from pydantic import BaseModel

sys.path.insert(0, str(Path(__file__).parent))

from fases import FASES, janela_de
from setores import Setor, aplicar, setor_de
from telemetria import registros_de, reancorar

# O vocabulário canônico da plataforma. Os documentos de origem usam quatro
# rótulos para três níveis, e "Baixo" e "Alto" são os sinônimos a normalizar.
NIVEL_CANONICO = {"fácil": "Fácil", "facil": "Fácil", "baixo": "Fácil",
                  "médio": "Médio", "medio": "Médio",
                  "alto": "Difícil", "difícil": "Difícil", "dificil": "Difícil"}

PONTOS_POR_NIVEL = {"Fácil": 100, "Médio": 200, "Difícil": 300}

ESCOPO = ("Considere todo o período retido no SIEM: a janela narrada situa o caso, "
          "não limita a busca.")


class DesafioDeEntrada(BaseModel):
    """Um desafio como os documentos de origem o descrevem."""

    conjunto: str
    titulo: str
    categoria: str
    nivel: str
    flag: str
    dica: str
    descricao: str
    pergunta: str = ""


def chave_de(titulo: str) -> str:
    """Chave estável, em letras minúsculas, dígitos e hífens."""
    sem_acento = "".join(letra for letra in unicodedata.normalize("NFKD", titulo)
                         if not unicodedata.combining(letra))
    return re.sub(r"-+", "-", re.sub(r"[^a-z0-9]+", "-", sem_acento.lower())).strip("-")[:60]


def nivel_canonico(bruto: str) -> str:
    chave = (bruto or "").strip().lower()
    if chave not in NIVEL_CANONICO:
        raise ValueError(f"Nível desconhecido: {bruto!r}. "
                         f"Aceitos: {', '.join(sorted(set(NIVEL_CANONICO)))}")
    return NIVEL_CANONICO[chave]


def enunciado(desafio: DesafioDeEntrada, setor: Setor, nome_da_fase: str,
              rotulo_do_conjunto: str) -> str:
    """O texto que o competidor lê: neutro na origem, vestido pelo setor."""
    partes = [aplicar(desafio.descricao, setor)]
    if desafio.pergunta:
        partes.append(aplicar(desafio.pergunta, setor))
    partes.append(f"Contexto: {setor.organizacao} — {nome_da_fase}.")
    partes.append(f"Conjunto de eventos: {rotulo_do_conjunto}")
    partes.append(ESCOPO)
    return "\n\n".join(partes)


def portao_da_fase(desafios: List[DesafioDeEntrada], conjunto: str) -> Optional[str]:
    """A chave do desafio mais fácil da fase, que serve de portão para a seguinte.

    O portão precisa ser passável: escolher o mais difícil da fase anterior
    fecharia a prova para quem mais precisa avançar.
    """
    da_fase = [d for d in desafios if d.conjunto == conjunto]
    if not da_fase:
        return None
    ordem = {"Fácil": 0, "Médio": 1, "Difícil": 2}
    mais_facil = min(da_fase, key=lambda d: ordem[nivel_canonico(d.nivel)])
    return chave_de(mais_facil.titulo)


def manifesto(desafios: List[DesafioDeEntrada], setor: Setor,
              fases_abertas: int) -> Dict:
    """O manifesto da biblioteca, com as ondas encadeadas pela cadeia do incidente.

    A evidência de uma fase entra uma vez só. O importador cria um arquivo de
    onda por desafio que o declara, de modo que apontar o mesmo conjunto em
    cinco desafios injetaria os mesmos eventos cinco vezes — inflando contagens
    e quebrando toda pergunta de "quantos". Por isso apenas o portão da fase
    carrega o arquivo, e os demais compartilham o pré-requisito dele: abrem no
    mesmo instante, sobre a evidência que ele trouxe.
    """
    portoes = {fase.conjunto: portao_da_fase(desafios, fase.conjunto) for fase in FASES}
    ordem_das_fases = {fase.conjunto: fase for fase in FASES}

    entradas = []
    for desafio in desafios:
        fase = ordem_das_fases[desafio.conjunto]
        nivel = nivel_canonico(desafio.nivel)
        anterior = next((f for f in FASES if f.ordem == fase.ordem - 1), None)
        requisito = (portoes.get(anterior.conjunto)
                     if anterior and fase.ordem > fases_abertas else None)
        chave = chave_de(desafio.titulo)
        carrega_a_evidencia = chave == portoes[fase.conjunto]
        entradas.append({
            "key": chave,
            "name": desafio.titulo,
            "category": desafio.categoria,
            "description": enunciado(desafio, setor, fase.nome, fase.chave),
            "flag": f"flag{{{desafio.flag}}}",
            "value": PONTOS_POR_NIVEL[nivel],
            "difficulty": nivel,
            "state": "visible",
            "prerequisites": [requisito] if requisito and requisito != chave else [],
            "log_file": f"logs/{fase.chave}.json" if carrega_a_evidencia else None,
            "hints": [{"content": aplicar(desafio.dica, setor), "cost": 0}]
                     if desafio.dica else [],
        })

    return {"format_version": 1,
            "package_key": f"cenario-{setor.chave}",
            "display_name": f"Cenário de {setor.nome} — {setor.organizacao}",
            "challenges": entradas}


def _recusar_resposta_repetida(conteudo: Dict) -> None:
    """Reprova quando dois desafios pedem coisas diferentes e aceitam a mesma resposta.

    Quem resolve um ganha o outro de graça, e o placar deixa de medir o que
    pretende. Aconteceu com dois desafios de firewall de aplicação que perguntam
    de formas distintas e terminam no mesmo endereço.
    """
    por_resposta: Dict[str, List[str]] = {}
    for entrada in conteudo["challenges"]:
        por_resposta.setdefault(entrada["flag"].strip().lower(), []).append(entrada["key"])
    repetidas = {resposta: chaves for resposta, chaves in por_resposta.items()
                 if len(chaves) > 1}
    if repetidas:
        detalhe = "; ".join(f"{resposta} em {', '.join(chaves)}"
                            for resposta, chaves in sorted(repetidas.items()))
        raise ValueError(f"Desafios diferentes com a mesma resposta: {detalhe}")


def _recusar_fase_orfa(conteudo: Dict, logs: Dict[str, List[Dict]]) -> None:
    """Reprova quando uma fase tem evidência e nenhum desafio que a traga.

    O pacote aceitaria calado: os eventos entrariam no arquivo e nunca no
    índice. Silêncio assim é o que deixa desafio insolúvel chegar ao competidor.
    """
    portadas = {entrada["log_file"].removeprefix("logs/").removesuffix(".json")
                for entrada in conteudo["challenges"] if entrada["log_file"]}
    orfas = sorted(set(logs) - portadas)
    if orfas:
        raise ValueError(
            f"Fases com evidência e sem desafio que a traga: {', '.join(orfas)}. "
            f"Cada fase precisa de ao menos um desafio, ou a evidência nunca entra.")


def escrever(destino: Path, conteudo: Dict, logs: Dict[str, List[Dict]]) -> None:
    with zipfile.ZipFile(destino, "w", zipfile.ZIP_DEFLATED) as pacote:
        pacote.writestr("manifest.json",
                        json.dumps(conteudo, ensure_ascii=False, indent=1))
        for nome, eventos in logs.items():
            pacote.writestr(f"logs/{nome}.json",
                            json.dumps(eventos, ensure_ascii=False))


def montar(inventario: Path, telemetria: Path, destino: Path,
           setor: Setor, inicio: datetime, fases_abertas: int) -> Dict:
    desafios = [DesafioDeEntrada(**registro)
                for registro in json.loads(inventario.read_text(encoding="utf-8"))]

    logs = {}
    for fase in FASES:
        origem = next(telemetria.glob(f"*{fase.conjunto}.json"), None)
        if origem is None:
            raise FileNotFoundError(f"Telemetria ausente para a fase {fase.chave}")
        # O conjunto que o competidor filtra é a fase, não a ferramenta de
        # origem. Dois acervos podem trazer telemetria do mesmo produto — o
        # acervo atual já tem `edr` e `ips` —, e uma pergunta escopada pelo
        # nome da ferramenta varreria os dois incidentes.
        logs[fase.chave] = reancorar(registros_de(origem), fase.chave,
                                     *janela_de(fase, inicio))

    conteudo = manifesto(desafios, setor, fases_abertas)
    _recusar_resposta_repetida(conteudo)
    _recusar_fase_orfa(conteudo, logs)
    escrever(destino, conteudo, logs)
    return {"desafios": len(conteudo["challenges"]),
            "eventos": sum(len(eventos) for eventos in logs.values()),
            "fases": len(logs)}


def executar() -> int:
    argumentos = argparse.ArgumentParser(description=__doc__)
    argumentos.add_argument("--inventario", required=True, type=Path)
    argumentos.add_argument("--telemetria", required=True, type=Path)
    argumentos.add_argument("--destino", required=True, type=Path)
    argumentos.add_argument("--setor", default="telecom")
    argumentos.add_argument("--inicio", default="2026-09-28T02:00")
    # Quatro fases abertas na largada. Com três, tudo depois da terceira
    # dependeria de um desafio só, e uma prova de público amplo não pode ter
    # gargalo único: quem não passa dele não tem o que fazer por quatro horas.
    argumentos.add_argument("--fases-abertas", type=int, default=4)
    opcoes = argumentos.parse_args()

    resumo = montar(opcoes.inventario, opcoes.telemetria, opcoes.destino,
                    setor_de(opcoes.setor), datetime.fromisoformat(opcoes.inicio),
                    opcoes.fases_abertas)
    print(f"  {opcoes.destino.name}: {resumo['desafios']} desafios, "
          f"{resumo['eventos']} eventos, {resumo['fases']} fases")
    return 0


if __name__ == "__main__":
    sys.exit(executar())
