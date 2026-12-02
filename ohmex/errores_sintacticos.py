from ohmex.tokens import Token


ERRORES_SINTACTICOS = {
    "ES01": "Se esperaba la palabra circuito al inicio del programa.",
    "ES02": "Se esperaba el nombre del circuito entre comillas.",
    "ES03": "Se esperaba una llave de apertura ({).",
    "ES04": "Se esperaba una llave de cierre (}).",
    "ES05": "Se esperaba una instrucción válida o el cierre del bloque.",
    "ES06": "Se esperaba un identificador después de la palabra reservada.",
    "ES07": "Se esperaba el operador de asignación (=).",
    "ES08": "Se esperaba un literal numérico con unidad.",
    "ES09": "Se esperaba un punto y coma (;) al final de la instrucción.",
    "ES10": "No se permiten instrucciones después del circuito principal.",
    "ES11": "Se esperaba el identificador del componente.",
    "ES12": "Se esperaba un punto (.) después del identificador.",
    "ES13": "Se esperaba el nombre de la terminal después del punto.",
    "ES14": "Se esperaba el operador de conexión (->).",
    "ES15": "Se esperaba un identificador o una expresión entre paréntesis.",
    "ES16": "Se esperaba el paréntesis de cierre.",
    "ES17": "Se esperaba un operador o el final de la expresión.",
    "ES18": "Token inesperado durante el análisis sintáctico.",
}


class ErrorSintactico(Exception):
    def __init__(self, codigo: str, token: Token,
                 esperados: tuple[str, ...], *,
                 insercion: tuple[int, int] | None = None):
        self.codigo = codigo
        self.linea_encontrado = token.linea
        self.columna_encontrado = token.columna
        self.es_insercion = insercion is not None
        self.linea, self.columna = insercion or (token.linea, token.columna)
        self.encontrado = token.tipo
        self.lexema = token.lexema
        self.esperados = esperados
        self.mensaje = ERRORES_SINTACTICOS[codigo]
        super().__init__(self.mensaje)
