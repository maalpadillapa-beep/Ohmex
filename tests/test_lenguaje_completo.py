"""Pruebas finales de extremo a extremo del lenguaje Ohmex."""
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from dataclasses import fields
from pathlib import Path

from ohmex.analisis import analizar_programa
from ohmex.exportacion_ast import ast_a_diccionario, ast_a_dot
from ohmex.nodos_ast import Nodo, NodoIdentificador, NodoOperacionBinaria

RAIZ = Path(__file__).resolve().parents[1]
EJEMPLOS = RAIZ / 'ejemplos' / 'pruebas_finales'


def analizar_ejemplo(nombre):
    return analizar_programa((EJEMPLOS / nombre).read_text(encoding='utf-8'))


def forma_expresion(nodo):
    if isinstance(nodo, NodoIdentificador):
        return nodo.nombre
    if isinstance(nodo, NodoOperacionBinaria):
        return (nodo.operador, forma_expresion(nodo.izquierda),
                forma_expresion(nodo.derecha))
    raise AssertionError(f'Nodo inesperado: {nodo!r}')


def recorrer(nodo):
    yield nodo
    for campo in fields(nodo):
        valor = getattr(nodo, campo.name)
        if isinstance(valor, Nodo):
            yield from recorrer(valor)
        elif isinstance(valor, tuple):
            for hijo in valor:
                yield from recorrer(hijo)


