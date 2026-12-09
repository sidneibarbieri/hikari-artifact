# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
"""Exporta o pacote científico de uma edição e, à parte, a correspondência privada.

O pacote vai para os pesquisadores. A correspondência liga cada pseudônimo à
conta real e fica com o operador: é ela que permite atender a um pedido de
exclusão ou de acesso do titular depois da exportação.
"""

import csv
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Iterable, List

from CTFd.models import Teams, Users

from ..hikari_challenge_library.exporter import export_library
from ..hikari_consentimento import servico as termo
from ..hikari_challenge_library.impressao import impressao
from ..hikari_version import PRODUTO, VERSAO
from . import extracao
from .esquema import VERSAO_DO_ESQUEMA, Cenario, Edicao, Plataforma, Registro
from .extracao import Janela
from .pacote import compactar, escrever_documentos, escrever_manifesto, escrever_tabelas
from .pseudonimos import Conta, Pseudonimos, atribuir


def _tabelas(chave: str, modo: str, janela: Janela, contas: List[Conta], participantes: List[Conta],
             pseudonimos: Pseudonimos) -> Dict[str, Iterable[Registro]]:
    return {
        "desafios": extracao.desafios(),
        "equipes": extracao.equipes(contas, pseudonimos),
        "competidores": extracao.competidores(pseudonimos, participantes),
        "submissoes": extracao.submissoes(janela, pseudonimos),
        "acertos": extracao.acertos(janela, pseudonimos),
        "dicas_compradas": extracao.dicas_compradas(janela, pseudonimos),
        "aulas_abertas": extracao.aulas_abertas(janela, pseudonimos, contas),
        "ondas": extracao.ondas(janela, pseudonimos),
        "eventos": extracao.eventos(chave, janela, pseudonimos),
        "questionario": extracao.questionario(chave, janela, pseudonimos),
        "classificacao": extracao.classificacao(modo, pseudonimos),
    }


def _cenario(desafios: int) -> Cenario:
    pacote_do_cenario = export_library("impressao-da-edicao", "Impressão da edição")
    return Cenario(impressao=impressao(pacote_do_cenario), desafios=desafios)


def participantes_da_pesquisa(contas: List[Conta]) -> List[Conta]:
    """Quem entra no pacote: com o termo colhido na plataforma, só quem aceitou a
    versão em vigor; com o termo colhido fora dela, todo competidor."""
    if not termo.exigido():
        return list(contas)
    aceitaram = termo.contas_que_aceitaram()
    return [conta for conta in contas if conta.conta_id in aceitaram]


def _edicao(execucao, contagens: Dict[str, int], sem_aceite: int) -> Edicao:
    return Edicao(
        esquema=VERSAO_DO_ESQUEMA, chave=execucao.key, nome=execucao.name, modo=execucao.scoring_mode,
        inicio=extracao.em_utc(execucao.starts_at), fim=extracao.em_utc(execucao.ends_at),
        duracao_minutos=execucao.duration_minutes, limite_por_equipe=execucao.team_size_limit,
        aulas=execucao.lesson_policy,
        consentimento=termo.modo(), versao_do_termo=termo.VERSAO_DO_TERMO if termo.exigido() else None,
        sem_aceite=sem_aceite,
        cenario=_cenario(contagens["desafios"]), plataforma=Plataforma(produto=PRODUTO, versao=VERSAO),
        exportado_em=datetime.now(timezone.utc), contagens=contagens)


def escrever_correspondencia(destino: Path, pseudonimos: Pseudonimos) -> None:
    with destino.open("w", encoding="utf-8", newline="") as arquivo:
        escritor = csv.writer(arquivo)
        escritor.writerow(["pseudonimo", "tipo", "id", "nome"])
        for equipe_id, rotulo in sorted(pseudonimos.equipes.items(), key=lambda par: par[1]):
            escritor.writerow([rotulo, "equipe", equipe_id, Teams.query.get(equipe_id).name])
        for conta_id, rotulo in sorted(pseudonimos.pessoas.items(), key=lambda par: par[1]):
            escritor.writerow([rotulo, "pessoa", conta_id, Users.query.get(conta_id).name])
    destino.chmod(0o600)


def exportar(chave: str, destino: Path) -> Path:
    """Gera o .zip do pacote e a correspondência privada em `destino`; devolve o .zip."""
    execucao = extracao.execucao(chave)
    janela = Janela(execucao)
    contas = extracao.contas_de_competidores()
    participantes = participantes_da_pesquisa(contas)
    pseudonimos = atribuir(participantes)
    pasta = destino / f"hikari-{chave}-dados-v{VERSAO_DO_ESQUEMA}"
    contagens = escrever_tabelas(pasta, _tabelas(chave, execucao.scoring_mode, janela, contas, participantes,
                                                   pseudonimos))
    escrever_documentos(pasta, _edicao(execucao, contagens, sem_aceite=len(contas) - len(participantes)))
    escrever_manifesto(pasta)
    pacote = compactar(pasta)
    shutil.rmtree(pasta)
    escrever_correspondencia(destino / f"hikari-{chave}-correspondencia-PRIVADA.csv", pseudonimos)
    return pacote
