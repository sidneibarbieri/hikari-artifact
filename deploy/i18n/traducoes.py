# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
"""Extrai, atualiza, compila e confere o catálogo de tradução do Hikari.

O texto de origem é inglês, marcado no código; o português vive no catálogo do
plugin. `conferir` reprova o que faltar, o que estiver aproximado, o catálogo
compilado defasado e o texto visível fora do catálogo num template ou script
já migrado.

Uso, a partir da raiz do repositório:

    python3 deploy/i18n/traducoes.py atualizar
    python3 deploy/i18n/traducoes.py compilar
    python3 deploy/i18n/traducoes.py conferir

Dentro do contêiner da plataforma, aponte `--raiz /opt/CTFd`.
"""

import argparse
import ast
import io
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Set

from babel.messages.catalog import Catalog, Message
from babel.messages.extract import extract_from_dir, extract_from_file
from babel.messages.mofile import read_mo, write_mo
from babel.messages.pofile import read_po, write_po
from pydantic import BaseModel

IDIOMA = "pt_BR"
JINJA = "jinja2.ext:babel_extract"
FONTES = {
    "CTFd/plugins/hikari_plugin": [("**.py", "python"), ("**.html", JINJA)],
    "CTFd/plugins/hikari_challenge": [("**.py", "python"), ("**.html", JINJA)],
    "CTFd/themes/hikari-theme/templates": [("**.html", JINJA)],
}
# Arquivos do núcleo do CTFd em que o Hikari escreveu texto de tela.
NUCLEO = ("CTFd/api/v1/challenges.py", "CTFd/auth.py", "CTFd/challenges.py", "CTFd/teams.py",
          "CTFd/forms/notifications.py", "CTFd/forms/submissions.py", "CTFd/forms/teams.py",
          "CTFd/forms/users.py", "CTFd/plugins/challenges/__init__.py",
          "CTFd/utils/decorators/__init__.py", "CTFd/utils/email/__init__.py")
PALAVRAS_CHAVE = {"_": None, "gettext": None, "lazy_gettext": None, "_l": None,
                  "ngettext": (1, 2), "lazy_ngettext": (1, 2)}
OPCOES_JINJA = {"extensions": "jinja2.ext.i18n", "trimmed": "true"}
PENDENTES = Path(__file__).resolve().parent / "pendentes.txt"
SCRIPTS = ("CTFd/plugins/hikari_plugin/assets", "CTFd/plugins/hikari_challenge/assets")
MODULOS = ("CTFd/plugins/hikari_plugin", "CTFd/plugins/hikari_challenge")
# O pacote científico exportado é documentado em português e lido fora da plataforma.
FORA_DA_INTERFACE = ("CTFd/plugins/hikari_plugin/hikari_dataset",)
METODOS_DE_LOG = {"debug", "info", "warning", "error", "exception", "critical"}
MARCA_FORA_DA_TELA = "# i18n: fora da tela"
TITULAR = "Sidnei Barbieri"
CABECALHO = (f"# Hikari: tradução para o português do Brasil.\n"
             f"# Copyright (c) 2025-2026 {TITULAR}. Registro INPI BR 51 2026 012310-0. Ver LICENSE.")
PLURAL_NO_BRASIL = "nplurals=2; plural=(n != 1);"
DATA_DO_CATALOGO = datetime(2026, 12, 3, tzinfo=timezone.utc)
VERSAO = re.compile(r'^VERSAO = "([^"]+)"', re.M)
NOMES_PROPRIOS = {"Hikari", "CTFd", "SIEM", "Kibana", "Discover", "UTC", "IP", "Facebook", "LinkedIn"}
JINJA_TRADUZIDO = re.compile(r"\{%-?\s*trans\b.*?endtrans\s*-?%\}", re.S)
JINJA_E_TRADUZIDO = re.compile(r"\{%-?\s*trans\b.*?endtrans\s*-?%\}|\{#.*?#\}|\{%.*?%\}|\{\{.*?\}\}", re.S)
CODIGO = re.compile(r"<code\b.*?</code>", re.S | re.I)
SCRIPT = re.compile(r"<script\b[^>]*>(.*?)</script>|<style\b.*?</style>", re.S | re.I)
# Expressões do Alpine que escrevem na tela: o texto entre aspas nelas é visível.
ATRIBUTO_ALPINE = re.compile(r'\s(?:x-text|x-html|:title|:aria-label|:placeholder|:alt)="([^"]*)"')
CHAVE_DE_TEXTO = re.compile(r"""hikariTexto\(\s*(["'])\w+\1""")
ATRIBUTO_VISIVEL = re.compile(r'\b(?:title|placeholder|aria-label|alt)\s*=\s*"([^"]*)"', re.I)
EXPRESSAO_JINJA = re.compile(r"\{\{.*?\}\}", re.S)
INSTRUCAO_JINJA = re.compile(r"\{%(?!-?\s*(?:end)?trans\b).*?%\}", re.S)
LITERAL_SEM_TRADUCAO = re.compile(r"""(?<!_\()(["'])(.*?)\1""")
ARGUMENTO_VISIVEL = re.compile(r"""\b(?:title|placeholder|aria_label|alt|value)\s*=\s*(["'])(.*?)\1""")
TAG_OU_ENTIDADE = re.compile(r"""<(?:"[^"]*"|'[^']*'|[^'">])*>|&#?\w+;""")
PALAVRA = re.compile(r"[^\W\d_]{2,}")
PORTUGUES = re.compile(r"[ãõçáéíóúâêôà]|\b(você|não|para|com|equipe|desafio|prova|agora|entendi)\b", re.I)
PORTUGUES_EM_PYTHON = re.compile(PORTUGUES.pattern + r"|\b(de|da|do|em|um|uma|sem|por|que|os|as|no|na|ou|ao|aos|das|dos|nas|nos|pelo|pela"
                                 r"|ser|deve|precisa|mais|ainda|quando|nenhum|nenhuma|isso)\b", re.I)
