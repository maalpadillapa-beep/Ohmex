import unittest

from ohmex.lexer import analizar
from ohmex.parser import analizar_sintaxis


class TestSintaxisBasica(unittest.TestCase):
    def comprobar_error(self, codigo, esperado):
        errores = analizar_sintaxis(analizar(codigo))
        self.assertEqual(len(errores), 1)
        self.assertEqual(errores[0].codigo, esperado)
        return errores[0]

    def test_bloque_vacio(self):
        self.assertEqual(analizar_sintaxis(analizar('circuito "X" {}')), [])

    def test_declaraciones(self):
        codigo = '''circuito "X" {
            fuente V1 = 9V;
            resistencia R1 = 4.7kohm;
            capacitor C1 = 100nF;
            inductor L1 = 10mH;
        }'''
        self.assertEqual(analizar_sintaxis(analizar(codigo)), [])

    def test_errores_programa(self):
        casos = [
            ('medir R1.a;', 'ES01'),
            ('circuito {}', 'ES02'),
            ('circuito "X"', 'ES03'),
            ('circuito "X" {', 'ES04'),
            ('circuito "X" {} medir R1.a;', 'ES10')
        ]
        for codigo, esperado in casos:
            with self.subTest(codigo=codigo):
                self.comprobar_error(codigo, esperado)

    def test_errores_declaracion(self):
        casos = [
            ('R1;', 'ES05'),
            ('resistencia = 100ohm;', 'ES06'),
            ('fuente V1 9V;', 'ES07'),
            ('capacitor C1 = ;', 'ES08'),
            ('resistencia R1 = 100ohm', 'ES09')
        ]
        for sentencia, esperado in casos:
            with self.subTest(sentencia=sentencia):
                codigo = 'circuito "X" {' + sentencia + '}'
                self.comprobar_error(codigo, esperado)

    def test_posicion_del_error(self):
        error = self.comprobar_error('circuito "X" {\n    resistencia R1 = 100ohm\n}', 'ES09')
        self.assertEqual((error.linea, error.columna), (2, 28))
        self.assertEqual(error.encontrado, 'LLAVE_CIERRA')
        self.assertEqual(error.esperados, ('PUNTO_COMA',))

    def test_error_lexico(self):
        tokens = analizar('circuito "X" { @ }')
        self.assertEqual(sum(t.tipo == "ERROR_LEXICO" for t in tokens), 1)
        self.assertEqual(analizar_sintaxis(tokens), [])

    def test_todas_las_sentencias(self):
        codigo = '''circuito "X" {
            resistencia R1 = 100ohm;
            red Rc = R1;
            conectar V1.a -> R1.b;
            medir R1.a;
            subcircuito Filtro {}
        }'''
        self.assertEqual(analizar_sintaxis(analizar(codigo)), [])

    def test_sin_eof(self):
        with self.assertRaises(ValueError):
            analizar_sintaxis(analizar('circuito "X" {}')[:-1])


if __name__ == '__main__':
    unittest.main()
