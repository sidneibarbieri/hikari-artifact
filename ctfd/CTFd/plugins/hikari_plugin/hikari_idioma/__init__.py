# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
"""O idioma de cada tela: o catálogo do Hikari ao lado do CTFd, e quem escolhe.

O texto de origem é inglês; o português vive no catálogo em `translations/`.
A escolha segue a conta, depois o que o visitante escolheu nesta sessão, depois
o padrão da instalação, depois o navegador, e fica entre os idiomas que o
Hikari mantém completos.
"""

import re
from pathlib import Path
from typing import Dict, Optional, Tuple

from flask import Blueprint, Flask, abort, has_request_context, redirect, request, session, url_for
from flask_babel import get_locale
from pydantic import BaseModel

from CTFd.cache import clear_user_session
from CTFd.models import db
from CTFd.utils import get_config
from CTFd.utils.humanize.numbers import ordinalize
from CTFd.utils.user import authed, get_current_user, get_current_user_attrs
from CTFd.utils.validators import is_safe_url

from ..settings import settings

CATALOGO = Path(__file__).resolve().parents[1] / "translations"
PASTAS_DE_TRADUCAO = "BABEL_TRANSLATION_DIRECTORIES"
CHAVE_DA_SESSAO = "hikari_idioma"


class Idioma(BaseModel):
    """Um idioma que o Hikari mantém completo, com o nome na própria língua."""

    codigo: str
    nome: str
    tag_html: str
    sufixo_ordinal: Optional[str] = None


IDIOMAS: Tuple[Idioma, ...] = (
    Idioma(codigo="pt_BR", nome="Português", tag_html="pt-BR", sufixo_ordinal="º"),
    Idioma(codigo="en", nome="English", tag_html="en"),
)
POR_CODIGO: Dict[str, Idioma] = {idioma.codigo: idioma for idioma in IDIOMAS}


def idioma_valido(codigo: Optional[str]) -> Optional[str]:
    return codigo if codigo in POR_CODIGO else None


def idioma_da_conta() -> Optional[str]:
    return get_current_user_attrs().language if authed() else None


def idioma_da_instalacao() -> str:
    return (idioma_valido(get_config("default_locale"))
            or idioma_valido(settings().default_locale)
            or IDIOMAS[0].codigo)


def escolher_idioma() -> str:
    """Fora de uma requisição (tarefas e scripts), vale o padrão da instalação."""
    if not has_request_context():
        return idioma_da_instalacao()
    return (idioma_valido(idioma_da_conta())
            or idioma_valido(session.get(CHAVE_DA_SESSAO))
            or idioma_valido(get_config("default_locale"))
            or idioma_valido(settings().default_locale)
            or request.accept_languages.best_match(list(POR_CODIGO))
            or IDIOMAS[0].codigo)


def idioma_atual() -> Idioma:
    return POR_CODIGO.get(str(get_locale()), IDIOMAS[0])


def guardar_na_conta(codigo: str) -> None:
    usuario = get_current_user()
    usuario.language = codigo
    db.session.commit()
    clear_user_session(user_id=usuario.id)


def pagina_de_origem() -> str:
    origem = request.referrer
    return origem if origem and is_safe_url(origem) else url_for("views.static_html")


def trocar_idioma(codigo: str):
    if not idioma_valido(codigo):
        abort(404)
    session[CHAVE_DA_SESSAO] = codigo
    if authed():
        guardar_na_conta(codigo)
    return redirect(pagina_de_origem())


def colocacao(lugar: Optional[str]) -> str:
    """O CTFd entrega a colocação já em ordinal inglês ("1st"); a tela escreve no idioma dela."""
    numero = re.match(r"\d+", str(lugar or ""))
    if numero is None:
        return ""
    sufixo = idioma_atual().sufixo_ordinal
    return f"{numero.group()}{sufixo}" if sufixo else ordinalize(int(numero.group()))


def contexto_das_telas() -> dict:
    return {"idiomas": IDIOMAS, "idioma_atual": idioma_atual()}


def register(app: Flask) -> None:
    """Junta o catálogo do Hikari ao do CTFd; o carregado depois prevalece."""
    pastas = app.config.get(PASTAS_DE_TRADUCAO, "translations")
    app.config[PASTAS_DE_TRADUCAO] = f"{pastas};{CATALOGO}"
    app.extensions["babel"].locale_selector_func = escolher_idioma
    app.context_processor(contexto_das_telas)
    app.add_template_filter(colocacao, name="colocacao")
    rotas = Blueprint("hikari_idioma", __name__)
    rotas.add_url_rule("/idioma/<codigo>", endpoint="trocar", view_func=trocar_idioma, methods=["POST"])
    app.register_blueprint(rotas)