LITERAL_JS = re.compile(r"""(["'`])((?:\\.|(?!\1).)*?)\1""")
INTERPOLACAO_JS = re.compile(r"\$\{.*?\}")
COMENTARIO_JS = re.compile(r"/\*.*?\*/|^\s*//[^\n]*", re.S | re.M)


class Lacunas(BaseModel):
    """O que impede o catálogo de valer nos dois idiomas."""

    sem_traducao: List[str] = []
    aproximadas: List[str] = []
    compilado_defasado: bool = False
    texto_fixo_em_template_migrado: List[str] = []
    pendentes_ja_migrados: List[str] = []

    def vazias(self) -> bool:
        return not (self.sem_traducao or self.aproximadas or self.compilado_defasado
                    or self.texto_fixo_em_template_migrado or self.pendentes_ja_migrados)


def pasta_do_catalogo(raiz: Path) -> Path:
    return raiz / "CTFd/plugins/hikari_plugin/translations" / IDIOMA / "LC_MESSAGES"


def extrair(raiz: Path) -> Catalog:
    modelo = Catalog(project="Hikari")
    for pasta, metodos in FONTES.items():
        opcoes = {padrao: OPCOES_JINJA for padrao, metodo in metodos if metodo == JINJA}
        for arquivo, linha, mensagem, comentarios, contexto in extract_from_dir(
                raiz / pasta, metodos, opcoes, PALAVRAS_CHAVE):
            modelo.add(mensagem, locations=[(f"{pasta}/{arquivo}", linha)],
                       auto_comments=comentarios, context=contexto)
    for arquivo in NUCLEO:
        for linha, mensagem, comentarios, contexto in extract_from_file("python", raiz / arquivo, PALAVRAS_CHAVE):
            modelo.add(mensagem, locations=[(arquivo, linha)], auto_comments=comentarios, context=contexto)
    return modelo


def ler_catalogo(caminho: Path) -> Catalog:
    if not caminho.exists():
        return Catalog(locale=IDIOMA, project="Hikari")
    with caminho.open("rb") as arquivo:
        return read_po(arquivo, locale=IDIOMA)


def versao_do_hikari(raiz: Path) -> str:
    fonte = raiz / "CTFd/plugins/hikari_plugin/hikari_version/__init__.py"
    return VERSAO.search(fonte.read_text(encoding="utf-8")).group(1)


def carimbar(catalogo: Catalog, versao: str) -> None:
    """Cabeçalho fixo: o arquivo só muda quando muda uma mensagem."""
    catalogo.header_comment = CABECALHO
    catalogo.version = versao
    catalogo.copyright_holder = TITULAR
    catalogo.msgid_bugs_address = ""
    catalogo.last_translator = TITULAR
    catalogo.language_team = "Hikari"
    catalogo.creation_date = DATA_DO_CATALOGO
    catalogo.revision_date = DATA_DO_CATALOGO
    catalogo.fuzzy = False
    # No Brasil, zero leva plural ("0 pontos"); a regra do Babel para pt_BR o
    # trata como singular.
    catalogo.mime_headers = [("Plural-Forms", PLURAL_NO_BRASIL)]


