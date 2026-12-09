# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
"""O certificado em PDF: A4 deitado, papel claro, tinta azul-noite e ouro de papel.

O documento é desenhado no servidor, e não pela impressão do navegador, para que
saia igual em qualquer máquina: mesmas fontes, mesmas margens, mesma página.
"""

from io import BytesIO
from pathlib import Path
from xml.sax.saxutils import escape

from flask_babel import gettext
from reportlab.graphics import renderPDF
from reportlab.graphics.barcode.qr import QrCodeWidget
from reportlab.graphics.shapes import Drawing
from reportlab.lib.colors import HexColor
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import Paragraph

from .dto import Certificado, Emissor

FONTES = Path(__file__).parent / "fontes"
EMBLEMA = Path(__file__).resolve().parents[3] / "themes" / "hikari-theme" / "static" / "img" / "hikari-marca-clara.png"
LARGURA, ALTURA = landscape(A4)
MARGEM = 14 * mm
CENTRO = LARGURA / 2
LARGURA_DO_TEXTO = 205 * mm

# As cores de papel da marca (deploy/identidade/gerar_marca.py): mais escuras
# que as da tela, para passar de 5:1 sobre o branco e sair firmes na impressão.
PAPEL = HexColor("#FBFBF8")
TINTA = HexColor("#0B1020")
TINTA_SUAVE = HexColor("#4A5468")
COR_DO_EVENTO = "#92670F"
OURO = HexColor(COR_DO_EVENTO)
OURO_CLARO = HexColor("#D9C390")
# O anel da marca, ao fundo, quase da cor do papel: dá corpo à folha sem
# disputar com o nome.
ANEL_FRIO = HexColor("#E4EEF3")
ANEL_QUENTE = HexColor("#F3EBD9")

def registrar_fontes() -> None:
    for nome, arquivo in (("Texto", "Inter-400.ttf"), ("TextoMedio", "Inter-500.ttf"),
                          ("TextoForte", "Inter-600.ttf"), ("Marca", "Inter-500.ttf"),
                          ("MarcaForte", "Inter-600.ttf")):
        if nome not in pdfmetrics.getRegisteredFontNames():
            pdfmetrics.registerFont(TTFont(nome, str(FONTES / arquivo)))
    pdfmetrics.registerFontFamily("Texto", normal="Texto", bold="TextoForte", italic="Texto", boldItalic="TextoForte")


def sem_quebra(texto: str) -> str:
    """Mantém o nome da equipe numa linha só."""
    return escape(texto).replace(" ", "&nbsp;")


def endereco_curto(url: str) -> str:
    return url.split("://", 1)[-1]


def moldura(tela: Canvas) -> None:
    tela.setFillColor(PAPEL)
    tela.rect(0, 0, LARGURA, ALTURA, stroke=0, fill=1)
    tela.setStrokeColor(TINTA)
    tela.setLineWidth(1.4)
    tela.rect(MARGEM, MARGEM, LARGURA - 2 * MARGEM, ALTURA - 2 * MARGEM)
    tela.setStrokeColor(OURO_CLARO)
    tela.setLineWidth(0.5)
    recuo = MARGEM + 3 * mm
    tela.rect(recuo, recuo, LARGURA - 2 * recuo, ALTURA - 2 * recuo)


def anel_ao_fundo(tela: Canvas) -> None:
    """As duas metades do anel da marca, fria à esquerda e quente à direita."""
    raio, cx, cy = 62 * mm, CENTRO, ALTURA - 100 * mm
    tela.setLineWidth(2 * mm)
    for cor, inicio in ((ANEL_FRIO, 100), (ANEL_QUENTE, -80)):
        tela.setStrokeColor(cor)
        tela.arc(cx - raio, cy - raio, cx + raio, cy + raio, startAng=inicio, extent=160)


def fio(tela: Canvas, altura: float, meia_largura: float) -> None:
    tela.setStrokeColor(OURO)
    tela.setLineWidth(0.6)
    tela.line(CENTRO - meia_largura, altura, CENTRO + meia_largura, altura)


def cabecalho(tela: Canvas) -> None:
    lado = 19 * mm
    tela.drawImage(str(EMBLEMA), CENTRO - lado / 2, ALTURA - 45 * mm, width=lado, height=lado, mask="auto")
    tela.setFillColor(TINTA)
    tela.setFont("MarcaForte", 9.5)
    tela.drawCentredString(CENTRO, ALTURA - 52 * mm, "H I K A R I")
    tela.setFillColor(TINTA)
    tela.setFont("MarcaForte", 26)
    tela.drawCentredString(CENTRO, ALTURA - 64 * mm, gettext("Certificate of participation"))
    fio(tela, ALTURA - 69 * mm, 14 * mm)


def nome_do_participante(tela: Canvas, nome: str) -> None:
    tela.setFillColor(TINTA_SUAVE)
    tela.setFont("Texto", 12)
    tela.drawCentredString(CENTRO, ALTURA - 82 * mm, gettext("This certifies that"))
    tamanho = 34
    while pdfmetrics.stringWidth(nome, "MarcaForte", tamanho) > LARGURA - 80 * mm and tamanho > 18:
        tamanho -= 1
    tela.setFillColor(TINTA)
    tela.setFont("MarcaForte", tamanho)
    tela.drawCentredString(CENTRO, ALTURA - 98 * mm, nome)


