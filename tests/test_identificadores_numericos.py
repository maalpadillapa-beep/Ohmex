
import unittest

from ohmex.lexer import analizar


class TestIdentificadoresNumericos(unittest.TestCase):

    # Comprobar errores de inicio y sufijos incorrectos
    def test_identificadores_incorrectos(self):

        casos = {
            "_R1": "E02",
            "2resistencia": "E06",
            "2R1": "E06",
            "12W": "E06",
            "10xF": "E07"
        }

        for lexema, codigo_esperado in casos.items():

            with self.subTest(lexema=lexema):

                tokens = analizar(lexema)

                errores = [
                    token for token in tokens
                    if token.tipo == "ERROR_LEXICO"
                ]

                self.assertEqual(len(errores), 1)

                error = errores[0]

                self.assertEqual(
                    error.valor[0], codigo_esperado
                )

                self.assertEqual(error.lexema, lexema)

                self.assertEqual(len(tokens), 2)
                self.assertEqual(tokens[-1].tipo, "EOF")

    # Comprobar identificadores y literales validos
    def test_identificadores_y_literales_validos(self):

        casos = {
            "R1": "IDENTIFICADOR",
            "10V": "LITERAL",
            "2ohm": "LITERAL",
            "4.7kohm": "LITERAL",
            "100nF": "LITERAL"
        }

        for lexema, tipo_esperado in casos.items():

            with self.subTest(lexema=lexema):

                tokens = analizar(lexema)

                self.assertEqual(tokens[0].tipo, tipo_esperado)
                self.assertEqual(tokens[0].lexema, lexema)

                self.assertEqual(len(tokens), 2)
                self.assertEqual(tokens[-1].tipo, "EOF")

    # Comprobar candidatos numericos ambiguos
    def test_secuencias_ambiguas(self):

        casos = [
            "2sensor",
            "12Watts",
            "10V2",
            "10Vx",
            "2resistencia",
            "2R1"
        ]

        for lexema in casos:

            with self.subTest(lexema=lexema):

                tokens = analizar(lexema)

                self.assertEqual(len(tokens), 2)

                error = tokens[0]

                self.assertEqual(error.tipo, "ERROR_LEXICO")
                self.assertEqual(error.valor[0], "E06")
                self.assertEqual(error.lexema, lexema)

                self.assertEqual(tokens[-1].tipo, "EOF")


if __name__ == "__main__":
    unittest.main()
