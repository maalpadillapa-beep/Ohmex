import unittest

from ohmex.lexer import analizar
from ohmex.parser import Parser, analizar_sintaxis
from ohmex.errores_sintacticos import ErrorSintactico
from ohmex.nodos_ast import (
    NodoPrograma, NodoDeclaracion, NodoLiteral, NodoRed, NodoTerminal,
    NodoConexion, NodoMedicion, NodoSubcircuito, NodoIdentificador,
    NodoOperacionBinaria,
)


class TestASTProgramas(unittest.TestCase):
    def construir(self, codigo):
        tokens = analizar(codigo)
        parser = Parser(tokens)
        arbol = parser.programa()
        self.assertEqual(parser.errores, [])
        self.assertEqual(parser.posicion, len(tokens))
        self.assertIsInstance(arbol, NodoPrograma)
        return arbol

    def bloque(self, sentencias):
        return self.construir('circuito "X" {\n' + sentencias + '\n}')

    def test_programa_vacio(self):
        self.assertEqual(self.construir('circuito "Filtro RC" {}'),
                         NodoPrograma(1, 1, 'Filtro RC', ()))

    def test_declaraciones(self):
        arbol = self.bloque('fuente V1 = 9V;\nresistencia R1 = 4.7kohm;\n'
                           'capacitor C1 = 100nF;\ninductor L1 = 10mH;')
        self.assertTrue(all(isinstance(n, NodoDeclaracion) for n in arbol.sentencias))
        self.assertEqual([(n.tipo_componente, n.nombre, n.literal.lexema)
                          for n in arbol.sentencias],
                         [('fuente', 'V1', '9V'), ('resistencia', 'R1', '4.7kohm'),
                          ('capacitor', 'C1', '100nF'), ('inductor', 'L1', '10mH')])

    def test_ubicacion_declaracion_y_literal(self):
        arbol = self.bloque('    resistencia R1 = 100ohm;')
        self.assertEqual(arbol.sentencias[0], NodoDeclaracion(
            2, 5, 'resistencia', 'R1', NodoLiteral(2, 22, '100ohm')))

    def test_red_y_precedencia(self):
        red = self.bloque('red Rc = R1 + R2 || R3;').sentencias[0]
        self.assertIsInstance(red, NodoRed)
        self.assertEqual(red.nombre, 'Rc')
        self.assertEqual(red.expresion, NodoOperacionBinaria(
            2, 13, '+', NodoIdentificador(2, 10, 'R1'),
            NodoOperacionBinaria(2, 18, '||', NodoIdentificador(2, 15, 'R2'),
                                NodoIdentificador(2, 21, 'R3'))))

    def test_conexion(self):
        conexion = self.bloque('conectar V1.positivo -> R1.a;').sentencias[0]
        self.assertEqual(conexion, NodoConexion(2, 1,
                         NodoTerminal(2, 10, 'V1', 'positivo'),
                         NodoTerminal(2, 25, 'R1', 'a')))

    def test_medicion(self):
        self.assertEqual(self.bloque('medir R1.a;').sentencias[0],
                         NodoMedicion(2, 1, NodoTerminal(2, 7, 'R1', 'a')))

    def test_subcircuitos_anidados(self):
        arbol = self.bloque('subcircuito Filtro {\n'
                           '    subcircuito Entrada {}\n'
                           '    medir R1.a;\n}\nmedir R2.b;')
        filtro, medicion = arbol.sentencias
        self.assertIsInstance(filtro, NodoSubcircuito)
        self.assertEqual(filtro.nombre, 'Filtro')
        self.assertEqual(filtro.sentencias[0], NodoSubcircuito(3, 5, 'Entrada', ()))
        self.assertEqual(filtro.sentencias[1].terminal.componente, 'R1')
        self.assertEqual(medicion.terminal.componente, 'R2')

    def test_orden_de_sentencias(self):
        arbol = self.bloque('fuente V1 = 9V;\nred Rc = R1;\n'
                           'conectar V1.a -> R1.b;\nmedir R1.a;\nsubcircuito F {}')
        self.assertIsInstance(arbol.sentencias, tuple)
        self.assertEqual([n.tipo for n in arbol.sentencias],
                         ['Declaracion', 'Red', 'Conexion', 'Medicion', 'Subcircuito'])

    def test_sin_validacion_semantica(self):
        arbol = self.bloque('red Rc = NoDeclarado;\nmedir X.cualquiera;')
        self.assertEqual(arbol.sentencias[0].expresion.nombre, 'NoDeclarado')
        self.assertEqual(arbol.sentencias[1].terminal.nombre, 'cualquiera')

    def test_error_sintactico_no_publica_ast(self):
        codigo = 'circuito "X" { red Rc = R1 + ; medir R1.; medir R2.a; }'
        tokens = analizar(codigo)
        parser = Parser(tokens)
        self.assertIsNone(parser.programa())
        self.assertEqual([e.codigo for e in parser.errores], ['ES15', 'ES13'])
        self.assertEqual(parser.posicion, len(tokens))

    def test_error_lexico_no_publica_ast(self):
        for codigo in ('circuito "X" { fuente V1 = @; medir R1.a; }',
                       'circuito @ { medir R1.a; }', 'circuito "X" {} @'):
            with self.subTest(codigo=codigo):
                tokens = analizar(codigo)
                parser = Parser(tokens)
                self.assertIsNone(parser.programa())
                self.assertEqual(parser.errores, [])
                self.assertEqual(parser.posicion, len(tokens))

    def test_api_anterior_y_error_fatal(self):
        self.assertEqual(analizar_sintaxis(analizar('circuito "X" {}')), [])
        self.assertEqual([e.codigo for e in analizar_sintaxis(analizar('circuito {}'))], ['ES02'])
        with self.assertRaises(ErrorSintactico):
            Parser(analizar('circuito {}')).programa()


if __name__ == '__main__':
    unittest.main()
