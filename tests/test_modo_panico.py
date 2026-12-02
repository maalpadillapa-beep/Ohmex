import unittest

from ohmex.lexer import analizar
from ohmex.parser import Parser, analizar_sintaxis


class TestModoPanico(unittest.TestCase):

    def comprobar(self, codigo, esperados):
        errores = analizar_sintaxis(analizar(codigo))
        self.assertEqual([e.codigo for e in errores], esperados)
        return errores

    def test_ejemplo_documento(self):
        codigo = ('circuito "Prueba" {\n'
                  '    resistencia R1 = 100ohm\n'
                  '    conectar V1. -> R1.a;\n'
                  '    medir R1.a;\n'
                  '}')
        errores = self.comprobar(codigo, ['ES09', 'ES13'])
        self.assertEqual([(e.linea, e.columna) for e in errores],
                         [(2, 28), (3, 18)])
        self.assertEqual([e.encontrado for e in errores],
                         ['KW_CONECTAR', 'OP_CONECTA'])

    def test_conservar_inicio_siguiente_sentencia(self):
        self.comprobar('circuito "X" { resistencia R1 = 100ohm '
                       'medir R1.; }', ['ES09', 'ES13'])

    def test_descartar_hasta_punto_coma(self):
        self.comprobar('circuito "X" { conectar V1. -> R1.a; '
                       'medir .a; }', ['ES13', 'ES11'])

    def test_conservar_llave_cierre(self):
        self.comprobar('circuito "X" { medir R1.a }', ['ES09'])

    def test_recuperacion_en_subcircuitos(self):
        self.comprobar('circuito "X" { subcircuito F { medir R1.; } '
                       'medir .a; }', ['ES13', 'ES11'])

    def test_bloque_danado_con_llaves_anidadas(self):
        self.comprobar('circuito "X" { subcircuito { '
                       'subcircuito Interno { medir R1.a; } '
                       'medir R2.a; } medir .b; }', ['ES06', 'ES11'])

    def test_cierres_faltantes_en_eof(self):
        errores = self.comprobar('circuito "X" { subcircuito F { '
                                 'medir R1.a;', ['ES04', 'ES04'])
        self.assertTrue(all(e.encontrado == 'EOF' for e in errores))

    def test_error_antes_de_eof(self):
        self.comprobar('circuito "X" { medir R1.', ['ES13', 'ES04'])

    def test_recuperacion_local_factor(self):
        self.comprobar('circuito "X" { red Rc = R1 + || R2; '
                       'medir R1.; }', ['ES15', 'ES13'])
        self.comprobar('circuito "X" { red Rc = (R1 + ); '
                       'medir R1.a; }', ['ES15'])

    def test_recuperacion_parentesis_faltante(self):
        self.comprobar('circuito "X" { red Rc = (R1 + R2; '
                       'medir .a; }', ['ES16', 'ES11'])

    def test_cabecera_incorrecta(self):
        self.comprobar('circuito {}', ['ES02'])

    def test_reconocer_medicion_y_llegar_a_eof(self):
        # Registrar las llamadas reales a medicion(), no solo
        # comprobar que el resultado contenga los errores.
        class ParserPrueba(Parser):
            def __init__(self, tokens):
                super().__init__(tokens)
                self.mediciones = 0

            def medicion(self):
                super().medicion()
                self.mediciones += 1

        tokens = analizar('circuito "X" { R1; medir R1.a; }')
        parser = ParserPrueba(tokens)
        parser.programa()
        self.assertEqual([e.codigo for e in parser.errores], ['ES05'])
        self.assertEqual(parser.mediciones, 1)
        self.assertEqual(parser.posicion, len(tokens))


if __name__ == '__main__':
    unittest.main()
