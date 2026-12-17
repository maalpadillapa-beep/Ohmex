from ohmex.tokens import Token
from ohmex.errores_sintacticos import ErrorSintactico
from ohmex.nodos_ast import (
    ExpresionAST, SentenciaAST, NodoIdentificador, NodoOperacionBinaria,
    NodoPrograma, NodoDeclaracion, NodoLiteral, NodoRed, NodoTerminal,
    NodoConexion, NodoMedicion, NodoSubcircuito
)


TIPOS_COMPONENTE = (
    "KW_FUENTE", "KW_RESISTENCIA",
    "KW_CAPACITOR", "KW_INDUCTOR"
)

INICIO_SENTENCIA = TIPOS_COMPONENTE + (
    "KW_CONECTAR", "KW_MEDIR", "KW_RED", "KW_SUBCIRCUITO"
)

INICIO_FACTOR = ("IDENTIFICADOR", "PAR_ABRE")
FIN_EXPRESION = ("PUNTO_COMA", "PAR_CIERRA")

# Limites para informar que falta un delimitador
LIMITE_SENTENCIA = INICIO_SENTENCIA + (
    "LLAVE_CIERRA", "EOF"
)


class InterrupcionLexica(Exception):
    """Interrumpe una estructura danada sin duplicar el error lexico."""


