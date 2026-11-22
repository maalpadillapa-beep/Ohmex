
import re

from ohmex.tokens import Token


# Expresion regular para literales numericos
PATRON_LITERAL = re.compile(
    r"(?P<numero>[0-9]+(?:\.[0-9]+)?)"
    r"(?P<prefijo>p|n|u|µ|m|k|M|G)?"
    r"(?P<unidad>ohm|Hz|F|H|V|A)"
    r"(?![A-Za-zÁÉÍÓÚáéíóúÑñ0-9_µ])"
)


# Reconocer un literal numerico con unidad
def reconocer_literal(
    codigo: str,
    posicion: int,
    linea: int,
    columna: int
) -> tuple[Token, int] | None:

    coincidencia = PATRON_LITERAL.match(codigo, posicion)

    if coincidencia is None:
        return None

    lexema = coincidencia.group()

    # Separar las partes del literal
    numero_texto = coincidencia.group("numero")
    prefijo = coincidencia.group("prefijo")
    unidad = coincidencia.group("unidad")

    # Convertir el numero
    if "." in numero_texto:
        numero = float(numero_texto)
    else:
        numero = int(numero_texto)

    # Guardar la informacion del literal
    valor = (numero, prefijo, unidad)

    token = Token(
        tipo="LITERAL",
        lexema=lexema,
        linea=linea,
        columna=columna,
        valor=valor
    )

    return token, coincidencia.end()
