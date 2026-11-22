
import unittest

from ohmex.lexer import analizar


class TestCasosLimite(unittest.TestCase):

    # No dividir un literal incorrecto
    def test_literal_con_caracter_extra(self):

        tokens = analizar("fuente V1 = 10Vx;")

        errores = [
            t for t in tokens
            if t.tipo == "ERROR_LEXICO"
        ]

        self.assertEqual(len(errores), 1)
        self.assertEqual(errores[0].lexema, "10Vx")
        self.assertEqual(errores[0].valor[0], "E06")

        literales = [
            t for t in tokens
            if t.tipo == "LITERAL"
        ]

        self.assertEqual(len(literales), 0)

    # Diferenciar literal, punto e identificador
    def test_literal_seguido_de_punto(self):

        tokens = analizar("10V.R1;")

        tipos = [t.tipo for t in tokens]

        self.assertEqual(tipos, [
            "LITERAL",
            "PUNTO",
            "IDENTIFICADOR",
            "PUNTO_COMA",
            "EOF"
        ])

    # Reconocer operadores de dos caracteres
    def test_operadores_dobles(self):

        tokens = analizar("R1 || R2 -> R3.a;")

        tipos = [t.tipo for t in tokens]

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

    # Los operadores repetidos son tokens separados
    def test_simbolos_repetidos(self):

        tokens = analizar("++ == ;;")

        tipos = [t.tipo for t in tokens]

        self.assertEqual(tipos, [
            "OP_SERIE",
            "OP_SERIE",
            "OP_ASIGNACION",
            "OP_ASIGNACION",
            "PUNTO_COMA",
            "PUNTO_COMA",
            "EOF"
        ])

    # Comprobar saltos de linea de Windows
    def test_saltos_de_linea_windows(self):

        codigo = (
            "fuente V1 = 9V;\r\n"
            "/* comentario\r\n"
            "segunda linea */\r\n"
            "medir V1.a;"
        )

        tokens = analizar(codigo)

        medir = next(
            t for t in tokens
            if t.tipo == "KW_MEDIR"
        )

        self.assertEqual(medir.linea, 4)
        self.assertEqual(medir.columna, 1)

        errores = [
            t for t in tokens
            if t.tipo == "ERROR_LEXICO"
        ]

        self.assertEqual(len(errores), 0)

    # Comprobar recuperacion despues de E08
    def test_recuperacion_cadena(self):

        codigo = (
            'circuito "Sin cerrar\n'
            'medir R1.a;'
        )

        tokens = analizar(codigo)

        errores = [
            t for t in tokens
            if t.tipo == "ERROR_LEXICO"
        ]

        self.assertEqual(len(errores), 1)
        self.assertEqual(errores[0].valor[0], "E08")

        tipos = [t.tipo for t in tokens]

        self.assertIn("KW_MEDIR", tipos)
        self.assertEqual(tokens[-1].tipo, "EOF")


if __name__ == "__main__":
    unittest.main()
