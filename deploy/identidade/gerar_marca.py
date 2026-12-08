"""Gera os arquivos da marca do Hikari a partir da geometria do monograma.

Saída em assets/img do tema (origem que o vite copia) e em static/img (o que
o servidor entrega): o monograma para telas escuras e para papel, a versão para
tamanhos pequenos (cabeçalho e favicon), favicon.ico, o PNG usado no
certificado em PDF e a imagem de compartilhamento (1200×630) que acompanha um
link do Hikari em redes e mensageiros.
Precisa de rsvg-convert e ImageMagick (magick) só para os arquivos raster.
"""
import subprocess
import tempfile
from pathlib import Path

TEMA = Path(__file__).resolve().parents[2] / "ctfd" / "CTFd" / "themes" / "hikari-theme"
DESTINOS = (TEMA / "assets" / "img", TEMA / "static" / "img")

# Paleta "noite e luz": Hikari é luz, e caçar ameaças é achar o sinal no
# escuro. O ouro é a luz (lâmina, líder, pódio); o ciano é a operação. Os dois
# se distinguem também para quem não separa vermelho de verde.
NOITE = "#0b1020"
MARFIM = "#eef1f6"
CIANO = "#5cc8e8"
OURO = "#f0b23e"
# No papel branco, o ciano e o ouro de tela perdem contraste; estes passam de 3:1.
CIANO_PAPEL = "#1c7398"
OURO_PAPEL = "#92670f"


def monograma(frente: str, frio: str = CIANO, luz: str = OURO) -> str:
    """H de hastes chanfradas, lâmina central que o atravessa e anel aberto em cima e embaixo."""
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100">'
        f'<path d="M43,6.6 A44,44 0 0 0 43,93.4" fill="none" stroke="{frio}" stroke-width="3.4"/>'
        f'<path d="M57,6.6 A44,44 0 0 1 57,93.4" fill="none" stroke="{luz}" stroke-width="3.4"/>'
        f'<g fill="{frente}">'
        '<polygon points="28.5,21 35,27.5 35,72.5 28.5,79"/>'
        '<polygon points="71.5,21 65,27.5 65,72.5 71.5,79"/>'
        '<rect x="35" y="46.8" width="30" height="6.4"/>'
        "</g>"
        f'<g fill="{luz}">'
        '<polygon points="50,1 52.8,6 52.8,44.5 47.2,44.5 47.2,6"/>'
        '<polygon points="47.2,55.5 52.8,55.5 52.8,94 50,99 47.2,94"/>'
        "</g></svg>"
    )


def monograma_pequeno(frente: str, frio: str = CIANO, luz: str = OURO) -> str:
    """O mesmo desenho numa grade de 32: anel e hastes com pelo menos 1,2 px a 16 px.

    Abaixo de 48 px o monograma fino vira fio; aqui os traços engrossam e as
    hastes perdem o chanfro, que nesse tamanho só borrava.
    """
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32">'
        f'<path d="M13.6,2.6 A13.6,13.6 0 0 0 13.6,29.4" fill="none" stroke="{frio}" stroke-width="2.6"/>'
        f'<path d="M18.4,2.6 A13.6,13.6 0 0 1 18.4,29.4" fill="none" stroke="{luz}" stroke-width="2.6"/>'
        f'<g fill="{frente}">'
        '<rect x="8" y="9" width="3.4" height="14"/>'
        '<rect x="20.6" y="9" width="3.4" height="14"/>'
        '<rect x="11.4" y="14.6" width="9.2" height="2.8"/>'
        "</g>"
        f'<g fill="{luz}">'
        '<rect x="14.7" y="3" width="2.6" height="10"/>'
        '<rect x="14.7" y="19" width="2.6" height="10"/>'
        "</g></svg>"
    )


def icone() -> str:
    """Favicon e ícone de aplicativo: a versão pequena sobre a noite."""
    return monograma_pequeno(MARFIM).replace(
        'viewBox="0 0 32 32">', f'viewBox="0 0 32 32"><rect width="32" height="32" rx="6" fill="{NOITE}"/>', 1)


