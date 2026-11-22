
import re

from ohmex.tokens import Token
from ohmex.errores import crear_error
from ohmex.literales import PATRON_LITERAL
from ohmex.reservadas import PALABRAS_RESERVADAS


# Prefijos permitidos
PREFIJOS_PERMITIDOS = {
    "p", "n", "u", "µ", "m", "k", "M", "G"
}

# Unidades permitidas
UNIDADES_PERMITIDAS = (
    "ohm", "Hz", "F", "H", "V", "A"
)

# Secuencias que comienzan con un numero
PATRON_CANDIDATO_NUMERICO = re.compile(
    r"[0-9]+(?:[.,][0-9]*)*"
    r"(?:[A-Za-zÁÉÍÓÚáéíóúÑñµ]"
    r"[A-Za-zÁÉÍÓÚáéíóúÑñ0-9_µ]*)?"
)

# Posibles identificadores con letras y numeros
PATRON_NOMBRE_CON_NUMEROS = re.compile(
    r"[A-Za-zÁÉÍÓÚáéíóúÑñ]"
    r"[A-Za-zÁÉÍÓÚáéíóúÑñ0-9_]*"
    r"[0-9]"
    r"[A-Za-zÁÉÍÓÚáéíóúÑñ0-9_]*"
)


def reconocer_error_numerico(
    codigo: str,
    posicion: int,
    linea: int,
    columna: int
) -> tuple[Token, int] | None:

    coincidencia = PATRON_CANDIDATO_NUMERICO.match(
        codigo, posicion
    )

    if coincidencia is None:
        return None

    lexema = coincidencia.group()

    # Comprobar primero si es un literal valido
    if PATRON_LITERAL.fullmatch(lexema):
        return None

    # E05: Numero con varios puntos decimales
    if re.match(r"^[0-9]+(?:\.[0-9]*){2,}", lexema):
        codigo_error = "E05"

    # E13: Coma como separador decimal
    elif re.match(r"^[0-9]+,[0-9]+", lexema):
        codigo_error = "E13"

    # E04: Decimal incompleto
    elif re.match(r"^[0-9]+\.(?![0-9])", lexema):
        codigo_error = "E04"

    # E03: Numero sin unidad
    elif re.fullmatch(r"[0-9]+(?:\.[0-9]+)?", lexema):
        codigo_error = "E03"

    else:
        numero = re.match(
            r"[0-9]+(?:\.[0-9]+)?",
            lexema
        )

        resto = lexema[numero.end():]

        # Por defecto, unidad no reconocida
        codigo_error = "E06"

        # E07: Prefijo incorrecto seguido de unidad valida
        for unidad in UNIDADES_PERMITIDAS:
            if resto.endswith(unidad):

                prefijo = resto[:-len(unidad)]

                if (
                    len(prefijo) == 1
                    and prefijo not in PREFIJOS_PERMITIDOS
                ):
                    codigo_error = "E07"
                    break

        # E02: Identificador que comienza con numero
        if codigo_error == "E06":

            # Ejemplo: 2resistencia
            es_reservada = resto in PALABRAS_RESERVADAS

            # Ejemplo: 2R1
            parece_identificador = (
                PATRON_NOMBRE_CON_NUMEROS.fullmatch(resto)
                is not None
            )

            # Evitar confundir 10V2 con 2R1
            comienza_con_unidad = any(
                resto.startswith(unidad)
                for unidad in UNIDADES_PERMITIDAS
            )

            if es_reservada or (
                parece_identificador
                and not comienza_con_unidad
            ):
                codigo_error = "E02"

    error = crear_error(
        codigo_error,
        lexema,
        linea,
        columna
    )

    return error, coincidencia.end()