def atualizar(raiz: Path) -> None:
    caminho = pasta_do_catalogo(raiz) / "messages.po"
    caminho.parent.mkdir(parents=True, exist_ok=True)
    catalogo = ler_catalogo(caminho)
    catalogo.update(extrair(raiz), no_fuzzy_matching=True)
    catalogo.obsolete.clear()
    carimbar(catalogo, versao_do_hikari(raiz))
    with caminho.open("wb") as arquivo:
        write_po(arquivo, catalogo, width=100, sort_output=True, omit_header=False)


def compilado(catalogo: Catalog) -> bytes:
    saida = io.BytesIO()
    write_mo(saida, catalogo)
    return saida.getvalue()


def compilar(raiz: Path) -> None:
    pasta = pasta_do_catalogo(raiz)
    (pasta / "messages.mo").write_bytes(compilado(ler_catalogo(pasta / "messages.po")))


def imutavel(valor: object) -> object:
    """Plurais vêm como lista do `.mo` e como tupla do `.po`."""
    return tuple(valor) if isinstance(valor, (list, tuple)) else valor


def traduzida(mensagem: Message) -> bool:
    textos = mensagem.string if isinstance(mensagem.string, (list, tuple)) else [mensagem.string]
    return bool(mensagem.id) and all(textos)


def mensagens(catalogo: Catalog) -> Dict[object, object]:
    """O que o `.mo` carrega: só as mensagens traduzidas."""
    return {imutavel(mensagem.id): imutavel(mensagem.string)
            for mensagem in catalogo if traduzida(mensagem)}


def compilado_defasado(pasta: Path) -> bool:
    mo = pasta / "messages.mo"
    if not mo.exists():
        return True
    with mo.open("rb") as arquivo:
        return mensagens(read_mo(arquivo)) != mensagens(ler_catalogo(pasta / "messages.po"))


def texto_fixo(template: Path) -> List[str]:
    """Palavras que a tela mostraria sem passar pelo catálogo; código não é idioma."""
    fonte = template.read_text(encoding="utf-8")
    argumentos = " ".join(texto for expressao in EXPRESSAO_JINJA.findall(fonte)
                          for _, texto in ARGUMENTO_VISIVEL.findall(expressao))
    literais = " ".join(texto for instrucao in INSTRUCAO_JINJA.findall(JINJA_TRADUZIDO.sub(" ", fonte))
                        for _, texto in LITERAL_SEM_TRADUCAO.findall(instrucao))
    codigo = CODIGO.sub(" ", JINJA_E_TRADUZIDO.sub(" ", fonte))
    scripts = " ".join(COMENTARIO_JS.sub(" ", trecho or "") for trecho in SCRIPT.findall(codigo))
    html = SCRIPT.sub(" ", codigo)
    alpine = " ".join(INTERPOLACAO_JS.sub(" ", texto) for expressao in ATRIBUTO_ALPINE.findall(html)
                      for _, texto in LITERAL_JS.findall(CHAVE_DE_TEXTO.sub(" ", expressao)))
    visivel = " ".join([argumentos, *ATRIBUTO_VISIVEL.findall(html), TAG_OU_ENTIDADE.sub(" ", html)])
    palavras = [palavra for palavra in PALAVRA.findall(visivel) if palavra not in NOMES_PROPRIOS]
    return palavras + PORTUGUES.findall(scripts) + PORTUGUES.findall(literais) + PALAVRA.findall(alpine)


def texto_fixo_em_script(script: Path) -> List[str]:
    """Frases em português dentro de um script; seletores e chaves não contam."""
    codigo = COMENTARIO_JS.sub(" ", script.read_text(encoding="utf-8"))
    frases = (INTERPOLACAO_JS.sub(" ", texto) for _, texto in LITERAL_JS.findall(codigo))
    return [frase for frase in frases if " " in frase.strip() and PORTUGUES.search(frase)]


def nome_chamado(chamada: ast.Call) -> str:
    funcao = chamada.func
    return funcao.attr if isinstance(funcao, ast.Attribute) else getattr(funcao, "id", "")


def fora_da_tela(arvore: ast.AST) -> Set[int]:
    """Docstrings, mensagens de log e o que já passa pelo catálogo."""
    ignorados = set()
    for no in ast.walk(arvore):
        corpo = getattr(no, "body", None)
        if isinstance(corpo, list) and corpo and isinstance(corpo[0], ast.Expr):
            ignorados.add(id(corpo[0].value))
        if isinstance(no, ast.Call) and nome_chamado(no) in {*PALAVRAS_CHAVE, *METODOS_DE_LOG}:
            ignorados.update(id(filho) for filho in ast.walk(no))
    return ignorados


