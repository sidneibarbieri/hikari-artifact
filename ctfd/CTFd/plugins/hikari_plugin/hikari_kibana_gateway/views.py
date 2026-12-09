# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
from flask import abort, render_template, request, url_for
from flask_babel import gettext

from CTFd.plugins import bypass_csrf_protection
from CTFd.utils.decorators import authed_only
from CTFd.utils import get_config
from CTFd.utils.dates import ctf_ended, ctftime
from CTFd.utils.user import is_admin

from .activity import record_kibana_activity
from .export_guard import export_denial_reason
from .proxy import proxy_to_kibana
from .summary import atalhos_de_caca, construir_mapa_da_evidencia, estado_do_discover


KIBANA_METHODS = ("GET", "POST", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS")


def register(blueprint):
    blueprint.add_url_rule(
        "/hikari/siem",
        "siem_entrypoint",
        siem_entrypoint,
        methods=["GET"],
    )
    blueprint.add_url_rule(
        "/hikari/kibana",
        "kibana_gateway_root",
        kibana_gateway,
        defaults={"proxy_path": ""},
        methods=KIBANA_METHODS,
    )
    blueprint.add_url_rule(
        "/hikari/kibana/<path:proxy_path>",
        "kibana_gateway",
        kibana_gateway,
        methods=KIBANA_METHODS,
    )


@authed_only
def siem_entrypoint():
    _require_active_hunting_window()
    return render_template(
        "hikari-siem.html",
        mapa=construir_mapa_da_evidencia(),
        atalhos=atalhos_de_caca(),
        estado_do_discover=estado_do_discover,
        dashboard_url=(
            url_for("hikariplugin.kibana_gateway", proxy_path="app/dashboards")
            + "#/view/hikari-siem"
        ),
        discover_url=url_for("hikariplugin.kibana_gateway", proxy_path="app/discover"),
    )


@bypass_csrf_protection
@authed_only
def kibana_gateway(proxy_path: str):
    _require_active_hunting_window()
    body = request.get_data(cache=True)

    denial = _bulk_export_denial(proxy_path)
    if denial is not None:
        # Named explicitly so a refusal shows up in the activity log even on
        # paths the query classifier has no reason to recognise.
        record_kibana_activity(
            proxy_path, request.method, body, 403, event_type="kibana.export_denied"
        )
        abort(403, description=denial)

    response = proxy_to_kibana(proxy_path, body)
    record_kibana_activity(proxy_path, request.method, body, response.status_code)
    return response


def _bulk_export_denial(proxy_path: str):
    """Refuse bulk extraction for competitors, while organisers keep it.

    Whoever runs the competition still needs to export evidence and saved
    objects, so the restriction applies to the people being evaluated.
    """
    if is_admin():
        return None
    return export_denial_reason(proxy_path)


def _require_active_hunting_window() -> None:
    """O SIEM abre com a prova e, se ela oferece estudo depois do fim, continua aberto.

    A solução comentada manda refazer a busca no SIEM; fechá-lo no encerramento
    prometia uma lição que ninguém conseguia seguir. A exportação científica
    recorta pela janela da prova, então a consulta de estudo não entra nos dados.
    """
    if is_admin() or ctftime() or (ctf_ended() and get_config("view_after_ctf")):
        return
    abort(403, description=gettext("The SIEM investigation will be available during the competition."))
