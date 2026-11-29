import unittest
from ohmex.lexer import analizar
from ohmex.parser import analizar_sintaxis


class TestUbicacionErrores(unittest.TestCase):
    def comprobar_insercion(self, sentencia, codigo, siguiente='    medir R1.a;'):
        fuente = 'circuito "X" {\n' + sentencia + '\n' + siguiente + '\n}'
        error, = analizar_sintaxis(analizar(fuente))
        self.assertEqual(error.codigo, codigo)
        self.assertTrue(error.es_insercion)
        self.assertEqual((error.linea, error.columna), (2, len(sentencia.rstrip()) + 1))
        return error

    def test_punto_coma_en_cuatro_sentencias(self):
        for sentencia in ('    resistencia R1 = 100ohm', '    medir R1.a',
                          '    conectar V1.a -> R1.b', '    red Rc = R1 || R2'):
            with self.subTest(sentencia=sentencia):
                error = self.comprobar_insercion(sentencia, 'ES09')
                self.assertEqual((error.linea_encontrado, error.columna_encontrado), (3, 5))
                self.assertEqual(error.encontrado, 'KW_MEDIR')

    def test_punto_coma_antes_de_comentario(self):
        sentencia = '    resistencia R1 = 100ohm'
        fuente = 'circuito "X" {\n' + sentencia + ' // comentario\n    medir R1.a;\n}'
        error, = analizar_sintaxis(analizar(fuente))
        self.assertEqual((error.linea, error.columna), (2, len(sentencia) + 1))
        self.assertEqual(error.codigo, 'ES09')

    def test_parentesis_faltante(self):
        sentencia = '    red Rc = (R1 + R2'
        fuente = 'circuito "X" {\n' + sentencia + ';\n}'
        error, = analizar_sintaxis(analizar(fuente))
        self.assertEqual(error.codigo, 'ES16')
        self.assertTrue(error.es_insercion)
        self.assertEqual((error.linea, error.columna), (2, len(sentencia) + 1))
        self.assertEqual(error.encontrado, 'PUNTO_COMA')

    def test_punto_coma_antes_de_eof(self):
        sentencia = '    medir R1.a'
        errores = analizar_sintaxis(analizar('circuito "X" {\n' + sentencia + '\n\n'))
        self.assertEqual([e.codigo for e in errores], ['ES09', 'ES04'])
        self.assertEqual((errores[0].linea, errores[0].columna), (2, len(sentencia) + 1))
        self.assertEqual(errores[0].encontrado, 'EOF')
        self.assertFalse(errores[1].es_insercion)

    def test_token_incorrecto_conserva_ubicacion(self):
        error, = analizar_sintaxis(analizar('circuito "X" {\n    medir R1.;\n}'))
        self.assertEqual(error.codigo, 'ES13')
        self.assertFalse(error.es_insercion)
        self.assertEqual((error.linea, error.columna), (2, 14))
        self.assertEqual(error.lexema, ';')


if __name__ == '__main__':
    unittest.main()
