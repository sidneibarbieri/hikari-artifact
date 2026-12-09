# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
"""O esquema do pacote de dados de uma edição.

Cada classe é uma tabela do pacote; as descrições dos campos geram o dicionário
de dados. Mudar o significado ou a forma de um campo exige nova versão do
esquema: edições exportadas em versões diferentes só se comparam pelo que as
duas versões têm em comum.
"""

from datetime import datetime
from typing import Any, Dict, List, Optional, Type

from pydantic import BaseModel, Field

VERSAO_DO_ESQUEMA = "1.2.0"


class Registro(BaseModel):
    class Config:
        extra = "forbid"


class Cenario(Registro):
    impressao: str = Field(..., description="Impressão do conteúdo dos desafios e da evidência; igual em duas edições significa o mesmo cenário.")
    desafios: int = Field(..., description="Quantidade de desafios publicados.")


class Plataforma(Registro):
    produto: str = Field(..., description="Nome da obra.")
    versao: str = Field(..., description="Versão da plataforma que conduziu a edição.")


class Edicao(Registro):
    esquema: str = Field(..., description="Versão do esquema deste pacote.")
    chave: str = Field(..., description="Identificador da execução na plataforma.")
    nome: str = Field(..., description="Nome público da edição.")
    modo: str = Field(..., description="'teams' quando a pontuação é por equipe; 'users' quando é individual.")
    inicio: datetime = Field(..., description="Início da prova, em UTC.")
    fim: datetime = Field(..., description="Fim da prova, em UTC.")
    duracao_minutos: int = Field(..., description="Duração programada da prova.")
    limite_por_equipe: Optional[int] = Field(None, description="Máximo de pessoas por equipe; vazio quando não há limite.")
    aulas: str = Field(..., description="Quando a solução comentada abria: 'never', 'after_end' (só depois da prova) ou "
                       "'during' (durante a prova, ao custo dos pontos do desafio). Com 'during', um acerto pode ter "
                       "vindo de resposta repassada por quem abriu a aula; veja aulas_abertas.")
    consentimento: str = Field(..., description="Onde o termo de pesquisa foi colhido: 'platform' (a plataforma pediu o "
                               "aceite, e só entra quem aceitou) ou 'external' (a organização colheu fora dela).")
    versao_do_termo: Optional[str] = Field(None, description="Versão do termo aceito na plataforma; vazio com 'external'.")
    sem_aceite: int = Field(..., description="Competidores deixados fora do pacote por não terem aceitado o termo em vigor.")
    cenario: Cenario = Field(..., description="O cenário jogado; veja a seção cenario.")
    plataforma: Plataforma = Field(..., description="A plataforma que conduziu a prova; veja a seção plataforma.")
    exportado_em: datetime = Field(..., description="Momento da exportação, em UTC.")
    contagens: Dict[str, int] = Field(..., description="Linhas de cada tabela do pacote.")


class Desafio(Registro):
    id: int = Field(..., description="Id do desafio nesta edição; liga as demais tabelas.")
    chave: Optional[str] = Field(None, description="Chave estável do desafio na biblioteca; compara o mesmo desafio entre edições.")
    nome: str = Field(..., description="Título exibido.")
    categoria: str = Field(..., description="Tática do MITRE ATT&CK usada como categoria.")
    dificuldade: Optional[str] = Field(None, description="Fácil, Médio ou Difícil, como anunciado ao competidor.")
    valor: int = Field(..., description="Pontos do acerto.")
    pre_requisitos: List[int] = Field(..., description="Ids dos desafios que precisam ser resolvidos antes deste.")
    abre_na_largada: bool = Field(..., description="Visível desde o início da prova, sem pré-requisito.")
    traz_evidencia: bool = Field(..., description="Libera uma onda de eventos no SIEM quando abre.")
    respostas_aceitas: int = Field(..., description="Quantidade de formas de resposta aceitas.")
    dicas: int = Field(..., description="Quantidade de dicas.")
    custo_das_dicas: int = Field(..., description="Soma dos custos das dicas, em pontos.")


class Equipe(Registro):
    equipe: str = Field(..., description="Pseudônimo da equipe (E01, E02…), por tamanho decrescente.")
    integrantes: int = Field(..., description="Pessoas na equipe ao fim da prova.")


