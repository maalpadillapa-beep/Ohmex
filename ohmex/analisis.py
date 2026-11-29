from dataclasses import dataclass

from ohmex.tokens import Token
from ohmex.lexer import analizar
from ohmex.parser import analizar_con_ast
from ohmex.errores_sintacticos import ErrorSintactico
from ohmex.nodos_ast import NodoPrograma


# Resultado conjunto de las dos fases del analisis.
@dataclass(frozen=True)
class ResultadoAnalisis:
    tokens: tuple[Token, ...]
    errores_lexicos: tuple[Token, ...]
    errores_sintacticos: tuple[ErrorSintactico, ...]
    ast: NodoPrograma | None

    @property
    def valido(self) -> bool:
        return (self.ast is not None
                and not self.errores_lexicos
                and not self.errores_sintacticos)

    @property
    def total_errores(self) -> int:
        return len(self.errores_lexicos) + len(self.errores_sintacticos)


# Analizar el codigo fuente sin ejecutar dos veces ninguna fase.
def analizar_programa(codigo: str) -> ResultadoAnalisis:
    tokens = analizar(codigo)

    errores_lexicos = tuple(
        token for token in tokens if token.tipo == "ERROR_LEXICO"
    )

    ast, errores_sintacticos = analizar_con_ast(tokens)

    return ResultadoAnalisis(
        tokens=tuple(tokens),
        errores_lexicos=errores_lexicos,
        errores_sintacticos=tuple(errores_sintacticos),
        ast=ast
    )
