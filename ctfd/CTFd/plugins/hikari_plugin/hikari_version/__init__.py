# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
"""Which build of this platform a deployment is running, and under what brand.

Production runs from an image, not from a checkout, so a `git log` on the server
describes the source tree and not necessarily what is serving. During the
stabilisation after RESEG 2026 that cost real time: the only way to answer "what
is running?" was to compare served HTML against the repository.

The answer now travels with the code and is readable over HTTP.
"""

from flask_babel import lazy_gettext

from .dto import Build
from .views import register

__all__ = ["Build", "register", "current"]

# O nome da obra e a marca que o competidor lê na tela. Hoje são o mesmo; ficam
# em constantes separadas para que uma implantação possa mudar a vitrine sem
# mudar a obra.
PRODUTO = "Hikari"
MARCA = "Hikari"
AUTOR = "Sidnei Barbieri"
# O processo do INPI viaja com o código: quem implanta uma cópia lê o registro
# na própria instalação e não pode alegar que ignorava a titularidade.
REGISTRO = "INPI BR 51 2026 012310-0"
# A frase que acompanha a marca na interface. Vive ao lado dela porque troca
# junto: uma nova identidade visual não deve carregar a frase da anterior.
SLOGAN = lazy_gettext("follow the evidence")

# Bumped by hand, deliberately: a release is a decision, not a side effect of a
# commit. Keep it in step with the tag and with CHANGELOG.md.
VERSAO = "1.6.1"

# A execução de referência desta linhagem. Serve de âncora para quem compara um
# ambiente com o que rodou de verdade numa competição nacional.
EXECUCAO_DE_REFERENCIA = "RESEG 2026"
VERSAO_DA_REFERENCIA = "1.0.0"


def current() -> Build:
    """The build identity of this deployment, and its authorization."""
    from CTFd.plugins.hikari_plugin.hikari_license import current_standing

    return Build(
        product=PRODUTO,
        brand=MARCA,
        author=AUTOR,
        registration=REGISTRO,
        version=VERSAO,
        reference_run=EXECUCAO_DE_REFERENCIA,
        reference_version=VERSAO_DA_REFERENCIA,
        license=current_standing(),
    )
