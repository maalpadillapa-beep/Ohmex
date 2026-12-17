# Palabras reservadas del lenguaje Ohmex

PALABRAS_RESERVADAS = {
    "circuito": "KW_CIRCUITO",
    "subcircuito": "KW_SUBCIRCUITO",
    "fuente": "KW_FUENTE",
    "resistencia": "KW_RESISTENCIA",
    "capacitor": "KW_CAPACITOR",
    "inductor": "KW_INDUCTOR",
    "red": "KW_RED",
    "conectar": "KW_CONECTAR",
    "medir": "KW_MEDIR"
}


# Identificar si una palabra es reservada
def clasificar_palabra(lexema: str) -> str:
    return PALABRAS_RESERVADAS.get(
        lexema, "IDENTIFICADOR"
    )


# Distancia de edicion con transposicion de letras contiguas.
def distancia_edicion(a: str, b: str) -> int:
    filas = [list(range(len(b) + 1))]
    for i, letra in enumerate(a, 1):
        fila = [i]
        for j, otra in enumerate(b, 1):
            costo = min(filas[i - 1][j] + 1, fila[j - 1] + 1,
                        filas[i - 1][j - 1] + (letra != otra))
            if i > 1 and j > 1 and letra == b[j - 2] and a[i - 2] == otra:
                costo = min(costo, filas[i - 2][j - 2] + 1)
            fila.append(costo)
        filas.append(fila)
    return filas[-1][-1]


def sugerir_reservada(lexema: str) -> str | None:
    if not lexema.isalpha() or len(lexema) < 2:
        return None
    palabra = lexema.casefold()
    candidatos = []
    for reservada in PALABRAS_RESERVADAS:
        # Admitir abreviaturas claras: fue -> fuente, resiste -> resistencia.
        prefijo = (len(palabra) >= 3 and reservada.startswith(palabra)
                   and len(palabra) * 2 >= len(reservada)
                   and len(reservada) - len(palabra) <= 4)
        limite = 2 if len(reservada) >= 7 else 1
        if not prefijo and abs(len(palabra) - len(reservada)) > limite:
            continue
        distancia = distancia_edicion(palabra, reservada)
        if prefijo or distancia <= limite:
            candidatos.append((distancia, reservada))
    candidatos.sort()
    if not candidatos or (len(candidatos) > 1 and candidatos[0][0] == candidatos[1][0]):
        return None
    return candidatos[0][1]
