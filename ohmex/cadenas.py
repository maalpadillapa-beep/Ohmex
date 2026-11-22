
import re

from ohmex.tokens import Token


# Expresion regular para cadenas de texto
PATRON_CADENA = re.compile(
    r'"[^"\r\n]*"'
)


# Reconocer una cadena desde una posicion
def reconocer_cadena(
    codigo: str,
    posicion: int,
    linea: int,
    columna: int
) -> tuple[Token, int] | None:

    coincidencia = PATRON_CADENA.match(codigo, posicion)

    if coincidencia is None:
        return None

    lexema = coincidencia.group()

    token = Token(
        tipo="CADENA",
        lexema=lexema,
        linea=linea,
        columna=columna,
        valor=lexema
    )

    return token, coincidencia.end()