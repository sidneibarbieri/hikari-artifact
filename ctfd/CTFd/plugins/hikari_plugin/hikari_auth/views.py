# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
"""Google OAuth views.

The flow keeps every piece of state inside the Flask session so the
reviewer doesn't need to provision Redis or a separate state store.
Errors are surfaced through CTFd's flash messages; we never silently
fall back to a different identity.
"""

import logging
import re
import secrets
from functools import lru_cache
from typing import Dict, Optional
from urllib.parse import urlencode

import requests
from flask import current_app, redirect, request, session, url_for
from flask_babel import gettext

from CTFd.models import Users, db
from CTFd.utils.crypto import hash_password
from CTFd.utils.config.visibility import registration_visible
from CTFd.utils.helpers import error_for
from CTFd.utils.security.auth import login_user


AUTHORIZATION_ENDPOINT = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN_ENDPOINT = "https://oauth2.googleapis.com/token"
USERINFO_ENDPOINT = "https://www.googleapis.com/oauth2/v3/userinfo"
SCOPE = "openid email profile"
STATE_SESSION_KEY = "hikari_google_oauth_state"
# O formato que o Google emite: número do projeto, hífen, identificador e o
# domínio fixo. Um valor de exemplo copiado da documentação não passa.
FORMATO_DO_CLIENT_ID = re.compile(r"^\d+-[a-z0-9]+\.apps\.googleusercontent\.com$")

logger = logging.getLogger(__name__)

from CTFd.plugins.hikari_plugin.settings import settings


def _provider_config() -> Optional[Dict[str, str]]:
    """Return Google OAuth config only when fully provisioned.

    Returning ``None`` is the unambiguous signal that the integration is
    disabled; callers (template helpers and views) use it to hide UI
    affordances and reject inbound requests.
    """
    client_id = settings().google_client_id
    client_secret = settings().google_client_secret
    if not client_id or not client_secret or not client_id_bem_formado(client_id):
        return None
    return {"client_id": client_id, "client_secret": client_secret}


def google_mal_configurado() -> bool:
    """O instalador preencheu o Google, mas com um client ID que o Google
    recusaria: o painel do administrador avisa, porque quem configura o evento
    não lê o log do servidor."""
    client_id = settings().google_client_id
    return bool(client_id) and not client_id_bem_formado(client_id)


def retorno_do_google() -> Optional[str]:
    """Endereço que o cliente OAuth precisa listar no console do Google. O
    painel mostra o valor exato: um caractere a mais e o Google recusa a
    entrada com redirect_uri_mismatch, numa página que o competidor vê."""
    if _provider_config() is None:
        return None
    return _redirect_uri()


@lru_cache(maxsize=4)
def client_id_bem_formado(client_id: str) -> bool:
    """Um ID fora do formato do Google esconde o botão em vez de mandar o
    participante para a página "OAuth client was not found"; o aviso fica no
    log uma vez por valor, para quem instala."""
    if FORMATO_DO_CLIENT_ID.fullmatch(client_id):
        return True
    logger.warning("HIKARI_GOOGLE_CLIENT_ID fora do formato do Google "
                   "(<número>-<id>.apps.googleusercontent.com); entrada pelo Google desligada.")
    return False


def _redirect_uri() -> str:
    """Build the absolute callback URL from request context.

    Operators don't have to declare HIKARI_OAUTH_REDIRECT_BASE: Flask's
    ``url_for(_external=True)`` honors ``X-Forwarded-Proto`` and
    ``X-Forwarded-Host`` when Werkzeug is behind a proxy (the case in
    this Compose stack). Setting ``HIKARI_OAUTH_REDIRECT_BASE``
    overrides the inference for split-host setups.
    """
    override = settings().oauth_redirect_base
    if override:
        return override.rstrip("/") + "/auth/google/callback"
    return url_for("hikariplugin.auth_google_callback", _external=True)


def _bounce(message: str):
    """Surface ``message`` on /login via CTFd's session-backed error list.

    Using ``error_for`` rather than ``flash`` is deliberate: CTFd's login
    template renders ``errors`` (server-side, on next request) and does
    not pull Flask flash messages directly. Keeping the channel
    consistent means OAuth and password failures show up in the same
    place with the same styling.
    """
    error_for(endpoint="auth.login", message=message)
    return redirect(url_for("auth.login"))


