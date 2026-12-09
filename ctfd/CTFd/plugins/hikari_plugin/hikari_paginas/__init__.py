# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
"""As páginas fixas do Hikari saem de template, no idioma de quem lê.

O CTFd guarda a página inicial como conteúdo no banco, escrito num idioma só.
As rotas abaixo passam a ser servidas por templates traduzíveis; as demais
páginas do CTFd seguem como estão.
"""

from typing import Dict

from flask import Flask, render_template

from ..hikari_version import MARCA

PAGINAS_DO_HIKARI: Dict[str, str] = {
    "index": "hikari-inicio.html",
    "feedback": "hikari-sobre-o-questionario.html",
    "privacidade": "hikari-privacidade.html",
}
ROTA_DAS_PAGINAS = "views.static_html"


def register(app: Flask) -> None:
    pagina_do_ctfd = app.view_functions[ROTA_DAS_PAGINAS]

    def pagina(route: str):
        template = PAGINAS_DO_HIKARI.get(route)
        if template is None:
            return pagina_do_ctfd(route)
        return render_template(template, title=MARCA)

    app.view_functions[ROTA_DAS_PAGINAS] = pagina
