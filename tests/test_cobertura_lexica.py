
import unittest

from ohmex.lexer import analizar


class TestCoberturaLexica(unittest.TestCase):

    # Comprobar las nueve palabras reservadas
    def test_palabras_reservadas(self):

        casos = {
            "circuito": "KW_CIRCUITO",
            "subcircuito": "KW_SUBCIRCUITO",
            "fuente": "KW_FUENTE",
            "resistencia": "KW_RESISTENCIA",
            "capacitor": "KW_CAPACITOR",
            "inductor": "KW_INDUCTOR",
            "red": "KW_RED",
            "conectar": "KW_CONECTAR",
            "medir": "KW_MEDIR"
        }

        for palabra, tipo_esperado in casos.items():

            with self.subTest(palabra=palabra):

                tokens = analizar(palabra)

                self.assertEqual(len(tokens), 2)
                self.assertEqual(tokens[0].tipo, tipo_esperado)
                self.assertEqual(tokens[0].lexema, palabra)
                self.assertEqual(tokens[-1].tipo, "EOF")

    # Comprobar los cinco delimitadores
    def test_delimitadores(self):

        casos = {
            "{": "LLAVE_ABRE",
            "}": "LLAVE_CIERRA",
            "(": "PAR_ABRE",
            ")": "PAR_CIERRA",
            ";": "PUNTO_COMA"
        }

        for simbolo, tipo_esperado in casos.items():

            with self.subTest(simbolo=simbolo):

                tokens = analizar(simbolo)

                self.assertEqual(len(tokens), 2)
                self.assertEqual(tokens[0].tipo, tipo_esperado)
                self.assertEqual(tokens[0].lexema, simbolo)
                self.assertEqual(tokens[-1].tipo, "EOF")

    # Comprobar identificadores con caracteres permitidos
    def test_identificadores_validos(self):

        casos = [
            "R1",
            "Rcarga",
            "resistencia_2",
            "área1",
            "sensorPrincipal",
            "circuito1",
            "redPrincipal"
        ]

        for identificador in casos:

            with self.subTest(identificador=identificador):

                tokens = analizar(identificador)

                self.assertEqual(len(tokens), 2)
                self.assertEqual(
                    tokens[0].tipo,
                    "IDENTIFICADOR"
                )
                self.assertEqual(
                    tokens[0].lexema,
                    identificador
                )
                self.assertEqual(tokens[-1].tipo, "EOF")


if __name__ == "__main__":
    unittest.main()
