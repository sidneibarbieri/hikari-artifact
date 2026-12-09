# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
"""O termo no cadastro e a porta para quem entrou sem aceitá-lo.

O cadastro por formulário traz a caixa obrigatória; quem entra pelo Google,
ou tinha conta antes do termo, encontra a página do termo antes de qualquer
outra. Administradores ficam de fora: não são sujeitos da pesquisa.
"""

from flask import Flask, redirect, render_template, request, session, url_for
from flask_babel import gettext

from CTFd.utils.helpers import error_for
from CTFd.utils.user import get_current_user

from . import servico

CAMPO = "hikari_termo_de_pesquisa"
ROTA_DO_TERMO = "hikariplugin.hikari_termo"
LIVRES = frozenset({ROTA_DO_TERMO, "auth.logout", "views.static_html", "views.themes",
                    "views.themes_beta", "static"})


def _marcou() -> bool:
    return request.form.get(CAMPO) == "aceito"


def _exigir_no_cadastro():
    if request.endpoint != "auth.register" or request.method != "POST" or not servico.exigido():
        return None
    if not _marcou():
        error_for(endpoint="auth.register",
                  message=gettext("To compete, accept the research consent term."))
        return redirect(url_for("auth.register"))
    return None


def _registrar_no_cadastro(resposta):
    """O CTFd cria a conta e já abre a sessão; o aceite marcado no formulário
    vale para essa conta."""
    cadastrou = request.endpoint == "auth.register" and request.method == "POST" and session.get("id")
    if cadastrou and servico.exigido() and _marcou():
        servico.registrar(session["id"])
    return resposta


def _livre() -> bool:
    endpoint = request.endpoint or ""
    return endpoint in LIVRES or endpoint.startswith("api.") or request.path.startswith("/plugins/")


def _porta():
    if not servico.exigido() or _livre() or session.get("id") is None:
        return None
    pessoa = get_current_user()
    if pessoa is None or pessoa.type == "admin" or servico.aceitou(pessoa.id):
        return None
    return redirect(url_for(ROTA_DO_TERMO, next=request.full_path))


def termo():
    pessoa = get_current_user()
    destino = request.args.get("next") or "/"
    if not destino.startswith("/") or destino.startswith("//"):
        destino = "/"
    if request.method == "POST" and pessoa is not None:
        if _marcou():
            servico.registrar(pessoa.id)
            return redirect(destino)
        return render_template("hikari-termo.html", destino=destino, faltou_marcar=True)
    return render_template("hikari-termo.html", destino=destino, faltou_marcar=False)


def register(app: Flask, blueprint) -> None:
    blueprint.add_url_rule("/hikari/termo", endpoint="hikari_termo", view_func=termo, methods=["GET", "POST"])
    app.before_request(_exigir_no_cadastro)
    app.before_request(_porta)
    app.after_request(_registrar_no_cadastro)
    app.add_template_global(servico.exigido, name="termo_de_pesquisa_exigido")
    app.add_template_global(servico.VERSAO_DO_TERMO, name="versao_do_termo")