def marcada_fora_da_tela(linhas: List[str], numero: int) -> bool:
    """A marca vale na própria linha ou na anterior."""
    return any(MARCA_FORA_DA_TELA in linha for linha in linhas[max(numero - 2, 0):numero])


def texto_fixo_em_python(modulo: Path) -> List[str]:
    """Frases em português num módulo, exceto as marcadas como log, código ou valor gravado."""
    fonte = modulo.read_text(encoding="utf-8")
    linhas = fonte.splitlines()
    arvore = ast.parse(fonte)
    ignorados = fora_da_tela(arvore)
    return avisos_sem_catalogo(arvore) + [no.value for no in ast.walk(arvore)
            if isinstance(no, ast.Constant) and isinstance(no.value, str) and id(no) not in ignorados
            and " " in no.value.strip() and PORTUGUES_EM_PYTHON.search(no.value)
            and not marcada_fora_da_tela(linhas, no.lineno)]


def avisos_sem_catalogo(arvore: ast.AST) -> List[str]:
    """Todo aviso de `flash` aparece na tela, em qualquer idioma em que tenha sido escrito."""
    return [ast.unparse(no.args[0]) for no in ast.walk(arvore)
            if isinstance(no, ast.Call) and nome_chamado(no) == "flash" and no.args
            and isinstance(no.args[0], (ast.Constant, ast.JoinedStr))]


def texto_fixo_em(arquivo: Path) -> List[str]:
    if arquivo.suffix == ".py":
        return texto_fixo_em_python(arquivo)
    return texto_fixo_em_script(arquivo) if arquivo.suffix == ".js" else texto_fixo(arquivo)


def modulos(raiz: Path) -> List[Path]:
    return [caminho for pasta in MODULOS for caminho in (raiz / pasta).rglob("*.py")
            if "tests" not in caminho.parts
            and not any(caminho.is_relative_to(raiz / fora) for fora in FORA_DA_INTERFACE)
            ] + [raiz / arquivo for arquivo in NUCLEO]


def templates(raiz: Path) -> List[str]:
    paginas = [caminho for pasta in FONTES for caminho in (raiz / pasta).rglob("*.html")]
    scripts = [caminho for pasta in SCRIPTS for caminho in (raiz / pasta).glob("*.js")]
    return sorted(str(caminho.relative_to(raiz)) for caminho in paginas + scripts + modulos(raiz))


def pendentes() -> List[str]:
    linhas = PENDENTES.read_text(encoding="utf-8").splitlines()
    return [linha.strip() for linha in linhas if linha.strip() and not linha.startswith("#")]


def conferir(raiz: Path) -> Lacunas:
    pasta = pasta_do_catalogo(raiz)
    catalogo = ler_catalogo(pasta / "messages.po")
    extraidas = {mensagem.id for mensagem in extrair(raiz) if mensagem.id}
    traduzidas = {mensagem.id: mensagem for mensagem in catalogo if mensagem.id}
    a_migrar = set(pendentes())
    return Lacunas(
        sem_traducao=sorted(str(chave) for chave in extraidas
                            if chave not in traduzidas or not traduzida(traduzidas[chave])),
        aproximadas=sorted(str(chave) for chave, mensagem in traduzidas.items() if mensagem.fuzzy),
        compilado_defasado=compilado_defasado(pasta),
        texto_fixo_em_template_migrado=[nome for nome in templates(raiz)
                                        if nome not in a_migrar and texto_fixo_em(raiz / nome)],
        pendentes_ja_migrados=[nome for nome in sorted(a_migrar)
                               if (raiz / nome).exists() and not texto_fixo_em(raiz / nome)],
    )


def relatar(lacunas: Lacunas) -> int:
    for campo, valor in lacunas.dict().items():
        if valor:
            print(f"FAIL: {campo}: {valor}")
    if lacunas.vazias():
        print("PASS: catálogo completo, compilado em dia e templates migrados sem texto fixo")
        return 0
    return 1


def main() -> None:
    analisador = argparse.ArgumentParser(description=__doc__)
    analisador.add_argument("acao", choices=("atualizar", "compilar", "conferir"))
    analisador.add_argument("--raiz", type=Path, default=Path(__file__).resolve().parents[2] / "ctfd")
    argumentos = analisador.parse_args()
    if argumentos.acao == "atualizar":
        atualizar(argumentos.raiz)
    elif argumentos.acao == "compilar":
        compilar(argumentos.raiz)
    else:
        sys.exit(relatar(conferir(argumentos.raiz)))


if __name__ == "__main__":
    main()
