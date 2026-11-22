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
