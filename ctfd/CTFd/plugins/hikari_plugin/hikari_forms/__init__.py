# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
"""Formulário do aviso por e-mail às equipes."""

from wtforms import SelectMultipleField, TextAreaField
from wtforms.validators import InputRequired

from CTFd.forms import BaseForm
from CTFd.forms.fields import SubmitField
from CTFd.models import Teams


def FormularioDeAviso(*args, **kwargs):
    """O aviso é escrito uma vez e enviado às equipes marcadas, em ordem alfabética."""
    equipes = [(str(equipe.id), equipe.name) for equipe in Teams.query.order_by(Teams.name)]

    class Aviso(BaseForm):
        message = TextAreaField("Mensagem", id="message-area", validators=[InputRequired()])
        team_selection = SelectMultipleField("Equipes", id="team-selection-field",
                                             choices=equipes, validators=[InputRequired()])
        submit = SubmitField("Enviar aviso")

    return Aviso(*args, **kwargs)
