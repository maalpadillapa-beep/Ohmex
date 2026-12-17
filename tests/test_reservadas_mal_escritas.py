import unittest

from ohmex.analisis import analizar_programa
from ohmex.lexer import analizar


class TestReservadasMalEscritas(unittest.TestCase):
    def test_nueve_reservadas(self):
        casos = {
            'circiuto': 'circuito', 'subcirciuto': 'subcircuito',
            'fue': 'fuente', 'resiste': 'resistencia',
            'capasitor': 'capacitor', 'indutor': 'inductor',
            'rde': 'red', 'conetcar': 'conectar', 'medri': 'medir',
        }
        for incorrecta, correcta in casos.items():
            with self.subTest(incorrecta=incorrecta):
                error, eof = analizar(incorrecta)
                self.assertEqual((error.tipo, error.valor[0]), ('ERROR_LEXICO', 'E14'))
                self.assertIn(correcta, error.valor[2])
                self.assertEqual(eof.tipo, 'EOF')

    def test_doble_diagnostico_y_recuperacion(self):
        r = analizar_programa('circuito "X" {\n  resiste R1 = 100ohm;\n  fue V1 = 5V;\n  medir R1.a;\n}')
        self.assertEqual([(t.valor[0], t.linea, t.columna) for t in r.errores_lexicos],
                         [('E14', 2, 3), ('E14', 3, 3)])
        self.assertEqual([(e.codigo, e.linea, e.columna) for e in r.errores_sintacticos],
                         [('ES05', 2, 3), ('ES05', 3, 3)])
        self.assertIn('KW_MEDIR', [t.tipo for t in r.tokens])
        self.assertIsNone(r.ast)

    def test_cabecera_y_bloque(self):
        r = analizar_programa('Circiuto "X" { subcircuito F { resiste R1 = 1ohm; } }')
        self.assertEqual([t.valor[0] for t in r.errores_lexicos], ['E14', 'E14'])
        self.assertEqual([e.codigo for e in r.errores_sintacticos], ['ES01', 'ES05'])

    def test_identificadores_parecidos_validos(self):
        r = analizar_programa('circuito "resiste" { resistencia resiste = 100ohm; '
                             'fuente fue = 5V; red Rc = resiste + fue; '
                             'medir resiste.fue; subcircuito circiuto {} }')
        self.assertTrue(r.valido)
        self.assertIn('resiste', [t.lexema for t in r.tokens if t.tipo == 'IDENTIFICADOR'])

    def test_comentarios_y_cadenas(self):
        r = analizar_programa('/* circiuto */ circuito "fue" { // resiste\n medir R1.a; }')
        self.assertTrue(r.valido)

    def test_identificador_no_parecido(self):
        r = analizar_programa('circuito "X" { desconocida R1 = 1ohm; }')
        self.assertFalse(r.errores_lexicos)
        self.assertEqual([e.codigo for e in r.errores_sintacticos], ['ES05'])

    def test_otros_errores_sin_duplicar(self):
        r = analizar_programa('circuito "X" { fuente V1 = 12W; }')
        self.assertEqual([t.valor[0] for t in r.errores_lexicos], ['E06'])
        self.assertFalse(r.errores_sintacticos)

    def test_mayusculas(self):
        r = analizar_programa('CIRCUITO "X" { RESISTENCIA R1 = 1ohm; }')
        self.assertEqual([t.valor[0] for t in r.errores_lexicos], ['E14', 'E14'])
        self.assertEqual([e.codigo for e in r.errores_sintacticos], ['ES01', 'ES05'])


if __name__ == '__main__':
    unittest.main()
