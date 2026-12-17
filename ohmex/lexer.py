
import re

from ohmex.tokens import Token
from ohmex.identificadores import reconocer_identificador
from ohmex.reservadas import sugerir_reservada
from ohmex.simbolos import reconocer_simbolo
from ohmex.literales import reconocer_literal
from ohmex.cadenas import reconocer_cadena
from ohmex.comentarios import reconocer_comentario, actualizar_ubicacion
from ohmex.errores import crear_error
from ohmex.errores_numericos import reconocer_error_numerico


# Identificadores que comienzan con guion bajo
PATRON_IDENTIFICADOR_INCORRECTO = re.compile(
    r"_[A-Za-zÁÉÍÓÚáéíóúÑñ0-9_]*"
)


# Candidatos a identificador con inicio numerico (sin decimales).
PATRON_IDENTIFICADOR_NUMERICO = re.compile(
    r"[0-9]+[A-Za-zÁÉÍÓÚáéíóúÑñ_][A-Za-zÁÉÍÓÚáéíóúÑñ0-9_]*"
)

# Contextos inmediatos donde la gramatica espera un identificador.
ANTES_DE_IDENTIFICADOR = {
    "KW_FUENTE", "KW_RESISTENCIA", "KW_CAPACITOR", "KW_INDUCTOR",
    "KW_RED", "KW_SUBCIRCUITO", "KW_CONECTAR", "KW_MEDIR",
    "PUNTO", "OP_CONECTA", "OP_SERIE", "OP_PARALELO", "PAR_ABRE"
}


def contexto_identificador(tokens: list[Token]) -> bool:
    if not tokens:
        return False

    if tokens[-1].tipo in ANTES_DE_IDENTIFICADOR:
        return True

    # red nombre = Factor; en una declaracion de componente, '='
    # espera un literal y se conservan los diagnosticos numericos.
    return (
        len(tokens) >= 3
        and tokens[-1].tipo == "OP_ASIGNACION"
        and tokens[-2].tipo == "IDENTIFICADOR"
        and tokens[-3].tipo == "KW_RED"
    )


def analizar(codigo: str) -> list[Token]:

    tokens = []

    posicion = 0
    linea = 1
    columna = 1

    while posicion < len(codigo):

        caracter = codigo[posicion]

        # Ignorar espacios y tabulaciones
        if caracter in " \t":
            posicion += 1
            columna += 1
            continue

        # Reconocer saltos de linea
        if caracter in "\n\r":
            if caracter == "\r" and codigo[posicion:posicion + 2] == "\r\n":
                posicion += 2
            else:
                posicion += 1

            linea += 1
            columna = 1
            continue

        # E09: Comentario de bloque sin cerrar
        if codigo.startswith("/*", posicion):

            cierre = codigo.find("*/", posicion + 2)

            if cierre == -1:

                lexema = codigo[posicion:]

                error = crear_error(
                    "E09", lexema, linea, columna
                )

                tokens.append(error)

                # Actualizar la ubicacion hasta EOF
                linea, columna = actualizar_ubicacion(
                    lexema, linea, columna
                )

                posicion = len(codigo)
                continue

        # Reconocer y descartar comentarios validos
        resultado = reconocer_comentario(
            codigo, posicion, linea, columna
        )

        if resultado is not None:
            nueva_posicion, nueva_linea, nueva_columna = resultado

            posicion = nueva_posicion
            linea = nueva_linea
            columna = nueva_columna
            continue

        # Reconocer cadenas de texto
        resultado = reconocer_cadena(
            codigo, posicion, linea, columna
        )

        if resultado is not None:
            token, nueva_posicion = resultado

            tokens.append(token)

            columna += nueva_posicion - posicion
            posicion = nueva_posicion
            continue

        # E08: Cadena sin cerrar
        if caracter == '"':

            fin = posicion + 1

            while fin < len(codigo) and codigo[fin] not in "\r\n":
                fin += 1

            lexema = codigo[posicion:fin]

            error = crear_error(
                "E08", lexema, linea, columna
            )

            tokens.append(error)

            columna += fin - posicion
            posicion = fin
            continue

        # Detectar errores numericos
        resultado = reconocer_error_numerico(
            codigo, posicion, linea, columna
        )

        if resultado is not None:
            token, nueva_posicion = resultado

            # E06/E07 son ambiguos si el lexema parece un identificador.
            # Reclasificar solo en un contexto que espera identificador.
            # Los literales validos y demas errores numericos no cambian.
            if (
                token.valor[0] in ("E06", "E07")
                and PATRON_IDENTIFICADOR_NUMERICO.fullmatch(token.lexema)
                and contexto_identificador(tokens)
            ):
                token = crear_error("E02", token.lexema, linea, columna)

            tokens.append(token)

            columna += nueva_posicion - posicion
            posicion = nueva_posicion
            continue

        # Reconocer literales numericos validos
        resultado = reconocer_literal(
            codigo, posicion, linea, columna
        )

        if resultado is not None:
            token, nueva_posicion = resultado

            tokens.append(token)

            columna += nueva_posicion - posicion
            posicion = nueva_posicion
            continue

        # E02: Identificador con inicio incorrecto
        coincidencia = PATRON_IDENTIFICADOR_INCORRECTO.match(
            codigo, posicion
        )

        if coincidencia is not None:
            lexema = coincidencia.group()

            error = crear_error(
                "E02", lexema, linea, columna
            )

            tokens.append(error)

            nueva_posicion = coincidencia.end()
            columna += nueva_posicion - posicion
            posicion = nueva_posicion
            continue

        # Reconocer identificadores y palabras reservadas
        resultado = reconocer_identificador(
            codigo, posicion, linea, columna
        )

        if resultado is not None:
            token, nueva_posicion = resultado

            # E14: aplicar similitud solo al inicio del programa o sentencia.
            # Los nombres, terminales y factores conservan su tipo original.
            if token.tipo == "IDENTIFICADOR" and (
                not tokens or tokens[-1].tipo in (
                    "LLAVE_ABRE", "PUNTO_COMA", "LLAVE_CIERRA"
                )
            ):
                sugerencia = sugerir_reservada(token.lexema)
                if sugerencia is not None:
                    token = crear_error("E14", token.lexema, linea, columna,
                                        sugerencia=sugerencia)

            tokens.append(token)

            columna += nueva_posicion - posicion
            posicion = nueva_posicion
            continue

        # Reconocer operadores y delimitadores
        resultado = reconocer_simbolo(
            codigo, posicion, linea, columna
        )

        if resultado is not None:
            token, nueva_posicion = resultado

            tokens.append(token)

            columna += nueva_posicion - posicion
            posicion = nueva_posicion
            continue

        # Detectar errores de simbolos
        if caracter == "|":
            codigo_error = "E10"

        elif caracter == "-":
            codigo_error = "E11"

        elif caracter in "[]":
            codigo_error = "E12"

        else:
            codigo_error = "E01"

        error = crear_error(
            codigo_error, caracter, linea, columna
        )

        tokens.append(error)

        posicion += 1
        columna += 1

    # Agregar EOF
    tokens.append(Token("EOF", "", linea, columna))

    return tokens
