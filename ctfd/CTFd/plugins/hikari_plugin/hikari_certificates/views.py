# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
from flask import Response, abort, redirect, render_template, request, session, url_for
from pydantic import ValidationError

from CTFd.utils.decorators import authed_only
from CTFd.utils.user import get_current_user

from . import service
from .documento import gerar_pdf
from .dto import NomeCompleto
from .policy import elegibilidade


def register(blueprint) -> None:
    blueprint.add_url_rule("/hikari/certificado", "certificado", meu_certificado, methods=["GET", "POST"])
    blueprint.add_url_rule("/hikari/certificado/pdf", "certificado_pdf", meu_certificado_em_pdf, methods=["GET"])
    blueprint.add_url_rule("/hikari/certificado/<codigo>", "certificado_publico", verificar, methods=["GET"])


@authed_only
def meu_certificado():
    user = get_current_user()
    execucao = service.execucao_do_certificado()
    situacao = elegibilidade(service.situacao_de(user, execucao))
    registro = service.certificado_de(user, execucao) if execucao else None
    erro = None
    if request.method == "POST" and situacao.pode_emitir:
        try:
            nome = NomeCompleto(valor=request.form.get("nome_completo", ""))
        except ValidationError as falha:
            erro = falha.errors()[0]["msg"]
        else:
            service.emitir(user, execucao, nome)
            return redirect(url_for("hikariplugin.certificado"))
    return render_template(
        "hikari-certificado.html",
        situacao=situacao,
        certificado=service.para_exibir(registro) if registro else None,
        evento=execucao.name if execucao else None,
        erro=erro,
        nome_digitado=request.form.get("nome_completo", ""),
        csrf_nonce=session.get("nonce"),
    )


@authed_only
def meu_certificado_em_pdf():
    execucao = service.execucao_do_certificado()
    registro = service.certificado_de(get_current_user(), execucao) if execucao else None
    if registro is None:
        abort(404)
    endereco = url_for("hikariplugin.certificado_publico", codigo=registro.code, _external=True)
    documento = gerar_pdf(service.para_exibir(registro), service.emissor_desta_instalacao(endereco), endereco)
    return Response(documento, mimetype="application/pdf", headers={
        "Content-Disposition": f'attachment; filename="certificado-hikari-{registro.code}.pdf"'})


def verificar(codigo: str):
    registro = service.por_codigo(codigo)
    if registro is None:
        abort(404)
    return render_template("hikari-certificado.html", situacao=None, verificacao=True,
                           certificado=service.para_exibir(registro), evento=registro.event_name,
                           erro=None, nome_digitado="", csrf_nonce=None)
