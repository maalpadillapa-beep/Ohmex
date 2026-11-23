
import unittest

from ohmex.lexer import analizar


class TestIntegracionLexica(unittest.TestCase):

    # Los simbolos dentro de una cadena no son tokens separados
    def test_simbolos_dentro_de_cadenas(self):

        codigo = 'circuito "R1 + 10V /* prueba */" {}'

        tokens = analizar(codigo)

        tipos = [token.tipo for token in tokens]

        self.assertEqual(tipos, [
            "KW_CIRCUITO",
            "CADENA",
            "LLAVE_ABRE",
            "LLAVE_CIERRA",
            "EOF"
        ])

        self.assertEqual(
            tokens[1].lexema,
            '"R1 + 10V /* prueba */"'
        )

    # Los errores numericos no deben dividirse
    def test_errores_numericos_completos(self):

        codigo = "12W 5.5.2V 10xF 3,5V"

        tokens = analizar(codigo)

        errores = [
            token for token in tokens
            if token.tipo == "ERROR_LEXICO"
        ]

        self.assertEqual(len(errores), 4)

        self.assertEqual(
            [error.lexema for error in errores],
            ["12W", "5.5.2V", "10xF", "3,5V"]
        )

        self.assertEqual(
            [error.valor[0] for error in errores],
            ["E06", "E05", "E07", "E13"]
        )

    # Comprobar las secuencias numericas ambiguas
    def test_secuencias_numericas_ambiguas(self):

        casos = ["2sensor", "10V2", "12Watts"]

        for caso in casos:

            with self.subTest(lexema=caso):

                tokens = analizar(caso)

                self.assertEqual(len(tokens), 2)
                self.assertEqual(
                    tokens[0].tipo, "ERROR_LEXICO"
                )
                self.assertEqual(
                    tokens[0].lexema, caso
                )
                self.assertEqual(
                    tokens[-1].tipo, "EOF"
                )

    # Un comentario sin cerrar consume el resto del archivo
    def test_comentario_hasta_eof(self):

        codigo = (
            "fuente V1 = 9V;\n"
            "/* comentario sin cierre\n"
            "medir V1.a;\n"
            "resistencia R1 = 10kohm;"
        )

        tokens = analizar(codigo)

        tipos = [token.tipo for token in tokens]

        self.assertNotIn("KW_MEDIR", tipos)
        self.assertNotIn("KW_RESISTENCIA", tipos)

        errores = [
            token for token in tokens
            if token.tipo == "ERROR_LEXICO"
        ]

        self.assertEqual(len(errores), 1)
        self.assertEqual(errores[0].valor[0], "E09")
        self.assertEqual(tokens[-1].tipo, "EOF")

    # Comprobar espacios, tabulaciones y saltos de Windows
    def test_espacios_y_saltos_de_linea(self):

        codigo = (
            "fuente\tV1 = 9V;\r\n"
            "medir V1.a;"
        )

        tokens = analizar(codigo)

        medir = next(
            token for token in tokens
            if token.tipo == "KW_MEDIR"
        )

        self.assertEqual(medir.linea, 2)
        self.assertEqual(medir.columna, 1)

        errores = [
            token for token in tokens
            if token.tipo == "ERROR_LEXICO"
        ]

        self.assertEqual(len(errores), 0)


if __name__ == "__main__":
    unittest.main()
