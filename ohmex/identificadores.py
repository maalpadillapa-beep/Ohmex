
import re

from ohmex.tokens import Token
from ohmex.reservadas import clasificar_palabra


# Expresion regular de los identificadores de Ohmex
PATRON_IDENTIFICADOR = re.compile(
    r"[A-Za-zÁÉÍÓÚáéíóúÑñ][A-Za-zÁÉÍÓÚáéíóúÑñ0-9_]*"
)


# Reconocer un identificador desde una posicion
def reconocer_identificador(
    codigo: str,
    posicion: int,
    linea: int,
    columna: int
) -> tuple[Token, int] | None:

    coincidencia = PATRON_IDENTIFICADOR.match(codigo, posicion)

    if coincidencia is None:
        return None

    lexema = coincidencia.group()
    tipo = clasificar_palabra(lexema)

    token = Token(
        tipo=tipo,
        lexema=lexema,
        linea=linea,
        columna=columna,
        valor=lexema
    )

    return token, coincidencia.end()
