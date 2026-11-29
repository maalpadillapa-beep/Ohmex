import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from ohmex.lexer import analizar
from ohmex.parser import Parser, analizar_sintaxis
from ohmex.__main__ import main


class TestErroresMixtos(unittest.TestCase):

    def comprobar(self, codigo, cantidad_lexicos, codigos_sintacticos):
        tokens = analizar(codigo)
        lexicos = [t for t in tokens if t.tipo == "ERROR_LEXICO"]
        self.assertEqual(len(lexicos), cantidad_lexicos)
        errores = analizar_sintaxis(tokens)
        self.assertEqual([e.codigo for e in errores], codigos_sintacticos)
        return errores

    def test_ejemplo_mixto(self):
        codigo = ('circuito "Prueba" {\n'
                  '    resistencia R1 = @;\n'
                  '    capacitor C1 = 100nF\n'
                  '    medir R1.a;\n}')
        errores = self.comprobar(codigo, 1, ["ES09"])
        self.assertEqual((errores[0].linea, errores[0].columna), (3, 25))
        self.assertEqual(errores[0].encontrado, "KW_MEDIR")

    def test_literal_invalido_sin_duplicar(self):
        self.comprobar('circuito "X" { fuente V1 = 12W; }', 1, [])

    def test_identificador_invalido_sin_duplicar(self):
        self.comprobar('circuito "X" { resistencia _R1 = 100ohm; }', 1, [])

    def test_error_lexico_en_expresion(self):
        for expresion in ('R1 | R2', 'R1 + @', '(R1 @ R2)'):
            with self.subTest(expresion=expresion):
                self.comprobar('circuito "X" { red Rc = ' + expresion
                               + '; medir R1.; }', 1, ["ES13"])

    def test_error_lexico_en_terminal(self):
        self.comprobar('circuito "X" { conectar V1._a -> R1.b; '
                       'medir .a; }', 1, ["ES11"])

    def test_sintactico_antes_y_despues_de_lexico(self):
        self.comprobar('circuito "X" { medir R1.; fuente V1 = @; '
                       'red Rc = ; }', 1, ["ES13", "ES15"])

    def test_varios_errores_lexicos_consecutivos(self):
        self.comprobar('circuito "X" { @ @ medir R1.; }', 2, ["ES13"])

    def test_recuperacion_en_subcircuito(self):
        self.comprobar('circuito "X" { subcircuito F { fuente V1 = @; '
                       'medir R1.; } medir .a; }', 1, ["ES13", "ES11"])

    def test_subcircuito_con_identificador_lexicamente_invalido(self):
        self.comprobar('circuito "X" { subcircuito _F { subcircuito G {} '
                       'medir R1.a; } medir .a; }', 1, ["ES11"])

    def test_cabecera_con_error_lexico(self):
        self.comprobar('circuito @ { medir R1.; }', 1, ["ES13"])
        self.comprobar('@ circuito "X" { medir R1.; }', 1, ["ES13"])

    def test_comentario_sin_cerrar(self):
        self.comprobar('circuito "X" { medir R1.; /* }', 1, ["ES13"])

    def test_error_lexico_y_cierre_faltante(self):
        self.comprobar('circuito "X" { fuente V1 = @;', 1, ["ES04"])

    def test_error_lexico_despues_del_bloque(self):
        self.comprobar('circuito "X" {} @', 1, [])
        self.comprobar('circuito "X" {} @ medir R1.a;', 1, ["ES10"])

    def test_reconoce_medicion_y_consumo_eof(self):
        class ParserPrueba(Parser):
            def __init__(self, tokens):
                super().__init__(tokens)
                self.mediciones = 0

            def medicion(self):
                super().medicion()
                self.mediciones += 1

        tokens = analizar('circuito "X" { fuente V1 = @; medir R1.a; }')
        parser = ParserPrueba(tokens)
        parser.programa()
        self.assertEqual(parser.mediciones, 1)
        self.assertEqual(parser.errores, [])
        self.assertEqual(parser.posicion, len(tokens))

    def test_consola_reporte_mixto(self):
        with TemporaryDirectory() as carpeta:
            ruta = Path(carpeta) / 'mixto.ohmex'
            ruta.write_text('circuito "X" { fuente V1 = @; medir R1.; }',
                            encoding='utf-8')
            salida = StringIO()
            with patch('sys.argv', ['ohmex', str(ruta)]), redirect_stdout(salida):
                self.assertEqual(main(), 1)
            texto = salida.getvalue()
            self.assertIn('Errores lexicos encontrados: 1', texto)
            self.assertIn('Errores sintacticos encontrados: 1', texto)
            self.assertIn('ES13', texto)
            self.assertIn('Analisis finalizado con errores lexicos y sintacticos.', texto)

    def test_solo_lexico_con_error_mixto(self):
        with TemporaryDirectory() as carpeta:
            ruta = Path(carpeta) / 'mixto.ohmex'
            ruta.write_text('circuito "X" { fuente V1 = @; medir R1.; }',
                            encoding='utf-8')
            salida = StringIO()
            with patch('sys.argv', ['ohmex', str(ruta), '--solo-lexico']), \
                 patch('ohmex.__main__.analizar_sintaxis') as parser, \
                 redirect_stdout(salida):
                self.assertEqual(main(), 1)
                parser.assert_not_called()
            self.assertIn('modo solo lexico', salida.getvalue())


if __name__ == '__main__':
    unittest.main()
