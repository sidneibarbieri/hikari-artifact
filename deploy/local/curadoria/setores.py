# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
"""O contexto setorial que veste um desafio.

Um SOC é o mesmo em toda infraestrutura crítica: firewall, EDR, NAC, diretório e
WAF produzem a mesma telemetria num banco, numa operadora ou numa distribuidora
de energia. O que muda é o enquadramento — quem é a organização, como os ativos
se chamam, e o que se perde quando o incidente avança.

Por isso o desafio é escrito uma vez, com marcadores, e vestido na curadoria. O
que chega ao banco é texto puro: nenhum motor de template no caminho da
requisição, e as conferências de determinismo continuam lendo exatamente aquilo
que o competidor vai ler.
"""

import re
from typing import Dict

from pydantic import BaseModel

MARCADOR = re.compile(r"\{\{\s*([a-z_]+)\s*\}\}")


class Setor(BaseModel):
    """Como um enunciado fala do ambiente em que o incidente acontece."""

    chave: str
    nome: str
    organizacao: str
    # O que a organização opera, na voz de quem escreve um relatório interno.
    operacao: str
    # O ativo cuja perda dói primeiro. Ancora a urgência sem exagero.
    ativo_critico: str
    # O que acontece se a investigação falhar. Evita heroísmo vazio.
    consequencia: str


SETORES: Dict[str, Setor] = {
    "telecom": Setor(
        chave="telecom",
        nome="telecomunicações",
        organizacao="Nortelo Telecom",
        operacao="a rede de banda larga e os serviços a assinantes",
        ativo_critico="a rede de acesso e o provisionamento de assinantes",
        consequencia="interrupção de serviço para assinantes e violação de acordo de nível",
    ),
    "financeiro": Setor(
        chave="financeiro",
        nome="serviços financeiros",
        organizacao="Nauvex Financeira",
        operacao="o portal de clientes e os sistemas de liquidação",
        ativo_critico="o portal de clientes e a base de contas",
        consequencia="fraude em contas de clientes e sanção do regulador",
    ),
    "energia": Setor(
        chave="energia",
        nome="energia elétrica",
        organizacao="Brivalte Energia",
        operacao="a rede de distribuição e o centro de operações",
        ativo_critico="a supervisão da rede de distribuição",
        consequencia="perda de visibilidade da rede e risco ao fornecimento",
    ),
}


def campos_de(setor: Setor) -> Dict[str, str]:
    return {"organizacao": setor.organizacao, "setor": setor.nome,
            "operacao": setor.operacao, "ativo_critico": setor.ativo_critico,
            "consequencia": setor.consequencia}


def marcadores_em(texto: str) -> set:
    return set(MARCADOR.findall(texto))


def aplicar(texto: str, setor: Setor) -> str:
    """Veste o texto com o setor, e recusa marcador que o setor não preenche.

    Marcador desconhecido estoura aqui, na curadoria, em vez de chegar ao
    competidor como `{{ativo}}` no meio do enunciado.
    """
    campos = campos_de(setor)
    desconhecidos = marcadores_em(texto) - set(campos)
    if desconhecidos:
        raise ValueError(
            f"O setor {setor.chave} não preenche: {', '.join(sorted(desconhecidos))}")
    return MARCADOR.sub(lambda achado: campos[achado.group(1)], texto)


def setor_de(chave: str) -> Setor:
    if chave not in SETORES:
        raise ValueError(f"Setor desconhecido: {chave}. "
                         f"Disponíveis: {', '.join(sorted(SETORES))}")
    return SETORES[chave]
