# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Ver LICENSE.
"""Cadastro e edição de um desafio Hikari pelo painel da organização.

O desafio Hikari leva, além dos campos do CTFd, o arquivo JSON com os registros
que a sua resolução libera no SIEM. As telas de criação e edição do tipo postam
aqui; os endereços e os nomes de rota são os que essas telas e os testes usam.
"""

from typing import Optional

from flask import current_app, flash, redirect, url_for
from flask_wtf import FlaskForm
from sqlalchemy.exc import IntegrityError
from werkzeug.utils import secure_filename
from wtforms import FileField, IntegerField, StringField
from wtforms.validators import DataRequired

from CTFd.forms import CTFdCSRF
from CTFd.forms.fields import SubmitField
from CTFd.models import db
from CTFd.utils.decorators import admins_only
from CTFd.utils.uploads import get_uploader

from ..hikari_models import DesafioHikariModelo, HikariFiles

ARQUIVO_REPETIDO = "Já existe um arquivo de registros com esse nome. Renomeie o arquivo e envie de novo."
SEM_ARQUIVO = "None"


class FormularioDeDesafio(FlaskForm):
    """Os campos que as telas de criação e edição do tipo Hikari enviam."""

    class Meta:
        csrf = True
        csrf_class = CTFdCSRF
        csrf_field_name = "nonce"

    challenge_id = IntegerField("Identificador")
    name = StringField("Nome", validators=[DataRequired()])
    category = StringField("Categoria", validators=[DataRequired()])
    description = StringField("Enunciado", validators=[DataRequired()])
    value = IntegerField("Pontos", validators=[DataRequired()])
    max_attempts = IntegerField("Tentativas")
    state = StringField("Estado")
    connection_info = StringField("Conexão")
    type = StringField("Tipo")
    log_filename = StringField("Arquivo de registros atual")
    file_log = FileField("Arquivo de registros (JSON)")
    submit = SubmitField("Salvar")


def guardar_arquivo(enviado) -> Optional[str]:
    """Guarda o JSON enviado e devolve o nome pelo qual o desafio o referencia."""
    if enviado is None or not enviado.filename:
        return None
    nome = secure_filename(enviado.filename)
    local = get_uploader().upload(file_obj=enviado, filename=nome)
    db.session.add(HikariFiles(filename=nome, location=local))
    return nome


def trocar_arquivo(nome_atual: Optional[str], enviado) -> Optional[str]:
    """Substitui o arquivo de registros do desafio pelo recém-enviado."""
    anterior = HikariFiles.query.filter_by(filename=nome_atual).one_or_none()
    if anterior is not None:
        get_uploader().delete(anterior.location)
        db.session.delete(anterior)
    return guardar_arquivo(enviado)


def recusar(motivo: str, formulario: FormularioDeDesafio):
    current_app.logger.warning("hikari.desafio: %s %s", motivo, formulario.errors)
    flash(motivo, "danger")
    return redirect(url_for("admin.challenges_new"))


@admins_only
def criar():
    formulario = FormularioDeDesafio()
    if not formulario.validate_on_submit():
        return recusar("O desafio não foi criado: confira os campos.", formulario)
    desafio = DesafioHikariModelo(
        name=formulario.name.data, category=formulario.category.data,
        description=formulario.description.data, value=formulario.value.data,
        type="hikari", state="visible", max_attempts=0,
        log_filename=guardar_arquivo(formulario.file_log.data))
    db.session.add(desafio)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return recusar(ARQUIVO_REPETIDO, formulario)
    return redirect(url_for("admin.challenges_listing"))


@admins_only
def editar():
    formulario = FormularioDeDesafio()
    if not formulario.validate_on_submit():
        return recusar("O desafio não foi alterado: confira os campos.", formulario)
    desafio = DesafioHikariModelo.query.filter_by(id=formulario.challenge_id.data).first_or_404()
    nome_do_arquivo = None if formulario.log_filename.data == SEM_ARQUIVO else formulario.log_filename.data
    if formulario.file_log.data:
        nome_do_arquivo = trocar_arquivo(nome_do_arquivo, formulario.file_log.data)
    for campo in ("name", "category", "description", "value", "max_attempts", "state",
                  "connection_info"):
        setattr(desafio, campo, getattr(formulario, campo).data)
    desafio.log_filename = nome_do_arquivo
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return recusar(ARQUIVO_REPETIDO, formulario)
    flash("Desafio atualizado.", "success")
    return redirect(url_for("admin.challenges_detail", challenge_id=desafio.id))


def register(blueprint) -> None:
    blueprint.add_url_rule("/admin/hikari/add-challenge", endpoint="hk_add_challenge",
                           view_func=criar, methods=["POST"])
    blueprint.add_url_rule("/admin/hikari/patch-challenge", endpoint="hk_patch_challenge",
                           view_func=editar, methods=["POST"])
