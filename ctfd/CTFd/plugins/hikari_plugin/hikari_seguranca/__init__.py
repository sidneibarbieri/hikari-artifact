# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
"""Cabeçalhos de defesa em toda resposta da plataforma.

A varredura dinâmica encontrou as respostas sem eles, tanto na instalação
local quanto na produção, onde o proxy só acrescenta HSTS. Ficam na aplicação
para valerem igual em qualquer instalação.

A política de conteúdo parte de 'self': nenhuma tela da plataforma carrega
recurso de outra origem (medido no navegador, telas públicas e de competidor).
Ela bloqueia plugins, prende a base dos links, só deixa formulários e
requisições irem à própria plataforma, e só deixa a própria plataforma
emoldurá-la. Os scripts ainda precisam de 'unsafe-inline' e 'unsafe-eval':
o CTFd injeta variáveis de inicialização em scripts inline, e o Alpine avalia
as expressões dos atributos. Retirar os dois exige reescrever o tema.

Uma resposta que já traz o cabeçalho, como a do Kibana servida pelo gateway,
mantém o seu.

As listagens paginadas também passam por aqui. O Flask-SQLAlchemy lê o número
da página direto da URL e o leva ao SQL; um número com quarenta dígitos virava
erro de sintaxe no MariaDB e resposta 500 em páginas públicas, como /teams.
"""

from flask import Flask, Response, abort, request

CABECALHOS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "SAMEORIGIN",
    "Content-Security-Policy": "; ".join([
        "default-src 'self'",
        "script-src 'self' 'unsafe-inline' 'unsafe-eval'",
        "style-src 'self' 'unsafe-inline'",
        "img-src 'self' data: blob:",
        "font-src 'self' data:",
        "connect-src 'self'",
        "worker-src 'self' blob:",
        "frame-src 'self'",
        "frame-ancestors 'self'",
        # i18n: fora da tela — diretiva de segurança
        "form-action 'self' https://accounts.google.com",
        "base-uri 'self'",
        "object-src 'none'",
    ]),
    "Referrer-Policy": "strict-origin-when-cross-origin",
}


def com_cabecalhos_de_defesa(resposta: Response) -> Response:
    for nome, valor in CABECALHOS.items():
        resposta.headers.setdefault(nome, valor)
    return resposta


# Muito além de qualquer listagem real, e ainda dentro do que o banco aceita.
MAIOR_PAGINA = 1_000_000


def recusar_pagina_impossivel() -> None:
    bruta = request.args.get("page")
    if bruta is None:
        return
    if not bruta.isdigit() or not 1 <= int(bruta) <= MAIOR_PAGINA:
        abort(404)


def register(app: Flask) -> None:
    app.before_request(recusar_pagina_impossivel)
    app.after_request(com_cabecalhos_de_defesa)
