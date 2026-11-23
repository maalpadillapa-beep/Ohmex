
import re

from ohmex.tokens import Token
from ohmex.errores import crear_error
from ohmex.literales import PATRON_LITERAL


# Prefijos permitidos en Ohmex
PREFIJOS_PERMITIDOS = {
    "p", "n", "u", "µ", "m", "k", "M", "G"
}

# Unidades permitidas en Ohmex
UNIDADES_PERMITIDAS = (
    "ohm", "Hz", "F", "H", "V", "A"
)


# Reconocer una secuencia que comienza con un numero
PATRON_CANDIDATO_NUMERICO = re.compile(
    r"[0-9]+(?:[.,][0-9]*)*"
    r"(?:[A-Za-zÁÉÍÓÚáéíóúÑñ_µ]"
    r"[A-Za-zÁÉÍÓÚáéíóúÑñ0-9_µ]*)?"
)


def reconocer_error_numerico(
    codigo: str,
    posicion: int,
    linea: int,
    columna: int
) -> tuple[Token, int] | None:

    # Buscar la secuencia numerica completa
    coincidencia = PATRON_CANDIDATO_NUMERICO.match(
        codigo, posicion
    )

    if coincidencia is None:
        return None

    lexema = coincidencia.group()

    # Si es un literal valido, no generar error
    if PATRON_LITERAL.fullmatch(lexema):
        return None

    # E05: Numero con varios puntos decimales
    if re.match(r"^[0-9]+(?:\.[0-9]*){2,}", lexema):
        codigo_error = "E05"

    # E13: Coma en lugar de punto decimal
    elif re.match(r"^[0-9]+,[0-9]+", lexema):
        codigo_error = "E13"

    # E04: Decimal incompleto
    elif re.match(r"^[0-9]+\.(?![0-9])", lexema):
        codigo_error = "E04"

    # E03: Numero sin unidad
    elif re.fullmatch(r"[0-9]+(?:\.[0-9]+)?", lexema):
        codigo_error = "E03"

    else:
        # Separar la parte numerica
        numero = re.match(
            r"[0-9]+(?:\.[0-9]+)?",
            lexema
        )

        resto = lexema[numero.end():]

        # E06: Sufijo o unidad no reconocida
        codigo_error = "E06"

        # E07: Prefijo incorrecto seguido de una unidad valida
        for unidad in UNIDADES_PERMITIDAS:

            if resto.endswith(unidad):

                prefijo = resto[:-len(unidad)]

                if (
                    len(prefijo) == 1
                    and prefijo not in PREFIJOS_PERMITIDOS
                ):
                    codigo_error = "E07"
                    break

    # Registrar el error lexico
    error = crear_error(
        codigo_error,
        lexema,
        linea,
        columna
    )

    return error, coincidencia.end()
