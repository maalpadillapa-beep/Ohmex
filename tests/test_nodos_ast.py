import unittest
from dataclasses import FrozenInstanceError

from ohmex.nodos_ast import (
    NodoPrograma, NodoDeclaracion, NodoLiteral, NodoRed,
    NodoIdentificador, NodoOperacionBinaria, NodoTerminal,
    NodoConexion, NodoMedicion, NodoSubcircuito,
)


class TestNodosAST(unittest.TestCase):
    def test_programa_vacio(self):
        programa = NodoPrograma(1, 1, "Prueba", ())
        self.assertEqual(programa.tipo, "Programa")
        self.assertEqual(programa.nombre, "Prueba")
        self.assertEqual(programa.sentencias, ())

    def test_declaracion_y_literal(self):
        literal = NodoLiteral(2, 22, "4.7kohm")
        declaracion = NodoDeclaracion(2, 5, "resistencia", "R1", literal)
        self.assertEqual(declaracion.tipo, "Declaracion")
        self.assertEqual(declaracion.tipo_componente, "resistencia")
        self.assertEqual(declaracion.nombre, "R1")
        self.assertEqual(declaracion.literal.lexema, "4.7kohm")

    def test_red_simple(self):
        identificador = NodoIdentificador(2, 14, "R1")
        red = NodoRed(2, 5, "Rc", identificador)
        self.assertEqual(red.expresion.nombre, "R1")
        self.assertEqual(red.expresion.tipo, "Identificador")

    def test_estructura_expresion_mixta(self):
        r1 = NodoIdentificador(1, 10, "R1")
        r2 = NodoIdentificador(1, 15, "R2")
        r3 = NodoIdentificador(1, 21, "R3")
        paralelo = NodoOperacionBinaria(1, 18, "||", r2, r3)
        serie = NodoOperacionBinaria(1, 13, "+", r1, paralelo)
        self.assertEqual(serie.operador, "+")
        self.assertEqual(serie.izquierda.nombre, "R1")
        self.assertEqual(serie.derecha.operador, "||")
        self.assertEqual(serie.derecha.izquierda.nombre, "R2")
        self.assertEqual(serie.derecha.derecha.nombre, "R3")

    def test_conexion_y_medicion(self):
        origen = NodoTerminal(2, 14, "V1", "positivo")
        destino = NodoTerminal(2, 29, "R1", "a")
        conexion = NodoConexion(2, 5, origen, destino)
        medicion = NodoMedicion(3, 5, NodoTerminal(3, 11, "R1", "a"))
        self.assertEqual(conexion.origen.componente, "V1")
        self.assertEqual(conexion.destino.nombre, "a")
        self.assertEqual(medicion.terminal.componente, "R1")

    def test_subcircuitos_anidados(self):
        interno = NodoSubcircuito(3, 9, "Entrada", ())
        externo = NodoSubcircuito(2, 5, "Filtro", (interno,))
        programa = NodoPrograma(1, 1, "Principal", (externo,))
        self.assertEqual(programa.sentencias[0].sentencias[0].nombre, "Entrada")
        self.assertEqual(interno.sentencias, ())

    def test_ubicacion_y_orden(self):
        primera = NodoMedicion(2, 5, NodoTerminal(2, 11, "A", "x"))
        segunda = NodoMedicion(3, 5, NodoTerminal(3, 11, "B", "y"))
        programa = NodoPrograma(1, 1, "X", (primera, segunda))
        self.assertEqual([(n.linea, n.columna) for n in programa.sentencias],
                         [(2, 5), (3, 5)])
        self.assertEqual(programa.sentencias, (primera, segunda))

    def test_nodos_inmutables(self):
        nodo = NodoIdentificador(1, 1, "R1")
        with self.assertRaises(FrozenInstanceError):
            nodo.nombre = "R2"


if __name__ == "__main__":
    unittest.main()
