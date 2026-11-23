
import unittest

from ohmex.lexer import analizar


class TestUnidadesPrefijos(unittest.TestCase):

    # Prefijos definidos en la propuesta
    PREFIJOS = [
        "p", "n", "u", "µ", "m", "k", "M", "G"
    ]

    # Unidades definidas en la propuesta
    UNIDADES = [
        "ohm", "F", "H", "V", "A", "Hz"
    ]

    # Comprobar todas las combinaciones permitidas
    def test_combinaciones_validas(self):

        for prefijo in [""] + self.PREFIJOS:

            for unidad in self.UNIDADES:

                lexema = f"3.5{prefijo}{unidad}"

                with self.subTest(lexema=lexema):

                    tokens = analizar(lexema)

                    self.assertEqual(len(tokens), 2)

                    self.assertEqual(
                        tokens[0].tipo,
                        "LITERAL"
                    )

                    self.assertEqual(
                        tokens[0].lexema,
                        lexema
                    )

                    self.assertEqual(
                        tokens[-1].tipo,
                        "EOF"
                    )

    # Comprobar mayusculas y minusculas
    def test_unidades_sensibles_a_mayusculas(self):

        casos = {
            "10mV": "LITERAL",
            "10MV": "LITERAL",
            "10kHz": "LITERAL",
            "10Kohm": "E07",
            "10v": "E06",
            "10OHM": "E06",
            "10xF": "E07"
        }

        for lexema, resultado_esperado in casos.items():

            with self.subTest(lexema=lexema):

                tokens = analizar(lexema)
                token = tokens[0]

                if resultado_esperado == "LITERAL":

                    self.assertEqual(
                        token.tipo,
                        "LITERAL"
                    )

                else:

                    self.assertEqual(
                        token.tipo,
                        "ERROR_LEXICO"
                    )

                    self.assertEqual(
                        token.valor[0],
                        resultado_esperado
                    )

                self.assertEqual(
                    token.lexema,
                    lexema
                )

                self.assertEqual(len(tokens), 2)
                self.assertEqual(tokens[-1].tipo, "EOF")


if __name__ == "__main__":
    unittest.main()