def google_login():
    cfg = _provider_config()
    if cfg is None:
        return _bounce(gettext("Google sign-in is not configured on this installation."))

    state = secrets.token_urlsafe(32)
    session[STATE_SESSION_KEY] = state
    params = {
        "client_id": cfg["client_id"],
        "redirect_uri": _redirect_uri(),
        "response_type": "code",
        "scope": SCOPE,
        "state": state,
        "access_type": "online",
        "prompt": "select_account",
    }
    return redirect(f"{AUTHORIZATION_ENDPOINT}?{urlencode(params)}")


def google_callback():
    cfg = _provider_config()
    if cfg is None:
        return _bounce(gettext("Google sign-in is not configured on this installation."))

    expected_state = session.pop(STATE_SESSION_KEY, None)
    state = request.args.get("state")
    if not expected_state or state != expected_state:
        return _bounce(gettext("OAuth state validation failed. Please try again."))

    if request.args.get("error"):
        # User cancelled or Google rejected the request. Surface the
        # reason so the operator can investigate; Jinja escapes it on
        # render, so it's safe to include the raw description.
        return _bounce(
            gettext("Google rejected the sign-in: %(motivo)s",
                    motivo=request.args.get("error_description") or request.args.get("error"))
        )

    code = request.args.get("code")
    if not code:
        return _bounce(gettext("Invalid OAuth response (no code)."))

    token_response = requests.post(
        TOKEN_ENDPOINT,
        data={
            "code": code,
            "client_id": cfg["client_id"],
            "client_secret": cfg["client_secret"],
            "redirect_uri": _redirect_uri(),
            "grant_type": "authorization_code",
        },
        timeout=10,
    )
    if token_response.status_code != 200:
        current_app.logger.warning(
            "hikari_auth: token exchange failed status=%s body=%s",
            token_response.status_code,
            token_response.text[:300],
        )
        return _bounce(gettext("Could not exchange the code for a token with Google."))

    access_token = token_response.json().get("access_token")
    if not access_token:
        return _bounce(gettext("Token response without access_token."))

    userinfo_response = requests.get(
        USERINFO_ENDPOINT,
        headers={"Authorization": f"Bearer {access_token}"},
        timeout=10,
    )
    if userinfo_response.status_code != 200:
        return _bounce(gettext("Could not get userinfo from Google."))

    userinfo = userinfo_response.json()
    email = (userinfo.get("email") or "").strip().lower()
    email_verified = userinfo.get("email_verified")
    name = (userinfo.get("name") or userinfo.get("given_name") or "").strip()

    if not email or not email_verified:
        return _bounce(
            gettext("Your Google account has no verified email address. "
                    "Sign in with username and password.")
        )

    user = Users.query.filter(Users.email.ilike(email)).first()
    if user is None and not registration_visible():
        # Com o cadastro fechado, o Google só faz entrar quem já tem conta.
        return _bounce(gettext("Registration of new accounts is not open yet."))
    if user is None:
        # Auto-register. Username must be unique; collide on duplicates
        # by appending a short random suffix. Password is a high-entropy
        # placeholder so the row passes bcrypt checks but cannot be
        # used to log in via /login (only via OAuth re-entry).
        base_name = name or email.split("@")[0]
        candidate = base_name
        if Users.query.filter_by(name=candidate).first() is not None:
            candidate = f"{base_name}-{secrets.token_hex(3)}"
        user = Users(
            name=candidate,
            email=email,
            password=hash_password(secrets.token_urlsafe(32)),
            verified=True,
        )
        db.session.add(user)
        db.session.commit()
        current_app.logger.info(
            "hikari_auth: auto-registered user_id=%s via Google",
            user.id,
        )

    session.regenerate()
    login_user(user)
    current_app.logger.info(
        "hikari_auth: user_id=%s logged in via Google",
        user.id,
    )
    return redirect(url_for("challenges.listing"))
