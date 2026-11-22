
from ohmex.tokens import Token


# Errores lexicos definidos para Ohmex
ERRORES_LEXICOS = {
    "E01": "Simbolo no reconocido.",
    "E02": "El identificador debe comenzar con una letra.",
    "E03": "El literal numerico no tiene unidad.",
    "E04": "Falta un digito despues del punto decimal.",
    "E05": "El numero contiene mas de un punto decimal.",
    "E06": "La unidad utilizada no esta definida en Ohmex.",
    "E07": "El prefijo utilizado no esta permitido.",
    "E08": "La cadena de texto no tiene comillas de cierre.",
    "E09": "El comentario de bloque no tiene cierre */.",
    "E10": "El operador de paralelo esta incompleto.",
    "E11": "El operador de conexion esta incompleto.",
    "E12": "El delimitador no esta definido en Ohmex.",
    "E13": "Se utilizo una coma en lugar del punto decimal."
}


# Crear un token de error lexico
def crear_error(
    codigo: str,
    lexema: str,
    linea: int,
    columna: int
) -> Token:

    if codigo not in ERRORES_LEXICOS:
        raise ValueError(
            f"Codigo de error desconocido: {codigo}"
        )

    mensaje = ERRORES_LEXICOS[codigo]

    token = Token(
        tipo="ERROR_LEXICO",
        lexema=lexema,
        linea=linea,
        columna=columna,
        valor=(codigo, lexema, mensaje, linea, columna)
    )

    return token
