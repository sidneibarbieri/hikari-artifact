# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Ver LICENSE.
from flask import Blueprint, current_app, redirect, url_for
from sqlalchemy import event, inspect
from CTFd.plugins import (
    register_admin_plugin_menu_bar,
    register_admin_plugin_script,
    register_admin_plugin_stylesheet,
    register_plugin_assets_directory,
    register_plugin_script,
    register_plugin_stylesheet,
)
import os

from CTFd.models import Teams, Users, db
from CTFd.utils.email import sendmail as enviar_email

from .hikari_kibana import KibanaHelper
from . import hikari_desafios
from CTFd.plugins.hikari_plugin import hikari_activity
from CTFd.plugins.hikari_plugin import hikari_auth
from CTFd.plugins.hikari_plugin import hikari_feedback
from CTFd.plugins.hikari_plugin import hikari_guidance
from CTFd.plugins.hikari_plugin import hikari_kibana_gateway
from CTFd.plugins.hikari_plugin import hikari_live
from CTFd.plugins.hikari_plugin import hikari_research
from CTFd.plugins.hikari_plugin.settings import settings

from CTFd.plugins.hikari_plugin import hikari_competitions
from CTFd.plugins.hikari_plugin import hikari_challenge_library




def load(app):
    # Import the model before create_all so a fresh installation includes it.
    from CTFd.plugins.hikari_plugin.hikari_challenge_library.models import (
        ChallengeLibraryImport,
        ChallengeLibraryEntry,
    )
    from CTFd.plugins.hikari_plugin.hikari_competitions.models import CompetitionRun
    from CTFd.plugins.hikari_plugin.hikari_team_requests.models import TeamMembershipRequest
    from CTFd.plugins.hikari_plugin.hikari_lessons.models import (
        ChallengeLesson,
        LessonUnlock,
    )
    del ChallengeLibraryImport
    del ChallengeLibraryEntry
    del CompetitionRun
    del TeamMembershipRequest
    from CTFd.plugins.hikari_plugin.hikari_certificates.models import ParticipationCertificate
    from CTFd.plugins.hikari_challenge.hikari_waves.models import WaveRelease
    del ChallengeLesson
    del LessonUnlock
    del ParticipationCertificate
    del WaveRelease

    db.create_all()
    from CTFd.plugins.hikari_plugin.hikari_activity.schema import ensure_activity_schema
    from CTFd.plugins.hikari_plugin.hikari_competitions.schema import (
        ensure_competition_schema,
    )

    ensure_activity_schema()
    ensure_competition_schema()

    # Observe HTTP traffic and emit activity records to DB + Kafka.
    hikari_activity.register(app)
    from CTFd.plugins.hikari_plugin import hikari_seguranca
    hikari_seguranca.register(app)
    from CTFd.plugins.hikari_plugin import hikari_pontos_iniciais
    hikari_pontos_iniciais.register()

    register_plugin_assets_directory(app, base_path="/plugins/hikari_plugin/assets/")

    # Inject Hikari dark-mode CSS into every admin page. CTFd's admin/base.html
    # iterates get_registered_admin_stylesheets() AFTER its own bundle, so this
    # wins the cascade. The mtime query string busts stale browser caches
    # whenever the file is edited (cheap: file is ~12 KB).
    assets_dir = os.path.join(os.path.dirname(__file__), "assets")

    def _versioned(filename: str) -> str:
        path = os.path.join(assets_dir, filename)
        mtime = int(os.path.getmtime(path)) if os.path.exists(path) else 0
        return f"/plugins/hikari_plugin/assets/{filename}?v={mtime}"

    register_plugin_stylesheet(url=_versioned("theme.css"))
    register_plugin_script(url=_versioned("window.js"))
    register_plugin_script(url=_versioned("menu.js"))
    register_admin_plugin_stylesheet(url=_versioned("admin.css"))
    # Best-effort ECharts theming. If statistics.js bundled echarts as a
    # private ES module, window.echarts won't exist and the script no-ops.
    register_admin_plugin_script(url=_versioned("admin-charts.js"))

    # Na ordem em que a organização usa: conduzir, conferir, montar, avisar, analisar.
    register_admin_plugin_menu_bar(title="Execuções", route="/admin/hikari/competitions")
    register_admin_plugin_menu_bar(title="Soluções comentadas", route="/admin/hikari/solucoes")
    register_admin_plugin_menu_bar(
        title="Biblioteca de desafios", route="/admin/hikari/challenge-library"
    )
    register_admin_plugin_menu_bar(title="Avisos por e-mail", route="/admin/hikari-notify")
    register_admin_plugin_menu_bar(title="Análise científica", route="/admin/hikari/research")

    # "hikariplugin" é o prefixo dos endpoints que os templates chamam por url_for.
    painel = Blueprint("hikariplugin", __name__, template_folder="templates")
    painel.add_url_rule("/favicon.ico", endpoint="hikari_favicon",
                        view_func=lambda: redirect("/themes/hikari-theme/static/img/favicon.ico"))

    hikari_desafios.register(painel)

    # O ciclo de vida da prova vive só em Execuções. A página antiga liberava e
    # desfazia ondas por GET, sem passar pela execução agendada: um clique durante
    # a prova duplicaria a evidência já publicada.
    from . import hikari_notify
    hikari_notify.register(painel)

    
    hikari_research.register(painel)
    hikari_feedback.register(painel)
    hikari_guidance.register(painel)
    hikari_kibana_gateway.register(painel)
    hikari_live.register(painel)
    hikari_competitions.register(painel)
    hikari_challenge_library.register(painel)
    from CTFd.plugins.hikari_plugin import hikari_team_requests
    hikari_team_requests.register(painel)
    from CTFd.plugins.hikari_plugin import hikari_lessons
    hikari_lessons.register(painel)
    from CTFd.plugins.hikari_plugin import hikari_certificates
    hikari_certificates.register(painel)
    from CTFd.plugins.hikari_plugin import hikari_version
    hikari_version.register(painel)
    hikari_auth.register(painel)
    app.register_blueprint(painel)

    # Quem trocou os pontos do desafio pela resposta comentada não pontua mais
    # nele. A recusa fica na rota de submissão, e não no tipo do desafio, para
    # que o modo de estudo não dependa de qual tipo a prova usa.
    hikari_lessons.enforce_forfeit(app)
    hikari_competitions.register_runtime_hooks(app)

    # One destination for the standings. The CTFd scoreboard shows a subset of
    # what the live board shows, and both are guarded by the same visibility
    # checks, so the core route sends people to the live board rather than
    # offering a second, poorer table.
    def scoreboard_redirect():
        return redirect(url_for("hikariplugin.hikari_live"))

    app.view_functions["scoreboard.listing"] = scoreboard_redirect

    # Expose Google OAuth availability to Jinja so the login and register
    # templates can render the button conditionally. is_google_enabled
    # only reads environment variables with safe defaults; it cannot
    # raise, so no try/except wrapper is needed.
    # A marca chega às telas por aqui, e só por aqui. Trocar o nome que o
    # público lê é editar duas constantes, não caçar a palavra em templates.
    @app.context_processor
    def _inject_marca():
        from CTFd.plugins.hikari_plugin.hikari_version import MARCA, SLOGAN

        return {"marca": MARCA, "slogan": SLOGAN}

    @app.context_processor
    def _inject_hikari_auth_flags():
        return {"hikari_google_enabled": hikari_auth.is_google_enabled()}

    # A competitor should be able to read the schedule from any page that
    # matters, without asking the organiser.
    @app.context_processor
    def _inject_hikari_competition_window():
        from CTFd.plugins.hikari_plugin.hikari_competitions.window import current_window

        return {"hikari_window": current_window()}


    ##############################################################################
    ##############################################################################
    # Hooks


    def _kibana_provisioning_enabled():
        return settings().kibana_provisioning

    @event.listens_for(Users, 'after_update')
    def provision_kibana_user_on_team_change(mapper, connection, target):
        # Provisioning is opt-in: a deployment without xpack.security enabled
        # cannot create Kibana users and should not try to.
        if not _kibana_provisioning_enabled():
            return

        inspector = inspect(target)
        if 'team_id' not in inspector.attrs:
            return
        if not inspector.attrs.team_id.history.has_changes():
            return
        if target.team_id is None:
            return

        team = Teams.query.filter_by(id=target.team_id).first()
        if team is None:
            return

        assignment = KibanaHelper.assign_user('kibana_dashboard_only', target.name)
        if assignment is None:
            current_app.logger.warning(
                "hikari.kibana: provisioning skipped for user_id=%s; "
                "see KibanaHelper output for the underlying response",
                target.id,
            )
            return

        username, password = assignment
        enviar_email(
            target.email,
            "You have been assigned to a team. Kibana credentials:\n"
            f"USERNAME: {username}\nPASSWORD: {password}",
        )
