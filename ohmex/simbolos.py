
from ohmex.tokens import Token


# Operadores formados por dos caracteres
OPERADORES_DOBLES = {
    "||": "OP_PARALELO",
    "->": "OP_CONECTA"
}


# Operadores y delimitadores de un caracter
SIMBOLOS_SIMPLES = {
    "+": "OP_SERIE",
    "=": "OP_ASIGNACION",
    ".": "PUNTO",
    "{": "LLAVE_ABRE",
    "}": "LLAVE_CIERRA",
    "(": "PAR_ABRE",
    ")": "PAR_CIERRA",
    ";": "PUNTO_COMA"
}


# Reconocer operadores y delimitadores
def reconocer_simbolo(
    codigo: str,
    posicion: int,
    linea: int,
    columna: int
) -> tuple[Token, int] | None:

    if posicion < 0 or posicion >= len(codigo):
        return None

    # Primero revisar operadores de dos caracteres
    fragmento = codigo[posicion:posicion + 2]

    if fragmento in OPERADORES_DOBLES:
        tipo = OPERADORES_DOBLES[fragmento]

        token = Token(
            tipo=tipo,
            lexema=fragmento,
            linea=linea,
            columna=columna
        )

        return token, posicion + 2

    # Despues revisar simbolos de un caracter
    caracter = codigo[posicion]

    if caracter in SIMBOLOS_SIMPLES:
        tipo = SIMBOLOS_SIMPLES[caracter]

        token = Token(
            tipo=tipo,
            lexema=caracter,
            linea=linea,
            columna=columna
        )

        return token, posicion + 1

    return None