class TestLenguajeCompleto(unittest.TestCase):
    def ejecutar(self, modulo, *args):
        return subprocess.run(
            [sys.executable, '-m', modulo, *map(str, args)], cwd=RAIZ,
            capture_output=True, encoding='utf-8', timeout=15,
            env={**os.environ, 'PYTHONIOENCODING': 'utf-8'}
        )

    def test_programa_completo_y_declaraciones(self):
        r = analizar_ejemplo('circuito_completo.ohmex')
        self.assertTrue(r.valido)
        self.assertEqual(r.total_errores, 0)
        self.assertEqual(r.ast.nombre, 'Red de prueba eléctrica')
        self.assertEqual(len(r.ast.sentencias), 13)
        self.assertEqual([(n.tipo_componente, n.nombre, n.literal.lexema)
                          for n in r.ast.sentencias[:5]], [
            ('fuente', 'V1', '12V'), ('resistencia', 'R1', '4.7kohm'),
            ('resistencia', 'R2', '220ohm'), ('capacitor', 'C1', '2.2µF'),
            ('inductor', 'L1', '10mH')])
        self.assertEqual(len(r.tokens), 129)
        self.assertEqual(r.tokens[-1].tipo, 'EOF')

    def test_comentarios_y_posiciones(self):
        r = analizar_ejemplo('circuito_completo.ohmex')
        self.assertEqual((r.ast.linea, r.ast.columna), (2, 1))
        self.assertEqual((r.ast.sentencias[5].linea, r.ast.sentencias[5].columna), (11, 5))
        self.assertFalse(any(t.linea in (1, 9, 10) for t in r.tokens))
        self.assertFalse(any(t.tipo == 'ERROR_LEXICO' for t in r.tokens))

    def test_cuatro_formas_de_expresion(self):
        r = analizar_ejemplo('circuito_completo.ohmex')
        redes = {n.nombre: forma_expresion(n.expresion) for n in r.ast.sentencias[5:9]}
        self.assertEqual(redes, {
            'Mixta': ('+', 'R1', ('||', 'R2', 'C1')),
            'Agrupada': ('||', ('+', 'R1', 'R2'), 'C1'),
            'Serie': ('+', ('+', 'R1', 'R2'), 'L1'),
            'Paralela': ('||', ('||', 'R1', 'R2'), 'C1'),
        })

    def test_subcircuitos_conexiones_y_mediciones(self):
        s = analizar_ejemplo('circuito_completo.ohmex').ast.sentencias
        filtro = s[9]
        self.assertEqual(filtro.nombre, 'Filtro')
        self.assertEqual([n.tipo for n in filtro.sentencias],
                         ['Declaracion', 'Red', 'Subcircuito', 'Conexion'])
        self.assertEqual(forma_expresion(filtro.sentencias[1].expresion),
                         ('+', 'R3', ('||', 'C1', 'L1')))
        salida = filtro.sentencias[2]
        self.assertEqual(salida.nombre, 'Salida')
        self.assertEqual(salida.sentencias[0].terminal.componente, 'C1')
        self.assertEqual((s[10].origen.componente, s[10].origen.nombre,
                          s[10].destino.componente, s[10].destino.nombre),
                         ('V1', 'positivo', 'Mixta', 'a'))
        self.assertEqual((s[11].origen.componente, s[11].destino.nombre),
                         ('Mixta', 'negativo'))
        self.assertEqual((s[12].terminal.componente, s[12].terminal.nombre), ('L1', 'a'))

    def test_bloques_vacios(self):
        r = analizar_ejemplo('bloques_vacios.ohmex')
        self.assertTrue(r.valido)
        self.assertEqual(r.ast.sentencias[0].sentencias, ())
        self.assertEqual(r.ast.sentencias[1].sentencias[0].sentencias, ())
        self.assertEqual(len(list(recorrer(r.ast))), 4)

    def test_errores_combinados(self):
        r = analizar_ejemplo('errores_combinados.ohmex')
        self.assertFalse(r.valido)
        self.assertIsNone(r.ast)
        self.assertEqual([(t.valor[0], t.linea, t.columna) for t in r.errores_lexicos],
                         [('E06', 2, 17), ('E02', 5, 19)])
        self.assertEqual([(e.codigo, e.linea, e.columna) for e in r.errores_sintacticos],
                         [('ES09', 3, 28), ('ES16', 6, 26), ('ES13', 7, 22), ('ES15', 10, 23)])
        self.assertEqual(r.total_errores, 6)
        self.assertEqual((r.errores_sintacticos[0].linea_encontrado,
                          r.errores_sintacticos[0].columna_encontrado), (4, 5))

    def test_segundo_circuito_rechazado(self):
        r = analizar_ejemplo('estructura_invalida.ohmex')
        self.assertFalse(r.valido)
        self.assertIsNone(r.ast)
        self.assertEqual(r.errores_lexicos, ())
        self.assertEqual([(e.codigo, e.linea, e.columna) for e in r.errores_sintacticos],
                         [('ES10', 2, 1)])

    def test_comentario_incompleto_no_duplica_errores(self):
        r = analizar_ejemplo('comentario_incompleto.ohmex')
        self.assertFalse(r.valido)
        self.assertIsNone(r.ast)
        self.assertEqual([(t.valor[0], t.linea, t.columna) for t in r.errores_lexicos],
                         [('E09', 4, 5)])
        self.assertEqual([(e.codigo, e.linea, e.columna) for e in r.errores_sintacticos],
                         [('ES09', 2, 28)])

    def test_saltos_de_linea_windows(self):
        fuente = (EJEMPLOS / 'circuito_completo.ohmex').read_text(encoding='utf-8')
        unix = analizar_programa(fuente)
        windows = analizar_programa(fuente.replace('\n', '\r\n'))
        self.assertTrue(windows.valido)
        self.assertEqual(unix.ast, windows.ast)
        self.assertEqual(unix.tokens, windows.tokens)

    def test_arbol_y_relaciones_dot(self):
        ast = analizar_ejemplo('circuito_completo.ohmex').ast
        dot = ast_a_dot(ast)
        nodos = re.findall(r'^    (n\d+) \[label=', dot, re.M)
        aristas = re.findall(r'^    (n\d+) -> (n\d+) \[label=', dot, re.M)
        self.assertEqual(len(list(recorrer(ast))), 58)
        self.assertEqual(len(nodos), 58)
        self.assertEqual(len(set(nodos)), 58)
        self.assertEqual(len(aristas), 57)
        self.assertEqual(sorted(hijo for _, hijo in aristas), sorted(set(nodos) - {'n0'}))
        self.assertTrue(all(p in nodos for p, _ in aristas))
        self.assertEqual(len({h for _, h in aristas}), 57)

    def test_consola_y_exportacion_validas(self):
        fuente = EJEMPLOS / 'circuito_completo.ohmex'
        cli = self.ejecutar('ohmex', fuente)
        self.assertEqual(cli.returncode, 0, cli.stderr)
        self.assertIn('Errores lexicos encontrados: 0', cli.stdout)
        self.assertIn('Errores sintacticos encontrados: 0', cli.stdout)
        ast = analizar_ejemplo(fuente.name).ast
        with tempfile.TemporaryDirectory() as carpeta:
            j, d = Path(carpeta) / 'arbol.json', Path(carpeta) / 'arbol.dot'
            salida = self.ejecutar('ohmex.exportacion_ast', fuente, '--json', j, '--dot', d)
            self.assertEqual(salida.returncode, 0, salida.stdout + salida.stderr)
            self.assertEqual(json.loads(j.read_text(encoding='utf-8')), ast_a_diccionario(ast))
            self.assertEqual(d.read_text(encoding='utf-8'), ast_a_dot(ast))

    def test_consola_y_exportacion_invalidas(self):
        with tempfile.TemporaryDirectory() as carpeta:
            for nombre, lex, sin in [('errores_combinados.ohmex', 2, 4),
                                      ('estructura_invalida.ohmex', 0, 1),
                                      ('comentario_incompleto.ohmex', 1, 1)]:
                with self.subTest(nombre=nombre):
                    fuente = EJEMPLOS / nombre
                    cli = self.ejecutar('ohmex', fuente)
                    self.assertEqual(cli.returncode, 1, cli.stderr)
                    self.assertIn(f'Errores lexicos encontrados: {lex}', cli.stdout)
                    self.assertIn(f'Errores sintacticos encontrados: {sin}', cli.stdout)
                    j, d = Path(carpeta) / 'arbol.json', Path(carpeta) / 'arbol.dot'
                    salida = self.ejecutar('ohmex.exportacion_ast', fuente, '--json', j, '--dot', d)
                    self.assertEqual(salida.returncode, 1, salida.stdout + salida.stderr)
                    self.assertFalse(j.exists())
                    self.assertFalse(d.exists())


if __name__ == '__main__':
    unittest.main()
