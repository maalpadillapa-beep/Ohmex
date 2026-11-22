
from ohmex.tokens import Token
from ohmex.identificadores import reconocer_identificador
from ohmex.simbolos import reconocer_simbolo
from ohmex.literales import reconocer_literal
from ohmex.cadenas import reconocer_cadena
from ohmex.comentarios import reconocer_comentario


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

        # Reconocer y descartar comentarios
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

        # Reconocer literales numericos con unidades
        resultado = reconocer_literal(
            codigo, posicion, linea, columna
        )

        if resultado is not None:
            token, nueva_posicion = resultado

            tokens.append(token)

            columna += nueva_posicion - posicion
            posicion = nueva_posicion
            continue

        # Reconocer identificadores y palabras reservadas
        resultado = reconocer_identificador(
            codigo, posicion, linea, columna
        )

        if resultado is not None:
            token, nueva_posicion = resultado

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

        # Caracteres que todavia no reconocemos
        raise ValueError(
            f"Reconocimiento pendiente para '{caracter}' "
            f"en linea {linea}, columna {columna}"
        )

    # Agregar el token de fin de archivo
    tokens.append(Token("EOF", "", linea, columna))

    return tokens
