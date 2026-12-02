from dataclasses import dataclass
from typing import ClassVar, Literal


# Nodo base: ubicacion del elemento en el codigo fuente.
@dataclass(frozen=True)
class Nodo:
    linea: int
    columna: int
    tipo: ClassVar[str] = "Nodo"


# Elementos que aparecen dentro de las expresiones.
@dataclass(frozen=True)
class NodoIdentificador(Nodo):
    tipo: ClassVar[str] = "Identificador"
    nombre: str


@dataclass(frozen=True)
class NodoLiteral(Nodo):
    tipo: ClassVar[str] = "Literal"
    lexema: str


@dataclass(frozen=True)
class NodoOperacionBinaria(Nodo):
    tipo: ClassVar[str] = "OperacionBinaria"
    operador: Literal["+", "||"]
    izquierda: "ExpresionAST"
    derecha: "ExpresionAST"


ExpresionAST = NodoIdentificador | NodoOperacionBinaria


# Referencia a una terminal, utilizada en conexiones y mediciones.
@dataclass(frozen=True)
class NodoTerminal(Nodo):
    tipo: ClassVar[str] = "Terminal"
    componente: str
    nombre: str


# Instrucciones del lenguaje.
@dataclass(frozen=True)
class NodoDeclaracion(Nodo):
    tipo: ClassVar[str] = "Declaracion"
    tipo_componente: str
    nombre: str
    literal: NodoLiteral


@dataclass(frozen=True)
class NodoRed(Nodo):
    tipo: ClassVar[str] = "Red"
    nombre: str
    expresion: ExpresionAST


@dataclass(frozen=True)
class NodoConexion(Nodo):
    tipo: ClassVar[str] = "Conexion"
    origen: NodoTerminal
    destino: NodoTerminal


@dataclass(frozen=True)
class NodoMedicion(Nodo):
    tipo: ClassVar[str] = "Medicion"
    terminal: NodoTerminal


@dataclass(frozen=True)
class NodoSubcircuito(Nodo):
    tipo: ClassVar[str] = "Subcircuito"
    nombre: str
    sentencias: tuple["SentenciaAST", ...]


SentenciaAST = (
    NodoDeclaracion | NodoRed | NodoConexion | NodoMedicion | NodoSubcircuito
)


# Raiz del arbol.
@dataclass(frozen=True)
class NodoPrograma(Nodo):
    tipo: ClassVar[str] = "Programa"
    nombre: str
    sentencias: tuple[SentenciaAST, ...]
