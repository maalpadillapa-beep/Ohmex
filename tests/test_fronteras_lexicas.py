
import unittest

from ohmex.lexer import analizar


class TestFronterasLexicas(unittest.TestCase):

    # Comprobar palabras reservadas y nombres mas largos
    def test_reservadas_e_identificadores(self):

        codigo = (
            "circuito circuito1 "
            "red redPrincipal "
            "fuente fuenteVoltaje"
        )

        tokens = analizar(codigo)

        tipos = [token.tipo for token in tokens]

        self.assertEqual(tipos, [
            "KW_CIRCUITO",
            "IDENTIFICADOR",
            "KW_RED",
            "IDENTIFICADOR",
            "KW_FUENTE",
            "IDENTIFICADOR",
            "EOF"
        ])

    # Comprobar que los numeros no consuman otros tokens
    def test_limites_de_literales(self):

        codigo = "10V.R1; 4.7kohm; 10Vx;"

        tokens = analizar(codigo)

        tipos = [token.tipo for token in tokens]

        self.assertEqual(tipos, [
            "LITERAL",
            "PUNTO",
            "IDENTIFICADOR",
            "PUNTO_COMA",
            "LITERAL",
            "PUNTO_COMA",
            "ERROR_LEXICO",
            "PUNTO_COMA",
            "EOF"
        ])

        errores = [
            token for token in tokens
            if token.tipo == "ERROR_LEXICO"
        ]

        self.assertEqual(len(errores), 1)
        self.assertEqual(errores[0].valor[0], "E06")
        self.assertEqual(errores[0].lexema, "10Vx")

    # Comprobar operadores de varios caracteres
    def test_operadores_consecutivos(self):

        codigo = "R1||R2->R3.a;"

        tokens = analizar(codigo)

        tipos = [token.tipo for token in tokens]

        self.assertEqual(tipos, [
            "IDENTIFICADOR",
            "OP_PARALELO",
            "IDENTIFICADOR",
            "OP_CONECTA",
            "IDENTIFICADOR",
            "PUNTO",
            "IDENTIFICADOR",
            "PUNTO_COMA",
            "EOF"
        ])

    # Comprobar varios errores y tokens validos mezclados
    def test_recuperacion_con_varios_errores(self):

        codigo = (
            "fuente V1 = 12W;\n"
            "resistencia R1 = 4.7kohm;\n"
            "fuente V2 = 10xF;\n"
            "medir R1.a;"
        )

        tokens = analizar(codigo)

        errores = [
            token for token in tokens
            if token.tipo == "ERROR_LEXICO"
        ]

        self.assertEqual(len(errores), 2)

        self.assertEqual(
            [error.valor[0] for error in errores],
            ["E06", "E07"]
        )

        self.assertEqual(
            [error.lexema for error in errores],
            ["12W", "10xF"]
        )

        literales = [
            token.lexema for token in tokens
            if token.tipo == "LITERAL"
        ]

        self.assertEqual(literales, ["4.7kohm"])

        tipos = [token.tipo for token in tokens]

        self.assertIn("KW_MEDIR", tipos)
        self.assertEqual(tokens[-1].tipo, "EOF")


if __name__ == "__main__":
    unittest.main()
