# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
"""Admin-only e-mail broadcast to selected teams.

The page used to redirect as if every message had gone out. Without a mail
server CTFd returns a refusal instead of sending, and nobody saw it: the
organizer believed the teams had been told. The result of each send is now
counted and shown, and the page says up front when e-mail is not configured.
"""

from typing import List, Sequence, Tuple

from flask import flash, redirect, render_template, request, url_for
from flask_babel import ngettext

from CTFd.models import Users
from CTFd.utils.config import get_mail_provider
from CTFd.utils.decorators import admins_only
from CTFd.utils.email import sendmail as enviar_email

from ..hikari_forms import FormularioDeAviso


def register(blueprint) -> None:
    """Attach the /admin/hikari-notify route to the plugin blueprint."""
    blueprint.add_url_rule("/admin/hikari-notify", endpoint="hikari_notify",
                           view_func=notify, methods=["GET", "POST"])


def competitors_of(team_ids: Sequence[str]) -> List[Users]:
    """Visible competitor accounts of the chosen teams; administrators are left out."""
    return (Users.query
            .filter(Users.team_id.in_([int(team_id) for team_id in team_ids]),
                    Users.type == "user", Users.banned.is_(False))
            .all())


def send_to(users: Sequence[Users], message: str) -> Tuple[int, List[str]]:
    """Send the message to each account and return how many went out and why others did not."""
    enviados, recusas = 0, []
    for conta in users:
        sucesso, motivo = enviar_email(conta.email, message)
        if sucesso:
            enviados += 1
        else:
            recusas.append(str(motivo))
    return enviados, recusas


@admins_only
def notify():
    form = FormularioDeAviso(request.form)
    email_configurado = get_mail_provider() is not None
    if request.method == "POST" and form.validate():
        destinatarios = competitors_of(form.team_selection.data)
        enviados, recusas = send_to(destinatarios, form.message.data)
        if recusas:
            flash(ngettext(
                "Sent to %(enviados)s of %(num)s competitor. Mail server refusal: %(recusa)s",
                "Sent to %(enviados)s of %(num)s competitors. Mail server refusal: %(recusa)s",
                len(destinatarios), enviados=enviados, recusa=recusas[0]), "danger")
        else:
            flash(ngettext("Sent to %(num)s competitor.", "Sent to %(num)s competitors.", enviados),
                  "success")
        return redirect(url_for("hikariplugin.hikari_notify"))
    return render_template("hikari-notify.html", form=form, email_configurado=email_configurado)
