import unittest

from ohmex.lexer import analizar
from ohmex.parser import Parser, InterrupcionLexica, analizar_sintaxis
from ohmex.errores_sintacticos import ErrorSintactico
from ohmex.nodos_ast import NodoIdentificador, NodoOperacionBinaria


def estructura(nodo):
    """Representacion sencilla para comparar la forma del arbol."""
    if isinstance(nodo, NodoIdentificador):
        return nodo.nombre
    if isinstance(nodo, NodoOperacionBinaria):
        return (nodo.operador, estructura(nodo.izquierda),
                estructura(nodo.derecha))
    raise AssertionError(f"Nodo inesperado: {nodo!r}")


class TestASTExpresiones(unittest.TestCase):
    def construir(self, texto):
        parser = Parser(analizar(texto + ';'))
        nodo = parser.expresion()
        self.assertEqual(parser.errores, [])
        self.assertEqual(parser.actual().tipo, 'PUNTO_COMA')
        return nodo

    def test_identificador(self):
        self.assertEqual(self.construir('R1'), NodoIdentificador(1, 1, 'R1'))

    def test_serie(self):
        self.assertEqual(estructura(self.construir('R1 + R2')), ('+', 'R1', 'R2'))

    def test_paralelo(self):
        self.assertEqual(estructura(self.construir('R1 || R2')), ('||', 'R1', 'R2'))

    def test_precedencia(self):
        casos = [
            ('R1 + R2 || R3', ('+', 'R1', ('||', 'R2', 'R3'))),
            ('R1 || R2 + R3', ('+', ('||', 'R1', 'R2'), 'R3')),
            ('R1 || R2 + R3 || R4', ('+', ('||', 'R1', 'R2'), ('||', 'R3', 'R4'))),
        ]
        for texto, esperado in casos:
            with self.subTest(texto=texto):
                self.assertEqual(estructura(self.construir(texto)), esperado)

    def test_asociatividad_serie(self):
        self.assertEqual(estructura(self.construir('R1 + R2 + R3 + R4')),
                         ('+', ('+', ('+', 'R1', 'R2'), 'R3'), 'R4'))

    def test_asociatividad_paralelo(self):
        self.assertEqual(estructura(self.construir('R1 || R2 || R3')),
                         ('||', ('||', 'R1', 'R2'), 'R3'))

    def test_parentesis(self):
        self.assertEqual(estructura(self.construir('(R1 + R2) || R3')),
                         ('||', ('+', 'R1', 'R2'), 'R3'))
        self.assertEqual(estructura(self.construir('R1 + (R2 + R3)')),
                         ('+', 'R1', ('+', 'R2', 'R3')))

    def test_parentesis_anidados(self):
        self.assertEqual(estructura(self.construir('R1 + (R2 || (R3 + R4))')),
                         ('+', 'R1', ('||', 'R2', ('+', 'R3', 'R4'))))
        self.assertEqual(estructura(self.construir('((R1))')), 'R1')

    def test_ubicacion(self):
        nodo = self.construir('R1 +\n R2 || R3')
        self.assertEqual((nodo.linea, nodo.columna), (1, 4))
        self.assertEqual((nodo.derecha.linea, nodo.derecha.columna), (2, 5))
        self.assertEqual((nodo.derecha.izquierda.linea, nodo.derecha.izquierda.columna), (2, 2))

    def test_factor_faltante_no_crea_arbol(self):
        for texto in ('R1 + ;', 'R1 + || R2;', '();', 'R1 || ;'):
            with self.subTest(texto=texto):
                parser = Parser(analizar(texto))
                self.assertIsNone(parser.expresion())
                self.assertEqual([e.codigo for e in parser.errores], ['ES15'])
                self.assertEqual(parser.actual().tipo, 'PUNTO_COMA')

    def test_parentesis_faltante_no_crea_arbol(self):
        parser = Parser(analizar('(R1 + R2;'))
        self.assertIsNone(parser.expresion())
        self.assertEqual([e.codigo for e in parser.errores], ['ES16'])
        self.assertEqual((parser.errores[0].linea, parser.errores[0].columna), (1, 9))
        self.assertEqual(parser.actual().tipo, 'PUNTO_COMA')

    def test_recuperacion_y_api_anterior(self):
        parser = Parser(analizar('R1 | R2;'))
        with self.assertRaises(InterrupcionLexica):
            parser.expresion()
        self.assertEqual(parser.errores, [])
        parser = Parser(analizar('R1 R2;'))
        with self.assertRaises(ErrorSintactico) as ctx:
            parser.expresion()
        self.assertEqual(ctx.exception.codigo, 'ES17')
        codigo = 'circuito "X" { red Rc = R1 + || R2; red Rb = R1 | R2; medir R1.; }'
        self.assertEqual([e.codigo for e in analizar_sintaxis(analizar(codigo))], ['ES15', 'ES13'])
        self.assertEqual(analizar_sintaxis(analizar('circuito "X" { red Rc = R1 + R2 || R3; }')), [])


if __name__ == '__main__':
    unittest.main()