def corpo(tela: Canvas, certificado: Certificado) -> None:
    estilo = ParagraphStyle("corpo", fontName="Texto", fontSize=13.5, leading=21, textColor=TINTA,
                            alignment=TA_CENTER)
    texto = gettext("took part in <font name='MarcaForte' color='%(cor)s'>%(evento)s</font>, a threat hunting "
                    "competition held on %(data)s on the Hikari platform, with a workload of %(duracao)s, "
                    "as a member of the team <b>%(equipe)s</b>.",
                    cor=COR_DO_EVENTO, evento=escape(certificado.evento), data=certificado.data,
                    duracao=certificado.duracao, equipe=sem_quebra(certificado.equipe))
    paragrafo = Paragraph(texto, estilo)
    _, altura = paragrafo.wrap(LARGURA_DO_TEXTO, 60 * mm)
    paragrafo.drawOn(tela, CENTRO - LARGURA_DO_TEXTO / 2, ALTURA - 110 * mm - altura)


def creditos(tela: Canvas, certificado: Certificado) -> None:
    """Quem realiza e quem apoia a edição, como na capa e no placar."""
    linhas = [(gettext("Organized by"), certificado.realizacao), (gettext("Supported by"), certificado.apoio)]
    altura = MARGEM + 50 * mm
    for rotulo, nomes in linhas:
        if not nomes:
            continue
        texto = "  ·  ".join(nomes)
        largura_rotulo = pdfmetrics.stringWidth(rotulo.upper(), "TextoForte", 7.5) + 3 * mm
        largura = largura_rotulo + pdfmetrics.stringWidth(texto, "Texto", 9.5)
        inicio = CENTRO - largura / 2
        tela.setFillColor(OURO)
        tela.setFont("TextoForte", 7.5)
        tela.drawString(inicio, altura, rotulo.upper())
        tela.setFillColor(TINTA_SUAVE)
        tela.setFont("Texto", 9.5)
        tela.drawString(inicio + largura_rotulo, altura, texto)
        altura -= 5.5 * mm


def assinatura(tela: Canvas, emissor: Emissor) -> None:
    esquerda = MARGEM + 14 * mm
    base = MARGEM + 17 * mm
    tela.setStrokeColor(OURO)
    tela.setLineWidth(0.6)
    tela.line(esquerda, base + 13 * mm, esquerda + 62 * mm, base + 13 * mm)
    tela.setFillColor(TINTA)
    tela.setFont("TextoForte", 10.5)
    tela.drawString(esquerda, base + 8 * mm, emissor.nome)
    tela.setFillColor(TINTA_SUAVE)
    tela.setFont("Texto", 8.5)
    linhas = [linha for linha in (emissor.instituicao, emissor.endereco) if linha]
    for ordem, linha in enumerate(linhas):
        tela.drawString(esquerda, base + (3.5 - 4.5 * ordem) * mm, linha)


def codigo_qr(tela: Canvas, url: str, lado: float, x: float, y: float) -> None:
    qr = QrCodeWidget(url, barBorder=0)
    x0, y0, x1, y1 = qr.getBounds()
    desenho = Drawing(lado, lado, transform=[lado / (x1 - x0), 0, 0, lado / (y1 - y0), 0, 0])
    desenho.add(qr)
    renderPDF.draw(desenho, tela, x, y)


def verificacao(tela: Canvas, certificado: Certificado, url: str) -> None:
    lado = 24 * mm
    direita = LARGURA - MARGEM - 14 * mm
    base = MARGEM + 17 * mm
    codigo_qr(tela, url, lado, direita - lado, base - 3 * mm)
    texto = direita - lado - 6 * mm
    tela.setFillColor(TINTA)
    tela.setFont("TextoForte", 10.5)
    tela.drawRightString(texto, base + 13 * mm, gettext("Code %(codigo)s", codigo=certificado.codigo))
    tela.setFillColor(TINTA_SUAVE)
    tela.setFont("Texto", 8.5)
    tela.drawRightString(texto, base + 8 * mm, gettext("Issued on %(quando)s", quando=certificado.emitido_em))
    tela.drawRightString(texto, base + 3.5 * mm, gettext("Check its authenticity at"))
    tela.setFillColor(TINTA)
    tela.drawRightString(texto, base - 1 * mm, endereco_curto(url))


def gerar_pdf(certificado: Certificado, emissor: Emissor, url_de_verificacao: str) -> bytes:
    registrar_fontes()
    saida = BytesIO()
    tela = Canvas(saida, pagesize=(LARGURA, ALTURA))
    tela.setTitle(f"{gettext('Certificate of participation')} — {certificado.nome_completo}")
    tela.setAuthor(gettext("Hikari platform"))
    tela.setSubject(certificado.evento)
    moldura(tela)
    anel_ao_fundo(tela)
    cabecalho(tela)
    nome_do_participante(tela, certificado.nome_completo)
    corpo(tela, certificado)
    creditos(tela, certificado)
    assinatura(tela, emissor)
    verificacao(tela, certificado, url_de_verificacao)
    tela.showPage()
    tela.save()
    return saida.getvalue()
