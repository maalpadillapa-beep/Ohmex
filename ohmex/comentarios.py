
# Actualizar linea y columna al recorrer un texto
def actualizar_ubicacion(
    texto: str,
    linea: int,
    columna: int
) -> tuple[int, int]:

    i = 0

    while i < len(texto):

        caracter = texto[i]

        if caracter == "\r":
            if i + 1 < len(texto) and texto[i + 1] == "\n":
                i += 1

            linea += 1
            columna = 1

        elif caracter == "\n":
            linea += 1
            columna = 1

        else:
            columna += 1

        i += 1

    return linea, columna


# Reconocer comentarios de linea y de bloque
def reconocer_comentario(
    codigo: str,
    posicion: int,
    linea: int,
    columna: int
) -> tuple[int, int, int] | None:

    # Comentario de linea: //
    if codigo.startswith("//", posicion):

        fin = posicion + 2

        while fin < len(codigo) and codigo[fin] not in "\r\n":
            fin += 1

    # Comentario de bloque: /* */
    elif codigo.startswith("/*", posicion):

        cierre = codigo.find("*/", posicion + 2)

        if cierre == -1:
            raise ValueError(
                f"Comentario de bloque sin cerrar "
                f"en linea {linea}, columna {columna}"
            )

        fin = cierre + 2

    else:
        return None

    # Actualizar la ubicacion despues del comentario
    nueva_linea, nueva_columna = actualizar_ubicacion(
        codigo[posicion:fin],
        linea,
        columna
    )

    return fin, nueva_linea, nueva_columna
