import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from ohmex.analisis import analizar_programa
from ohmex.exportacion_ast import (
    ast_a_diccionario, ast_a_json, ast_a_dot, exportar_json, exportar_dot,
)
from ohmex.nodos_ast import NodoPrograma


CODIGO = '''circuito "Prueba" {
    fuente V1 = 9V;
    resistencia R1 = 100ohm;
    capacitor C1 = 100nF;
    inductor L1 = 1mH;
    red Rc = R1 + C1 || R1;
    conectar V1.positivo -> R1.a;
    medir R1.a;
    subcircuito Filtro { subcircuito Entrada {} }
}'''


class TestExportacionAST(unittest.TestCase):
    def setUp(self):
        resultado = analizar_programa(CODIGO)
        self.assertTrue(resultado.valido, resultado.errores_sintacticos)
        self.ast = resultado.ast
        temporal = tempfile.TemporaryDirectory()
        self.addCleanup(temporal.cleanup)
        self.carpeta = Path(temporal.name)
        self.entrada = self.carpeta / 'prueba.ohmex'
        self.entrada.write_text(CODIGO, encoding='utf-8-sig')
        self.json = self.carpeta / 'arbol.json'
        self.dot = self.carpeta / 'arbol.dot'

    def ejecutar(self, *args):
        return subprocess.run(
            [sys.executable, '-m', 'ohmex.exportacion_ast', str(self.entrada), *map(str, args)],
            cwd=Path(__file__).resolve().parents[1], capture_output=True,
            text=True, encoding='utf-8', timeout=10,
            env={**os.environ, 'PYTHONIOENCODING': 'utf-8'},
        )

    def test_diccionario_raiz_y_orden(self):
        datos = ast_a_diccionario(self.ast)
        self.assertEqual((datos['tipo'], datos['nombre'], datos['linea'], datos['columna']),
                         ('Programa', 'Prueba', 1, 1))
        self.assertEqual([s['tipo'] for s in datos['sentencias']],
                         ['Declaracion'] * 4 + ['Red', 'Conexion', 'Medicion', 'Subcircuito'])
        self.assertEqual(datos['sentencias'][1]['literal']['lexema'], '100ohm')
        self.assertEqual(datos['sentencias'][1]['literal']['columna'], 22)

    def test_json_precedencia_y_asociatividad(self):
        datos = json.loads(ast_a_json(self.ast))
        expresion = datos['sentencias'][4]['expresion']
        self.assertEqual(expresion['operador'], '+')
        self.assertEqual(expresion['izquierda']['nombre'], 'R1')
        self.assertEqual(expresion['derecha']['operador'], '||')
        self.assertEqual(expresion['derecha']['izquierda']['nombre'], 'C1')
        self.assertEqual(expresion['derecha']['derecha']['nombre'], 'R1')
        otro = analizar_programa('circuito "X" { red Rc = A + B + C; }').ast
        self.assertEqual(ast_a_diccionario(otro)['sentencias'][0]['expresion']['izquierda']['operador'], '+')

    def test_json_terminales_y_subcircuitos(self):
        sentencias = ast_a_diccionario(self.ast)['sentencias']
        conexion = sentencias[5]
        self.assertEqual(conexion['origen']['componente'], 'V1')
        self.assertEqual(conexion['destino']['nombre'], 'a')
        self.assertEqual(sentencias[6]['terminal']['tipo'], 'Terminal')
        self.assertEqual(sentencias[7]['sentencias'][0]['nombre'], 'Entrada')
        self.assertEqual(sentencias[7]['sentencias'][0]['sentencias'], [])

    def test_unicode_y_programa_vacio(self):
        ast = NodoPrograma(1, 1, 'Medición eléctrica', ())
        texto = ast_a_json(ast)
        self.assertIn('Medición eléctrica', texto)
        self.assertEqual(json.loads(texto)['sentencias'], [])
        self.assertIn('Medición eléctrica', ast_a_dot(ast))

    def test_dot_relaciones_y_nodos_unicos(self):
        texto = ast_a_dot(self.ast)
        nodos = re.findall(r'^    (n\d+) \[label=', texto, re.M)
        aristas = re.findall(r'^    (n\d+) -> (n\d+) \[label="([^"]+)"\];', texto, re.M)
        self.assertEqual(len(nodos), len(set(nodos)))
        self.assertEqual(len(aristas), len(nodos) - 1)
        self.assertEqual(sum('Identificador: R1' in l for l in texto.splitlines()), 2)
        self.assertTrue(all(a in nodos and b in nodos for a, b, _ in aristas))
        for relacion in ('izquierda', 'derecha', 'origen', 'destino', 'terminal', 'literal', 'sentencia 8'):
            self.assertIn(relacion, [r for _, _, r in aristas])

    def test_dot_escapado(self):
        ast = NodoPrograma(1, 1, 'A "B" \\ C\nD', ())
        texto = ast_a_dot(ast)
        self.assertIn(r'A \"B\" \\ C\nD', texto)
        self.assertEqual(texto.count('n0 [label='), 1)

    def test_exportacion_determinista(self):
        self.assertEqual(ast_a_dot(self.ast), ast_a_dot(self.ast))
        self.assertEqual(ast_a_json(self.ast), ast_a_json(self.ast))
        self.assertEqual(ast_a_dot(self.ast), ast_a_dot(analizar_programa(CODIGO).ast))

    def test_escribir_archivos_utf8(self):
        self.assertEqual(exportar_json(self.ast, self.json), self.json)
        self.assertEqual(exportar_dot(self.ast, str(self.dot)), self.dot)
        self.assertEqual(self.json.read_text(encoding='utf-8'), ast_a_json(self.ast))
        self.assertEqual(self.dot.read_text(encoding='utf-8'), ast_a_dot(self.ast))

    def test_ast_ausente_no_crea_archivos(self):
        for funcion, ruta in [(exportar_json, self.json), (exportar_dot, self.dot)]:
            with self.assertRaises(ValueError):
                funcion(None, ruta)
            self.assertFalse(ruta.exists())

    def test_consola_exporta_ambos(self):
        proceso = self.ejecutar('--json', self.json, '--dot', self.dot)
        self.assertEqual(proceso.returncode, 0, proceso.stderr)
        self.assertEqual(json.loads(self.json.read_text(encoding='utf-8')), ast_a_diccionario(self.ast))
        self.assertEqual(self.dot.read_text(encoding='utf-8'), ast_a_dot(self.ast))

    def test_consola_exporta_solo_dot(self):
        proceso = self.ejecutar('--dot', self.dot)
        self.assertEqual(proceso.returncode, 0, proceso.stderr)
        self.assertTrue(self.dot.exists())
        self.assertFalse(self.json.exists())

    def test_consola_errores_mixtos_no_exporta(self):
        self.entrada.write_text('circuito "X" { resistencia R1 = @; medir R1.a }', encoding='utf-8')
        self.json.write_text('contenido previo', encoding='utf-8')
        proceso = self.ejecutar('--json', self.json, '--dot', self.dot)
        self.assertEqual(proceso.returncode, 1, proceso.stderr)
        self.assertIn('E01', proceso.stdout)
        self.assertIn('ES09', proceso.stdout)
        self.assertEqual(self.json.read_text(encoding='utf-8'), 'contenido previo')
        self.assertFalse(self.dot.exists())

    def test_consola_argumentos_invalidos(self):
        self.assertEqual(self.ejecutar().returncode, 2)
        self.assertEqual(self.ejecutar('--json', self.entrada).returncode, 2)
        self.assertEqual(self.ejecutar('--dot', self.json).returncode, 2)
        self.assertEqual(self.entrada.read_text(encoding='utf-8-sig'), CODIGO)

    def test_consola_error_de_archivo(self):
        proceso = self.ejecutar('--json', self.carpeta / 'inexistente' / 'arbol.json')
        self.assertEqual(proceso.returncode, 2)
        self.assertIn('Error de archivo', proceso.stdout)
        self.entrada.unlink()
        proceso = self.ejecutar('--dot', self.dot)
        self.assertEqual(proceso.returncode, 2)
        self.assertFalse(self.dot.exists())


if __name__ == '__main__':
    unittest.main()
