# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Ver LICENSE.
"""O certificado em PDF: A4 deitado, papel claro, tinta escura e um fio dourado.

O documento é desenhado no servidor, e não pela impressão do navegador, para que
saia igual em qualquer máquina: mesmas fontes, mesmas margens, mesma página.
"""

from io import BytesIO
from pathlib import Path
from xml.sax.saxutils import escape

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
EMBLEMA = Path(__file__).resolve().parents[3] / "themes" / "hikari-theme" / "static" / "img" / "hikari-emblem.png"
LARGURA, ALTURA = landscape(A4)
MARGEM = 14 * mm
CENTRO = LARGURA / 2
LARGURA_DO_TEXTO = 205 * mm

PAPEL = HexColor("#FBFAF6")
TINTA = HexColor("#141A22")
TINTA_SUAVE = HexColor("#5B6573")
OURO = HexColor("#A8823F")
OURO_CLARO = HexColor("#D9C39A")

MESES = ("janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro",
         "outubro", "novembro", "dezembro")


def registrar_fontes() -> None:
    for nome, arquivo in (("Texto", "Inter-400.ttf"), ("TextoMedio", "Inter-500.ttf"),
                          ("TextoForte", "Inter-600.ttf"), ("Marca", "SpaceGrotesk-500.ttf"),
                          ("MarcaForte", "SpaceGrotesk-700.ttf")):
        if nome not in pdfmetrics.getRegisteredFontNames():
            pdfmetrics.registerFont(TTFont(nome, str(FONTES / arquivo)))
    pdfmetrics.registerFontFamily("Texto", normal="Texto", bold="TextoForte", italic="Texto", boldItalic="TextoForte")


def data_por_extenso(data: str) -> str:
    """"15/10/2026" vira "15 de outubro de 2026"."""
    dia, mes, ano = data.split("/")
    return f"{int(dia)} de {MESES[int(mes) - 1]} de {ano}"


def sem_quebra(texto: str) -> str:
    """Mantém o nome da equipe numa linha só."""
    return escape(texto).replace(" ", "&nbsp;")


def endereco_curto(url: str) -> str:
    return url.split("://", 1)[-1]


def moldura(tela: Canvas) -> None:
    tela.setFillColor(PAPEL)
    tela.rect(0, 0, LARGURA, ALTURA, stroke=0, fill=1)
    tela.setStrokeColor(OURO)
    tela.setLineWidth(1.2)
    tela.rect(MARGEM, MARGEM, LARGURA - 2 * MARGEM, ALTURA - 2 * MARGEM)
    tela.setStrokeColor(OURO_CLARO)
    tela.setLineWidth(0.5)
    recuo = MARGEM + 3 * mm
    tela.rect(recuo, recuo, LARGURA - 2 * recuo, ALTURA - 2 * recuo)


def fio(tela: Canvas, altura: float, meia_largura: float) -> None:
    tela.setStrokeColor(OURO)
    tela.setLineWidth(0.6)
    tela.line(CENTRO - meia_largura, altura, CENTRO + meia_largura, altura)


def cabecalho(tela: Canvas) -> None:
    lado = 19 * mm
    tela.drawImage(str(EMBLEMA), CENTRO - lado / 2, ALTURA - 45 * mm, width=lado, height=lado, mask="auto")
    tela.setFillColor(OURO)
    tela.setFont("MarcaForte", 9.5)
    tela.drawCentredString(CENTRO, ALTURA - 52 * mm, "H I K A R I")
    tela.setFillColor(TINTA)
    tela.setFont("MarcaForte", 26)
    tela.drawCentredString(CENTRO, ALTURA - 64 * mm, "Certificado de participação")
    fio(tela, ALTURA - 69 * mm, 14 * mm)


def nome_do_participante(tela: Canvas, nome: str) -> None:
    tela.setFillColor(TINTA_SUAVE)
    tela.setFont("Texto", 12)
    tela.drawCentredString(CENTRO, ALTURA - 82 * mm, "Certificamos que")
    tamanho = 34
    while pdfmetrics.stringWidth(nome, "MarcaForte", tamanho) > LARGURA - 80 * mm and tamanho > 18:
        tamanho -= 1
    tela.setFillColor(TINTA)
    tela.setFont("MarcaForte", tamanho)
    tela.drawCentredString(CENTRO, ALTURA - 98 * mm, nome)


def corpo(tela: Canvas, certificado: Certificado) -> None:
    estilo = ParagraphStyle("corpo", fontName="Texto", fontSize=13.5, leading=21, textColor=TINTA,
                            alignment=TA_CENTER)
    texto = (f"participou da <font name='MarcaForte' color='#A8823F'>{escape(certificado.evento)}</font>, "
             f"competição de caça a ameaças (threat hunting) realizada em {data_por_extenso(certificado.data)} "
             f"na plataforma Hikari, com carga horária de {certificado.duracao}, como integrante da equipe "
             f"<b>{sem_quebra(certificado.equipe)}</b>.")
    paragrafo = Paragraph(texto, estilo)
    _, altura = paragrafo.wrap(LARGURA_DO_TEXTO, 60 * mm)
    paragrafo.drawOn(tela, CENTRO - LARGURA_DO_TEXTO / 2, ALTURA - 110 * mm - altura)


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
    tela.drawRightString(texto, base + 13 * mm, f"Código {certificado.codigo}")
    tela.setFillColor(TINTA_SUAVE)
    tela.setFont("Texto", 8.5)
    tela.drawRightString(texto, base + 8 * mm, f"Emitido em {data_por_extenso(certificado.emitido_em)}")
    tela.drawRightString(texto, base + 3.5 * mm, "Confira a autenticidade em")
    tela.setFillColor(TINTA)
    tela.drawRightString(texto, base - 1 * mm, endereco_curto(url))


def gerar_pdf(certificado: Certificado, emissor: Emissor, url_de_verificacao: str) -> bytes:
    registrar_fontes()
    saida = BytesIO()
    tela = Canvas(saida, pagesize=(LARGURA, ALTURA))
    tela.setTitle(f"Certificado de participação — {certificado.nome_completo}")
    tela.setAuthor("Plataforma Hikari")
    tela.setSubject(certificado.evento)
    moldura(tela)
    cabecalho(tela)
    nome_do_participante(tela, certificado.nome_completo)
    corpo(tela, certificado)
    assinatura(tela, emissor)
    verificacao(tela, certificado, url_de_verificacao)
    tela.showPage()
    tela.save()
    return saida.getvalue()
