import unittest
from unittest.mock import patch

from ohmex.analisis import analizar_programa, ResultadoAnalisis
from ohmex.lexer import analizar
from ohmex.parser import Parser, analizar_sintaxis, analizar_con_ast
from ohmex.nodos_ast import NodoPrograma, NodoRed


class TestAnalisisIntegrado(unittest.TestCase):
    def test_programa_valido(self):
        resultado = analizar_programa('circuito "X" { red Rc = R1 + R2 || R3; }')
        self.assertIsInstance(resultado, ResultadoAnalisis)
        self.assertTrue(resultado.valido)
        self.assertEqual(resultado.total_errores, 0)
        self.assertIsInstance(resultado.ast, NodoPrograma)
        self.assertIsInstance(resultado.ast.sentencias[0], NodoRed)
        self.assertEqual(resultado.ast.sentencias[0].expresion.derecha.operador, "||")

    def test_bloque_vacio(self):
        resultado = analizar_programa('circuito "X" {}')
        self.assertTrue(resultado.valido)
        self.assertEqual(resultado.ast.sentencias, ())

    def test_tokens_completos(self):
        codigo = 'circuito "X" { @ }'
        resultado = analizar_programa(codigo)
        self.assertEqual(resultado.tokens, tuple(analizar(codigo)))
        self.assertEqual(resultado.tokens[-1].tipo, "EOF")
        self.assertEqual(len(resultado.errores_lexicos), 1)
        self.assertTrue(any(t is resultado.errores_lexicos[0] for t in resultado.tokens))

    def test_solo_errores_lexicos(self):
        resultado = analizar_programa('circuito "X" { resistencia R1 = @; }')
        self.assertFalse(resultado.valido)
        self.assertIsNone(resultado.ast)
        self.assertEqual(resultado.total_errores, 1)
        self.assertEqual(resultado.errores_lexicos[0].valor[0], "E01")
        self.assertEqual(resultado.errores_sintacticos, ())

    def test_solo_errores_sintacticos(self):
        resultado = analizar_programa('circuito "X" { medir R1.a }')
        self.assertFalse(resultado.valido)
        self.assertIsNone(resultado.ast)
        self.assertEqual(resultado.total_errores, 1)
        self.assertEqual(resultado.errores_lexicos, ())
        self.assertEqual(resultado.errores_sintacticos[0].codigo, "ES09")

    def test_errores_mixtos_y_ubicacion(self):
        codigo = ('circuito "Prueba" {\n'
                  '    resistencia R1 = @;\n'
                  '    capacitor C1 = 100nF\n'
                  '    medir R1.a;\n}')
        resultado = analizar_programa(codigo)
        self.assertFalse(resultado.valido)
        self.assertIsNone(resultado.ast)
        self.assertEqual(resultado.total_errores, 2)
        self.assertEqual(resultado.errores_lexicos[0].valor[0], "E01")
        error = resultado.errores_sintacticos[0]
        self.assertEqual((error.codigo, error.linea, error.columna), ("ES09", 3, 25))
        self.assertEqual((error.linea_encontrado, error.columna_encontrado), (4, 5))

    def test_cabecera_invalida(self):
        resultado = analizar_programa('medir R1.a;')
        self.assertFalse(resultado.valido)
        self.assertIsNone(resultado.ast)
        self.assertEqual(resultado.errores_sintacticos[0].codigo, "ES01")

    def test_comentario_sin_cerrar(self):
        resultado = analizar_programa('circuito "X" { /* comentario')
        self.assertFalse(resultado.valido)
        self.assertIsNone(resultado.ast)
        self.assertEqual(resultado.errores_lexicos[0].valor[0], "E09")
        self.assertEqual(resultado.errores_sintacticos, ())

    def test_api_anterior(self):
        tokens = analizar('circuito "X" { medir R1.a }')
        ast, errores = analizar_con_ast(tokens)
        self.assertIsNone(ast)
        self.assertEqual([vars(e) for e in errores],
                         [vars(e) for e in analizar_sintaxis(tokens)])
        self.assertIsInstance(analizar_sintaxis(tokens), list)

    def test_una_ejecucion_por_fase(self):
        with patch('ohmex.analisis.analizar', wraps=analizar) as lexer:
            with patch.object(Parser, 'programa', autospec=True,
                              side_effect=Parser.programa) as parser:
                resultado = analizar_programa('circuito "X" {}')
        self.assertTrue(resultado.valido)
        lexer.assert_called_once()
        parser.assert_called_once()

    def test_analisis_independientes(self):
        primero = analizar_programa('circuito "X" { @ }')
        segundo = analizar_programa('circuito "Y" {}')
        self.assertFalse(primero.valido)
        self.assertTrue(segundo.valido)
        self.assertEqual(segundo.total_errores, 0)
        self.assertEqual(segundo.ast.nombre, "Y")

    def test_sin_validacion_semantica(self):
        resultado = analizar_programa('circuito "X" { medir NoDeclarado.a; }')
        self.assertTrue(resultado.valido)
        self.assertEqual(resultado.ast.sentencias[0].terminal.componente, "NoDeclarado")


if __name__ == '__main__':
    unittest.main()
