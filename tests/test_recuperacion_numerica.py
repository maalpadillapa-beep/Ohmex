
import unittest

from ohmex.lexer import analizar


class TestRecuperacionNumerica(unittest.TestCase):

    # Comprobar que el analizador continua despues de E06
    def test_recuperacion_despues_de_error_numerico(self):

        codigo = (
            "fuente V1 = 10Vx;\n"
            "resistencia R1 = 4.7kohm;\n"
            "medir R1.a;\n"
        )

        tokens = analizar(codigo)

        # Buscar los errores encontrados
        errores = [
            token for token in tokens
            if token.tipo == "ERROR_LEXICO"
        ]

        # Debe existir solamente un error
        self.assertEqual(len(errores), 1)

        error = errores[0]

        # Verificar el error E06
        self.assertEqual(error.valor[0], "E06")
        self.assertEqual(error.lexema, "10Vx")
        self.assertEqual(error.linea, 1)
        self.assertEqual(error.columna, 13)

        # No debe dividir 10Vx en tokens validos
        literales = [
            token.lexema for token in tokens
            if token.tipo == "LITERAL"
        ]

        self.assertNotIn("10V", literales)

        # Debe reconocer el siguiente literal valido
        self.assertIn("4.7kohm", literales)

        # Comprobar la siguiente declaracion
        resistencia = next(
            token for token in tokens
            if token.tipo == "KW_RESISTENCIA"
        )

        self.assertEqual(resistencia.linea, 2)
        self.assertEqual(resistencia.columna, 1)

        # Comprobar que reconoce la medicion
        medir = next(
            token for token in tokens
            if token.tipo == "KW_MEDIR"
        )

        self.assertEqual(medir.linea, 3)
        self.assertEqual(medir.columna, 1)

        # Debe llegar al final del archivo
        self.assertEqual(tokens[-1].tipo, "EOF")


if __name__ == "__main__":
    unittest.main()
