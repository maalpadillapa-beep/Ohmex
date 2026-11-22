
import unittest

from ohmex.lexer import analizar


class TestIdentificadoresNumericos(unittest.TestCase):

    # Comprobar identificadores y numeros incorrectos
    def test_identificadores_incorrectos(self):

        casos = {
            "_R1": "E02",
            "2resistencia": "E02",
            "2R1": "E02",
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

                # Debe generar solamente un error
                self.assertEqual(len(errores), 1)

                error = errores[0]

                # Comprobar codigo y lexema completo
                self.assertEqual(
                    error.valor[0], codigo_esperado
                )

                self.assertEqual(error.lexema, lexema)

                # Comprobar que termina correctamente
                self.assertEqual(tokens[-1].tipo, "EOF")

    # Comprobar identificadores y literales validos
    def test_identificadores_y_literales_validos(self):

        casos = {
            "R1": "IDENTIFICADOR",
            "10V": "LITERAL",
            "2ohm": "LITERAL"
        }

        for lexema, tipo_esperado in casos.items():

            with self.subTest(lexema=lexema):

                tokens = analizar(lexema)

                # El primer token debe ser el esperado
                self.assertEqual(
                    tokens[0].tipo, tipo_esperado
                )

                self.assertEqual(
                    tokens[0].lexema, lexema
                )

                # No debe generar errores
                errores = [
                    token for token in tokens
                    if token.tipo == "ERROR_LEXICO"
                ]

                self.assertEqual(len(errores), 0)

                self.assertEqual(tokens[-1].tipo, "EOF")


if __name__ == "__main__":
    unittest.main()
