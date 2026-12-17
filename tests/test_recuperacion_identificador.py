import unittest

from ohmex.analisis import analizar_programa


class TestRecuperacionIdentificador(unittest.TestCase):
    def comprobar(self, codigo, lexicos, sintacticos):
        r = analizar_programa(codigo)
        self.assertEqual([t.valor[0] for t in r.errores_lexicos], lexicos)
        self.assertEqual([e.codigo for e in r.errores_sintacticos], sintacticos)
        self.assertIsNone(r.ast)
        self.assertFalse(r.valido)
        return r

    def test_tres_errores_mas_punto_coma(self):
        r = self.comprobar('circuit "X" {\n    fuente 2V1 = 5V\n'
                           '    resistencia R1 = 1kohm;\n}',
                           ['E14', 'E02'], ['ES01', 'ES09'])
        e = r.errores_sintacticos[-1]
        self.assertEqual((e.linea, e.columna), (2, 20))
        self.assertEqual(e.encontrado, 'KW_RESISTENCIA')

    def test_identificador_invalido_con_punto_coma(self):
        self.comprobar('circuito "X" { resistencia 2R1 = 100ohm; }',
                       ['E02'], [])

    def test_punto_coma_en_siguiente_sentencia(self):
        self.comprobar('circuito "X" { resistencia 2R1 = 100ohm; '
                       'capacitor C1 = 100nF }', ['E02'], ['ES09'])

    def test_asignacion_faltante(self):
        self.comprobar('circuito "X" { fuente _V1 5V; medir R1.; }',
                       ['E02'], ['ES07', 'ES13'])

    def test_medicion_y_conexion(self):
        self.comprobar('circuito "X" { medir 2R1.a '
                       'conectar V1.a -> 3R2.b }', ['E02', 'E02'],
                       ['ES09', 'ES09'])

    def test_factor_invalido_y_punto_coma(self):
        self.comprobar('circuito "X" { red Rc = R1 + 2R2 }',
                       ['E02'], ['ES09'])

    def test_subcircuito_invalido_con_error_interno(self):
        self.comprobar('circuito "X" { subcircuito 2Filtro { medir R1.a } '
                       'medir .a; }', ['E02'], ['ES09', 'ES11'])

    def test_no_reclasificar_token(self):
        r = self.comprobar('circuito "X" { resistencia 2R1 = 100ohm }',
                           ['E02'], ['ES09'])
        self.assertEqual(r.errores_lexicos[0].tipo, 'ERROR_LEXICO')
        self.assertEqual(r.errores_lexicos[0].lexema, '2R1')


if __name__ == '__main__':
    unittest.main()
