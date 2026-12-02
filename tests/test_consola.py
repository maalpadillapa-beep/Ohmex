import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from contextlib import redirect_stdout
from io import StringIO

from ohmex.__main__ import main


class TestConsola(unittest.TestCase):

    def setUp(self):
        self.temporal = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporal.cleanup)
        self.carpeta = Path(self.temporal.name)

    # Ejecutar Ohmex como modulo, igual que desde la terminal
    def ejecutar(self, *argumentos):
        entorno = os.environ.copy()
        entorno['PYTHONIOENCODING'] = 'utf-8'
        return subprocess.run(
            [sys.executable, '-m', 'ohmex', *map(str, argumentos)],
            cwd=Path(__file__).resolve().parents[1],
            capture_output=True,
            encoding='utf-8',
            env=entorno,
            timeout=10
        )

    def crear_archivo(self, codigo, nombre='prueba.ohmex', encoding='utf-8'):
        ruta = self.carpeta / nombre
        ruta.write_text(codigo, encoding=encoding)
        return ruta

    def test_programa_valido(self):
        ruta = self.crear_archivo('circuito "X" { red Rc = R1 + R2; }')
        resultado = self.ejecutar(ruta)
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        self.assertIn('TABLA DE TOKENS', resultado.stdout)
        self.assertIn('TABLA DE ERRORES LEXICOS', resultado.stdout)
        self.assertIn('TABLA DE ERRORES SINTACTICOS', resultado.stdout)
        self.assertIn('Errores lexicos encontrados: 0', resultado.stdout)
        self.assertIn('Errores sintacticos encontrados: 0', resultado.stdout)
        self.assertIn('Analisis lexico y sintactico correcto.', resultado.stdout)

    def test_varios_errores_sintacticos(self):
        ruta = self.crear_archivo('''circuito "Prueba" {
    resistencia R1 = 100ohm
    conectar V1. -> R1.a;
    medir R1.a;
}''')
        resultado = self.ejecutar(ruta)
        self.assertEqual(resultado.returncode, 1, resultado.stderr)
        self.assertIn('Errores lexicos encontrados: 0', resultado.stdout)
        self.assertIn('Errores sintacticos encontrados: 2', resultado.stdout)
        self.assertIn('ES09', resultado.stdout)
        self.assertIn('ES13', resultado.stdout)
        self.assertIn('Esperados: PUNTO_COMA', resultado.stdout)
        self.assertIn('Esperados: IDENTIFICADOR', resultado.stdout)
        self.assertIn('Analisis finalizado con errores sintacticos.', resultado.stdout)

    def test_error_lexico_ejecuta_sintactico(self):
        ruta = self.crear_archivo('circuito "X" { @ }')
        resultado = self.ejecutar(ruta)
        self.assertEqual(resultado.returncode, 1, resultado.stderr)
        self.assertIn('Errores lexicos encontrados: 1', resultado.stdout)
        self.assertIn('TABLA DE ERRORES SINTACTICOS', resultado.stdout)
        self.assertIn('Errores sintacticos encontrados: 0', resultado.stdout)
        self.assertIn('analisis sintactico con recuperacion', resultado.stdout)
        self.assertIn('Analisis finalizado con errores lexicos.', resultado.stdout)

    def test_parser_recibe_tokens_con_errores_lexicos(self):
        ruta = self.crear_archivo('circuito "X" { @ }')
        with patch('sys.argv', ['ohmex', str(ruta)]), \
             patch('ohmex.__main__.analizar_sintaxis', return_value=[]) as parser, \
             redirect_stdout(StringIO()):
            self.assertEqual(main(), 1)
            parser.assert_called_once()
            tokens = parser.call_args.args[0]
            self.assertTrue(any(t.tipo == "ERROR_LEXICO" for t in tokens))

    def test_solo_lexico(self):
        ruta = self.crear_archivo('circuito "X" { red Rc = ; }')
        resultado = self.ejecutar(ruta, '--solo-lexico')
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        self.assertIn('Analisis sintactico: no ejecutado (modo solo lexico).', resultado.stdout)
        self.assertNotIn('TABLA DE ERRORES SINTACTICOS', resultado.stdout)
        self.assertIn('Analisis lexico correcto.', resultado.stdout)

    def test_sin_argumentos(self):
        resultado = self.ejecutar()
        self.assertEqual(resultado.returncode, 2)
        self.assertIn('Uso: python -m ohmex', resultado.stdout)

    def test_archivo_inexistente(self):
        resultado = self.ejecutar(self.carpeta / 'no_existe.ohmex')
        self.assertEqual(resultado.returncode, 2)
        self.assertIn('no existe el archivo', resultado.stdout)

    def test_extension_incorrecta(self):
        ruta = self.crear_archivo('circuito "X" {}', 'prueba.txt')
        resultado = self.ejecutar(ruta)
        self.assertEqual(resultado.returncode, 2)
        self.assertIn('extension .ohmex', resultado.stdout)

    def test_archivo_utf8_con_bom(self):
        ruta = self.crear_archivo('circuito "X" {}', encoding='utf-8-sig')
        resultado = self.ejecutar(ruta)
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        self.assertIn('Errores sintacticos encontrados: 0', resultado.stdout)

    def test_archivo_codificacion_incorrecta(self):
        ruta = self.carpeta / 'prueba.ohmex'
        ruta.write_bytes(b'\xff\xff')
        resultado = self.ejecutar(ruta)
        self.assertEqual(resultado.returncode, 2)
        self.assertIn('Error al leer el archivo', resultado.stdout)


if __name__ == '__main__':
    unittest.main()