class Competidor(Registro):
    pessoa: str = Field(..., description="Pseudônimo da pessoa (C001, C002…).")
    equipe: Optional[str] = Field(None, description="Pseudônimo da equipe; vazio sem equipe.")


class Momento(Registro):
    em: datetime = Field(..., description="Momento registrado pelo servidor, em UTC.")
    segundos_de_prova: float = Field(..., description="Segundos desde o início da prova; compara edições em tempo relativo.")


class Submissao(Momento):
    pessoa: str = Field(..., description="Quem enviou.")
    equipe: Optional[str] = Field(None, description="Equipe de quem enviou.")
    desafio_id: int = Field(..., description="Desafio respondido.")
    correta: bool = Field(..., description="A resposta foi aceita.")
    resposta: str = Field(..., description="Texto enviado, como digitado.")


class Acerto(Momento):
    pessoa: str = Field(..., description="Quem acertou.")
    equipe: Optional[str] = Field(None, description="Equipe que pontuou.")
    desafio_id: int = Field(..., description="Desafio resolvido.")
    primeiro_da_prova: bool = Field(..., description="Primeiro acerto deste desafio na edição.")


class DicaComprada(Momento):
    pessoa: str = Field(..., description="Quem abriu a dica.")
    equipe: Optional[str] = Field(None, description="Equipe que pagou a dica.")
    desafio_id: int = Field(..., description="Desafio da dica.")
    custo: int = Field(..., description="Pontos descontados.")


class AulaAberta(Momento):
    pessoa: str = Field(..., description="Quem abriu a solução comentada.")
    equipe: Optional[str] = Field(None, description="Equipe de quem abriu; no modo teams, a equipe inteira perde os pontos do desafio.")
    desafio_id: int = Field(..., description="Desafio cuja solução foi aberta.")
    ja_resolvido: bool = Field(..., description="A conta já tinha resolvido o desafio: a aula foi revisão e nenhum ponto se perdeu.")


class OndaLiberada(Momento):
    desafio_id: int = Field(..., description="Desafio cuja evidência entrou no SIEM.")
    equipe: Optional[str] = Field(None, description="Equipe cujo acerto liberou a onda; vazio nas ondas da largada.")
    eventos: int = Field(..., description="Eventos publicados no SIEM.")


class Evento(Momento):
    evento: str = Field(..., description="Tipo do evento: kibana.query, challenge.view, challenge.attempt, user.login…")
    pessoa: str = Field(..., description="Quem agiu.")
    equipe: Optional[str] = Field(None, description="Equipe de quem agiu.")
    alvo_tipo: Optional[str] = Field(None, description="Entidade afetada: desafio, rota do Kibana…")
    alvo_id: Optional[int] = Field(None, description="Id do alvo, quando numérico; para desafios, o desafio_id.")
    carga: Dict[str, Any] = Field(..., description="Detalhes do evento; nas consultas ao SIEM, a consulta e seus fatos.")


class Resposta(Momento):
    pessoa: str = Field(..., description="Quem respondeu o questionário.")
    equipe: Optional[str] = Field(None, description="Equipe de quem respondeu.")
    respostas: Dict[str, Any] = Field(..., description="Respostas do questionário, com os nomes de campo do formulário; "
                                       "language diz o idioma em que foi respondido e falta nas respostas anteriores à 1.4.0, todas em português.")


class Classificacao(Registro):
    posicao: int = Field(..., description="Posição no placar oficial ao fim da prova. Contas fora do pacote não têm linha, "
                         "e a posição das demais continua a do placar.")
    conta: str = Field(..., description="Equipe (modo teams) ou pessoa (modo users) que pontuou.")
    pontos: int = Field(..., description="Pontuação final, já descontadas as dicas.")


# Nome do arquivo de cada tabela no pacote e o registro que ele contém.
TABELAS: Dict[str, Type[Registro]] = {
    "desafios": Desafio,
    "equipes": Equipe,
    "competidores": Competidor,
    "submissoes": Submissao,
    "acertos": Acerto,
    "dicas_compradas": DicaComprada,
    "aulas_abertas": AulaAberta,
    "ondas": OndaLiberada,
    "eventos": Evento,
    "questionario": Resposta,
    "classificacao": Classificacao,
}
