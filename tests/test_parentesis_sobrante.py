import unittest

from ohmex.lexer import analizar
from ohmex.parser import Parser, analizar_con_ast


ESPERADOS_FUERA = ("OP_SERIE", "OP_PARALELO", "PUNTO_COMA")
ESPERADOS_DENTRO = ESPERADOS_FUERA + ("PAR_CIERRA",)


class TestParentesisSobrante(unittest.TestCase):

    def analizar(self, sentencias):
        codigo = 'circuito "X" { ' + sentencias + ' }'
        return analizar_con_ast(analizar(codigo))

    def codigos(self, sentencias):
        _, errores = self.analizar(sentencias)
        return [error.codigo for error in errores]

    # Un ')' sin '(' es un error en el propio ')', no un ';' faltante
    def test_parentesis_sobrante_despues_de_expresion(self):
        for expresion in ('R1 + R2)', 'R1)', 'R1 || R2)', '(R1 + R2))'):
            with self.subTest(expresion=expresion):
                ast, errores = self.analizar(f'red Rc = {expresion};')
                self.assertIsNone(ast)
                self.assertEqual(len(errores), 1)
                error = errores[0]
                self.assertEqual(error.codigo, "ES17")
                self.assertEqual(error.lexema, ")")
                self.assertFalse(error.es_insercion)
                self.assertEqual(error.esperados, ESPERADOS_FUERA)

    def test_ubicacion_del_sobrante(self):
        _, (error,) = self.analizar('red Rc = (R1 + R2));')
        # circuito "X" { red Rc = (R1 + R2));
        #                                   ^ columna 34
        self.assertEqual((error.linea, error.columna), (1, 34))

    # Antes se reportaba ES15 y ademas un ES09 falso
    def test_parentesis_sobrante_sin_operando(self):
        _, errores = self.analizar('red Rc = );')
        self.assertEqual([e.codigo for e in errores], ["ES15"])
        self.assertEqual(errores[0].lexema, ")")

    def test_recuperacion_continua_con_la_siguiente_sentencia(self):
        self.assertEqual(
            self.codigos('red Rc = R1); medir R1.;'), ["ES17", "ES13"]
        )
        self.assertEqual(self.codigos('red Rc = R1) medir R1.a;'), ["ES17"])

    # Dentro de un parentesis, ')' sigue siendo un final valido
    def test_dentro_de_parentesis_se_espera_cierre(self):
        _, (error,) = self.analizar('red Rc = (R1 R2);')
        self.assertEqual(error.codigo, "ES17")
        self.assertEqual(error.esperados, ESPERADOS_DENTRO)

    # Un error dentro de un parentesis no debe dejar el nivel abierto
    def test_nivel_se_restablece_tras_un_error(self):
        _, errores = self.analizar('red A = (R1 R2); red B = R1);')
        self.assertEqual([e.codigo for e in errores], ["ES17", "ES17"])
        self.assertEqual(errores[0].esperados, ESPERADOS_DENTRO)
        self.assertEqual(errores[1].esperados, ESPERADOS_FUERA)

        parser = Parser(analizar('circuito "X" { red A = ((R1 R2; }'))
        parser.programa()
        self.assertEqual(parser.nivel_parentesis, 0)

    def test_parentesis_validos_no_cambian(self):
        for expresion in ('(R1)', '((R1 + R2) || R3)', 'R1 + (R2 || (R3 + R4))'):
            with self.subTest(expresion=expresion):
                ast, errores = self.analizar(f'red Rc = {expresion};')
                self.assertEqual(errores, [])
                self.assertIsNotNone(ast)

    # Los casos de parentesis faltante conservan su diagnostico
    def test_parentesis_faltante_sigue_igual(self):
        _, (error,) = self.analizar('red Rc = (R1 + R2;')
        self.assertEqual(error.codigo, "ES16")
        self.assertTrue(error.es_insercion)
        self.assertEqual(
            self.codigos('red Rc = (R1 + R2\n medir R1.a;'), ["ES16", "ES09"]
        )


if __name__ == "__main__":
    unittest.main()
