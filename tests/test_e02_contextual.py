import unittest

from ohmex.lexer import analizar
from ohmex.analisis import analizar_programa


class TestE02Contextual(unittest.TestCase):

    def errores(self, codigo):
        return [(t.valor[0], t.lexema) for t in analizar(codigo)
                if t.tipo == 'ERROR_LEXICO']

    def test_declaraciones(self):
        for palabra in ('fuente', 'resistencia', 'capacitor', 'inductor'):
            for nombre in ('2R1', '2sensor', '2resistencia', '12W', '10xF', '2_R1'):
                with self.subTest(palabra=palabra, nombre=nombre):
                    self.assertEqual(self.errores(f'{palabra} {nombre} = 5V;'),
                                     [('E02', nombre)])

    def test_nombres_red_y_subcircuito(self):
        self.assertEqual(self.errores('red 2Rc = R1; subcircuito 2Filtro {}'),
                         [('E02', '2Rc'), ('E02', '2Filtro')])

    def test_terminales(self):
        self.assertEqual(self.errores('conectar 2R1.a -> 3R2.4salida; medir R1.2entrada;'),
                         [('E02', '2R1'), ('E02', '3R2'), ('E02', '4salida'), ('E02', '2entrada')])

    def test_expresiones(self):
        self.assertEqual(self.errores('red Rc = 2R1 + (3R2 || 4R3);'),
                         [('E02', '2R1'), ('E02', '3R2'), ('E02', '4R3')])

    def test_unidades_y_prefijos(self):
        self.assertEqual(self.errores('fuente V1 = 12W; capacitor C1 = 10xF; resistencia R1 = 2R1;'),
                         [('E06', '12W'), ('E07', '10xF'), ('E06', '2R1')])

    def test_literales_validos_conservan_tipo(self):
        for codigo in ('fuente V1 = 10V;', 'red Rc = 100ohm;', 'resistencia 10V = 1ohm;'):
            with self.subTest(codigo=codigo):
                self.assertFalse(self.errores(codigo))
                self.assertIn('LITERAL', [t.tipo for t in analizar(codigo)])

    def test_errores_decimales_y_sin_unidad(self):
        self.assertEqual(self.errores('resistencia R1 = 1.2.3V; fuente V1 = 10; capacitor C1 = 2,5F;'),
                         [('E05', '1.2.3V'), ('E03', '10'), ('E13', '2,5F')])

    def test_lexemas_aislados(self):
        self.assertEqual(self.errores('2R1 12W 10xF _R1'),
                         [('E06', '2R1'), ('E06', '12W'), ('E07', '10xF'), ('E02', '_R1')])

    def test_posicion_y_comentarios(self):
        tokens = analizar('resistencia /* comentario */\r\n    2R1 = 100ohm;')
        error = next(t for t in tokens if t.tipo == 'ERROR_LEXICO')
        self.assertEqual((error.valor[0], error.lexema, error.linea, error.columna),
                         ('E02', '2R1', 2, 5))
        self.assertEqual(tokens[-1].tipo, 'EOF')

    def test_recuperacion_mixta(self):
        resultado = analizar_programa('circuito "Prueba" {\n    resistencia 2R1 = 100ohm;\n    fuente V1 = 12W;\n    capacitor C1 = 100nF\n    medir C1.a;\n}')
        self.assertEqual([t.valor[0] for t in resultado.errores_lexicos], ['E02', 'E06'])
        self.assertEqual([e.codigo for e in resultado.errores_sintacticos], ['ES09'])
        self.assertEqual(resultado.errores_sintacticos[0].linea, 4)
        self.assertIsNone(resultado.ast)


if __name__ == '__main__':
    unittest.main()
