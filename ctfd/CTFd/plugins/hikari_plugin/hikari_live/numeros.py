"""Números como a plateia lê: separador de milhar com ponto, à brasileira."""


def milhar(valor: int) -> str:
    return f"{valor:,}".replace(",", ".")