# Os 24 primeiros intervalos, em segundos, entre as consultas da estação
# WKS-ENG-117 ao canal de comando do cenário Aurora: o mesmo ritmo da capa.
RITMO_DO_CANAL = (287, 291, 300, 287, 296, 287, 304, 309, 308, 303, 298, 312,
                  292, 288, 306, 290, 296, 303, 286, 313, 305, 297, 290, 306)
MARFIM_ESMAECIDO = "#9aa6bd"
FIO = "#26334d"


def cartao_social() -> str:
    """Fundo da interface, monograma, nome, promessa da capa e o ritmo do canal."""
    marca = monograma(MARFIM).replace('viewBox="0 0 100 100"', 'x="96" y="175" width="280" height="280" viewBox="0 0 100 100"')
    pontos = "".join(
        f'<circle cx="{470 + indice * 27}" cy="{528 - (intervalo - 300) * 1.6:.1f}" r="4.5" fill="{OURO}"/>'
        for indice, intervalo in enumerate(RITMO_DO_CANAL)
    )
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="630" viewBox="0 0 1200 630">'
        f'<rect width="1200" height="630" fill="{NOITE}"/>'
        f'<line x1="440" y1="96" x2="440" y2="534" stroke="{FIO}" stroke-width="1"/>'
        f"{marca}"
        f'<text x="470" y="170" font-family="Inter" font-weight="600" font-size="30" letter-spacing="9" fill="{MARFIM}">HIKARI</text>'
        f'<text x="470" y="206" font-family="Inter" font-size="22" fill="{OURO}">siga a evidência</text>'
        f'<text font-family="Inter" font-weight="600" font-size="50" fill="{MARFIM}">'
        '<tspan x="470" y="300">Threat hunting gamificado,</tspan>'
        '<tspan x="470" y="362">individual ou em equipe.</tspan></text>'
        f'<text x="470" y="430" font-family="Inter" font-size="22" fill="{MARFIM_ESMAECIDO}">Investigue um incidente num SIEM real, contra o relógio.</text>'
        f'<line x1="470" y1="528" x2="1092" y2="528" stroke="{FIO}" stroke-width="1" stroke-dasharray="4 6"/>'
        f"{pontos}"
        "</svg>"
    )


def rasterizar(svg: Path, png: Path, lado: int) -> None:
    subprocess.run(["rsvg-convert", "-w", str(lado), "-h", str(lado), str(svg), "-o", str(png)], check=True)


def gravar(destino: Path) -> None:
    marca_clara = destino / "hikari-marca-clara.svg"
    simbolo = destino / "hikari-icone.svg"
    (destino / "hikari-marca.svg").write_text(monograma(MARFIM))
    (destino / "hikari-marca-pequena.svg").write_text(monograma_pequeno(MARFIM))
    marca_clara.write_text(monograma(NOITE, CIANO_PAPEL, OURO_PAPEL))
    (destino / "hikari-marca-clara-pequena.svg").write_text(monograma_pequeno(NOITE, CIANO_PAPEL, OURO_PAPEL))
    simbolo.write_text(icone())
    rasterizar(marca_clara, destino / "hikari-marca-clara.png", 600)
    social = destino / "hikari-social.svg"
    social.write_text(cartao_social())
    subprocess.run(["rsvg-convert", str(social), "-o", str(destino / "hikari-social.png")], check=True)
    with tempfile.TemporaryDirectory() as pasta:
        tamanhos = (16, 32, 48)
        imagens = [Path(pasta) / f"{lado}.png" for lado in tamanhos]
        for lado, imagem in zip(tamanhos, imagens):
            rasterizar(simbolo, imagem, lado)
        subprocess.run(["magick", *map(str, imagens), str(destino / "favicon.ico")], check=True)


if __name__ == "__main__":
    for pasta in DESTINOS:
        gravar(pasta)
