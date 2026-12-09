# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
import re
from typing import List

from flask_babel import gettext
from pydantic import BaseModel, validator

ESPACOS = re.compile(r"\s+")
LETRAS_DE_NOME = re.compile(r"^[^\W\d_]+(?:[ '’.-][^\W\d_]+)*\.?$")


class NomeCompleto(BaseModel):
    """O nome como vai impresso: ao menos nome e sobrenome, só letras e separadores de nome."""

    valor: str

    @validator("valor")
    def nome_de_pessoa(cls, bruto: str) -> str:
        nome = ESPACOS.sub(" ", bruto).strip()
        if not 5 <= len(nome) <= 120:
            raise ValueError(gettext("Enter the full name, between 5 and 120 characters."))
        if len(nome.split(" ")) < 2:
            raise ValueError(gettext("Enter first and last name."))
        if not LETRAS_DE_NOME.match(nome):
            raise ValueError(gettext("Use only letters, spaces, apostrophe, period and hyphen."))
        return nome


class SituacaoDoParticipante(BaseModel):
    """O que a plataforma sabe da pessoa, lido do banco antes de decidir."""

    competicao_encerrada: bool
    tem_equipe: bool
    atuou_na_prova: bool
    respondeu_questionario: bool


class Elegibilidade(BaseModel):
    pode_emitir: bool
    pendencias: List[str]


class Certificado(BaseModel):
    """O documento como a tela o desenha."""

    codigo: str
    nome_completo: str
    equipe: str
    evento: str
    data: str
    duracao: str
    emitido_em: str
    realizacao: List[str] = []
    apoio: List[str] = []


class Emissor(BaseModel):
    """Quem assina o certificado e onde ele é conferido; muda de instalação para instalação."""

    nome: str
    instituicao: str
    endereco: str