class Parser:

    def __init__(self, tokens: list[Token]):
        if not tokens or tokens[-1].tipo != "EOF" or any(
            t.tipo == "EOF" for t in tokens[:-1]
        ):
            raise ValueError("La lista debe terminar con un único EOF.")

        self.tokens = tokens
        self.posicion = 0
        self.errores: list[ErrorSintactico] = []
        self.hay_errores_lexicos = any(t.tipo == "ERROR_LEXICO" for t in tokens)

    def actual(self) -> Token:
        return self.tokens[self.posicion]

    def reservada_mal_escrita(self) -> bool:
        token = self.actual()
        return token.tipo == "ERROR_LEXICO" and token.valor[0] == "E14"

    def comprobar_error_lexico(self):
        if self.actual().tipo == "ERROR_LEXICO":
            raise InterrupcionLexica()

    def identificador_lexicamente_invalido(self) -> bool:
        token = self.actual()
        return (token.tipo == "ERROR_LEXICO" and token.valor is not None
                and token.valor[0] == "E02")

    def consumir(self, tipo: str, codigo_error: str) -> Token:
        token = self.actual()

        # Recuperacion local: E02 identifica un nombre mal formado.
        # Consumirlo solo donde se espera un identificador para comprobar
        # el resto de la estructura, sin alterar el token ni aceptar el AST.
        if tipo == "IDENTIFICADOR" and self.identificador_lexicamente_invalido():
            self.posicion += 1
            return token

        self.comprobar_error_lexico()

        if token.tipo != tipo:
            if codigo_error in ("ES09", "ES16"):
                raise self.error_delimitador_faltante(codigo_error, tipo)
            raise ErrorSintactico(codigo_error, token, (tipo,))

        self.posicion += 1
        return token

    def error_delimitador_faltante(self, codigo: str, esperado: str):
        # El token de anticipacion indica donde se detecto el error;
        # la posicion de insercion se obtiene del ultimo token consumido.
        anterior = self.tokens[self.posicion - 1] if self.posicion else self.actual()
        partes = anterior.lexema.split("\n")
        linea = anterior.linea + len(partes) - 1
        columna = (anterior.columna + len(partes[0]) if len(partes) == 1
                   else len(partes[-1]) + 1)
        return ErrorSintactico(codigo, self.actual(), (esperado,),
                              insercion=(linea, columna))

    # Programa -> KW_CIRCUITO CADENA Bloque EOF
    def programa(self) -> NodoPrograma | None:
        inicio = nombre = None
        try:
            # E14 conserva el diagnostico sintactico junto al lexico.
            if self.reservada_mal_escrita():
                self.errores.append(ErrorSintactico(
                    "ES01", self.actual(), ("KW_CIRCUITO",)
                ))
            inicio = self.consumir("KW_CIRCUITO", "ES01")
            nombre = self.consumir("CADENA", "ES02")
            self.comprobar_error_lexico()
        except InterrupcionLexica:
            # Recuperar la cabecera solo si queda un bloque reconocible.
            # No buscar llaves arbitrariamente dentro de otras sentencias.
            while self.actual().tipo in (
                "ERROR_LEXICO", "KW_CIRCUITO", "CADENA"
            ):
                self.posicion += 1
            if self.actual().tipo != "LLAVE_ABRE":
                return

        sentencias = self.bloque()

        # Un error lexico despues del bloque ya fue reportado por el lexer.
        while self.actual().tipo == "ERROR_LEXICO":
            self.posicion += 1
        self.consumir("EOF", "ES10")

        # No presentar un arbol parcial como programa valido.
        if self.errores or self.hay_errores_lexicos or inicio is None or nombre is None:
            return None

        return NodoPrograma(
            inicio.linea, inicio.columna, nombre.lexema[1:-1], sentencias
        )

    # Bloque -> LLAVE_ABRE Sentencias LLAVE_CIERRA
    def bloque(self) -> tuple[SentenciaAST, ...]:
        self.consumir("LLAVE_ABRE", "ES03")
        sentencias = self.sentencias()
        # Si llegamos a EOF, registramos el cierre faltante
        # sin consumir EOF. Cada bloque pendiente hace lo mismo.
        if self.actual().tipo == "EOF":
            if not self.eof_oculto_por_error_lexico():
                self.errores.append(ErrorSintactico(
                    "ES04", self.actual(), ("LLAVE_CIERRA",)
                ))
        else:
            self.consumir("LLAVE_CIERRA", "ES04")

        return sentencias

    def eof_oculto_por_error_lexico(self):
        # Un comentario o cadena sin cerrar puede haber ocultado delimitadores.
        # No atribuir esos cierres faltantes al parser sin evidencia.
        if len(self.tokens) < 2:
            return False
        anterior = self.tokens[-2]
        return (anterior.tipo == "ERROR_LEXICO"
                and anterior.valor is not None
                and anterior.valor[0] in ("E08", "E09"))

    # Sentencias -> Sentencia Sentencias | epsilon
    def sentencias(self) -> tuple[SentenciaAST, ...]:
        nodos: list[SentenciaAST] = []

        while self.actual().tipo not in ("LLAVE_CIERRA", "EOF"):
            inicio = self.posicion

            try:
                nodo = self.sentencia()
                if nodo is not None:
                    nodos.append(nodo)
            except ErrorSintactico as error:
                self.errores.append(error)
                self.sincronizar_sentencia(inicio)
            except InterrupcionLexica:
                # El lexer ya registro el problema. Abandonar esta sentencia
                # sin generar un error sintactico por el mismo token.
                self.sincronizar_sentencia(inicio)

        return tuple(nodos)

    # Modo panico: abandonar la sentencia incorrecta y buscar
    # el inicio de otra sentencia o el fin del bloque.
    def sincronizar_sentencia(self, inicio: int):
        nivel = 0

        while self.actual().tipo != "EOF":
            tipo = self.actual().tipo

            if nivel == 0:
                if tipo == "LLAVE_CIERRA":
                    return

                if tipo in INICIO_SENTENCIA and self.posicion > inicio:
                    return

                if tipo == "PUNTO_COMA":
                    self.posicion += 1
                    return

            # Si aparece un bloque durante el descarte,
            # saltarlo completo sin confundir sus llaves
            # con las del bloque que se esta analizando.
            if tipo == "LLAVE_ABRE":
                nivel += 1
            elif tipo == "LLAVE_CIERRA":
                nivel -= 1
                if nivel == 0:
                    self.posicion += 1
                    return

            self.posicion += 1

        # Tambien registrar cierres faltantes de bloques descartados.
        for _ in range(0 if self.eof_oculto_por_error_lexico() else nivel):
            self.errores.append(ErrorSintactico(
                "ES04", self.actual(), ("LLAVE_CIERRA",)
            ))

    def sentencia(self) -> SentenciaAST | None:
        if self.reservada_mal_escrita():
            raise ErrorSintactico(
                "ES05", self.actual(), INICIO_SENTENCIA + ("LLAVE_CIERRA",)
            )
        self.comprobar_error_lexico()
        tipo = self.actual().tipo

        if tipo in TIPOS_COMPONENTE:
            return self.declaracion()
        elif tipo == "KW_CONECTAR":
            return self.conexion()
        elif tipo == "KW_MEDIR":
            return self.medicion()
        elif tipo == "KW_RED":
            return self.red()
        elif tipo == "KW_SUBCIRCUITO":
            return self.subcircuito()
        else:
            raise ErrorSintactico(
                "ES05", self.actual(),
                INICIO_SENTENCIA + ("LLAVE_CIERRA",)
            )

    # Declaracion -> Tipo IDENTIFICADOR OP_ASIGNACION LITERAL PUNTO_COMA
    def declaracion(self) -> NodoDeclaracion:
        tipo = self.tipo()
        nombre = self.consumir("IDENTIFICADOR", "ES06")
        self.consumir("OP_ASIGNACION", "ES07")
        literal = self.consumir("LITERAL", "ES08")
        self.consumir("PUNTO_COMA", "ES09")

        return NodoDeclaracion(
            tipo.linea, tipo.columna, tipo.lexema, nombre.lexema,
            NodoLiteral(literal.linea, literal.columna, literal.lexema)
        )

    def tipo(self) -> Token:
        self.comprobar_error_lexico()
        token = self.actual()

        if token.tipo not in TIPOS_COMPONENTE:
            raise ErrorSintactico("ES18", token, TIPOS_COMPONENTE)

        return self.consumir(token.tipo, "ES18")

    # Terminal -> IDENTIFICADOR PUNTO IDENTIFICADOR
    def terminal(self) -> NodoTerminal:
        componente = self.consumir("IDENTIFICADOR", "ES11")
        self.consumir("PUNTO", "ES12")
        nombre = self.consumir("IDENTIFICADOR", "ES13")

        return NodoTerminal(
            componente.linea, componente.columna,
            componente.lexema, nombre.lexema
        )

    def conexion(self) -> NodoConexion:
        inicio = self.consumir("KW_CONECTAR", "ES18")
        origen = self.terminal()
        self.consumir("OP_CONECTA", "ES14")
        destino = self.terminal()
        self.consumir("PUNTO_COMA", "ES09")

        return NodoConexion(inicio.linea, inicio.columna, origen, destino)

    def medicion(self) -> NodoMedicion:
        inicio = self.consumir("KW_MEDIR", "ES18")
        terminal = self.terminal()
        self.consumir("PUNTO_COMA", "ES09")

        return NodoMedicion(inicio.linea, inicio.columna, terminal)

    # Red -> KW_RED IDENTIFICADOR OP_ASIGNACION Expresion PUNTO_COMA
    def red(self) -> NodoRed | None:
        inicio = self.consumir("KW_RED", "ES18")
        nombre = self.consumir("IDENTIFICADOR", "ES06")
        self.consumir("OP_ASIGNACION", "ES07")
        expresion = self.expresion()
        self.consumir("PUNTO_COMA", "ES09")

        if expresion is None:
            return None

        return NodoRed(inicio.linea, inicio.columna, nombre.lexema, expresion)

    # Subcircuito -> KW_SUBCIRCUITO IDENTIFICADOR Bloque
    def subcircuito(self) -> NodoSubcircuito:
        inicio = self.consumir("KW_SUBCIRCUITO", "ES18")
        nombre = self.consumir("IDENTIFICADOR", "ES06")
        sentencias = self.bloque()

        return NodoSubcircuito(
            inicio.linea, inicio.columna, nombre.lexema, sentencias
        )

    # Expresion -> Paralelo SerieAux
    def expresion(self) -> ExpresionAST | None:
        izquierda = self.paralelo()
        resultado = self.serie_aux(izquierda)
        self.comprobar_error_lexico()

        # Conservar el diagnostico de delimitadores faltantes.
        if self.actual().tipo not in FIN_EXPRESION + LIMITE_SENTENCIA:
            raise ErrorSintactico(
                "ES17", self.actual(),
                ("OP_SERIE", "OP_PARALELO") + FIN_EXPRESION
            )

        return resultado

    # SerieAux -> OP_SERIE Paralelo SerieAux | epsilon
    def serie_aux(self, izquierda: ExpresionAST | None) -> ExpresionAST | None:
        while self.actual().tipo == "OP_SERIE":
            operador = self.consumir("OP_SERIE", "ES18")
            derecha = self.paralelo()

            # Acumular hacia la izquierda. Si falta un factor,
            # continuar el reconocimiento sin construir un nodo incompleto.
            if izquierda is not None and derecha is not None:
                izquierda = NodoOperacionBinaria(
                    operador.linea, operador.columna,
                    "+", izquierda, derecha
                )
            else:
                izquierda = None

        return izquierda

    # Paralelo -> Factor ParaleloAux
    def paralelo(self) -> ExpresionAST | None:
        izquierda = self.factor()
        return self.paralelo_aux(izquierda)

    # ParaleloAux -> OP_PARALELO Factor ParaleloAux | epsilon
    def paralelo_aux(self, izquierda: ExpresionAST | None) -> ExpresionAST | None:
        while self.actual().tipo == "OP_PARALELO":
            operador = self.consumir("OP_PARALELO", "ES18")
            derecha = self.factor()

            if izquierda is not None and derecha is not None:
                izquierda = NodoOperacionBinaria(
                    operador.linea, operador.columna,
                    "||", izquierda, derecha
                )
            else:
                izquierda = None

        return izquierda

    # Factor -> IDENTIFICADOR | PAR_ABRE Expresion PAR_CIERRA
    def factor(self) -> ExpresionAST | None:
        # En una expresion, E02 ocupa el lugar de un factor identificador.
        # No construir un nodo valido a partir de ese nombre danado.
        if self.identificador_lexicamente_invalido():
            self.consumir("IDENTIFICADOR", "ES18")
            return None

        self.comprobar_error_lexico()
        tipo = self.actual().tipo

        if tipo == "IDENTIFICADOR":
            token = self.consumir("IDENTIFICADOR", "ES18")
            return NodoIdentificador(token.linea, token.columna, token.lexema)

        elif tipo == "PAR_ABRE":
            self.consumir("PAR_ABRE", "ES18")
            resultado = self.expresion()

            # Conservar la recuperacion y la ubicacion de insercion de ES16.
            if self.actual().tipo in ("PUNTO_COMA",) + LIMITE_SENTENCIA:
                self.errores.append(self.error_delimitador_faltante(
                    "ES16", "PAR_CIERRA"
                ))
                return None

            self.consumir("PAR_CIERRA", "ES16")
            return resultado

        else:
            error = ErrorSintactico("ES15", self.actual(), INICIO_FACTOR)

            # Recuperacion local: no crear nodos ficticios.
            if tipo in ("OP_SERIE", "OP_PARALELO") + FIN_EXPRESION:
                self.errores.append(error)
                return None

            raise error


def analizar_con_ast(
    tokens: list[Token]
) -> tuple[NodoPrograma | None, list[ErrorSintactico]]:
    """Ejecutar el parser una sola vez y devolver el AST y los errores."""
    parser = Parser(tokens)
    ast = None

    try:
        ast = parser.programa()
    except ErrorSintactico as error:
        # Errores fatales de la cabecera o despues del bloque principal.
        parser.errores.append(error)

    # No publicar un AST si hubo errores de cualquiera de las dos fases.
    if parser.errores or parser.hay_errores_lexicos:
        ast = None

    return ast, parser.errores


def analizar_sintaxis(tokens: list[Token]) -> list[ErrorSintactico]:
    """Conservar la interfaz anterior: devolver solamente errores."""
    _, errores = analizar_con_ast(tokens)
    return errores
