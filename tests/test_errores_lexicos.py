
import unittest

from ohmex.lexer import analizar


class TestErroresLexicos(unittest.TestCase):

    # Comprobar los 14 errores del documento
    def test_todos_los_errores(self):

        casos = {
            "E01": "@",
            "E02": "_R1",
            "E03": "10",
            "E04": "4.",
            "E05": "5.5.2V",
            "E06": "12W",
            "E07": "10xF",
            "E08": '"Filtro RC',
            "E09": "/* comentario sin cerrar",
            "E10": "|",
            "E11": "-",
            "E12": "[",
            "E13": "3,5V",
            "E14": "resiste"
        }

        for codigo_error, lexema in casos.items():

            with self.subTest(error=codigo_error):

                tokens = analizar(lexema)

                errores = [
                    token for token in tokens
                    if token.tipo == "ERROR_LEXICO"
                ]

                self.assertEqual(len(errores), 1)

                error = errores[0]

                self.assertEqual(error.valor[0], codigo_error)
                self.assertEqual(error.lexema, lexema)
                self.assertEqual(error.linea, 1)
                self.assertEqual(error.columna, 1)

                self.assertEqual(tokens[-1].tipo, "EOF")

    # Probar el ejemplo de la Fase 5 del documento
    def test_ejemplo_del_documento(self):

        codigo = (
            'circuito "Prueba" {\n'
            '    fuente V1 = 12W;\n'
            '    resistencia _R1 = 4.7kohm;\n'
            '    red Rcarga = R1 | R2;\n'
            '    medir R1.a;\n'
            '}\n'
        )

        tokens = analizar(codigo)

        encontrados = [
            (token.valor[0], token.lexema,
             token.linea, token.columna)
            for token in tokens
            if token.tipo == "ERROR_LEXICO"
        ]

        esperados = [
            ("E06", "12W", 2, 17),
            ("E02", "_R1", 3, 17),
            ("E10", "|", 4, 21)
        ]

        self.assertEqual(encontrados, esperados)

        # Comprobar que el analizador continua
        tipos = [token.tipo for token in tokens]

        self.assertIn("KW_MEDIR", tipos)
        self.assertEqual(tokens[-1].tipo, "EOF")

    # Comprobar la recuperacion de comentarios
    def test_comentario_sin_cerrar(self):

        codigo = (
            "fuente V1 = 9V;\n"
            "/* comentario sin cerrar\n"
            "resistencia R1 = 10kohm;\n"
            "medir R1.a;"
        )

        tokens = analizar(codigo)

        errores = [
            token for token in tokens
            if token.tipo == "ERROR_LEXICO"
        ]

        self.assertEqual(len(errores), 1)
        self.assertEqual(errores[0].valor[0], "E09")

        # Las instrucciones dentro del comentario
        # no deben convertirse en tokens
        tipos = [token.tipo for token in tokens]

        self.assertNotIn("KW_RESISTENCIA", tipos)
        self.assertNotIn("KW_MEDIR", tipos)

        self.assertEqual(tokens[-1].tipo, "EOF")

    # Comprobar que el codigo correcto no genera errores
    def test_circuito_valido(self):

        codigo = (
            'circuito "Filtro RC" {\n'
            '    fuente V1 = 5V;\n'
            '    resistencia R1 = 1kohm;\n'
            '    capacitor C1 = 100nF;\n'
            '    red Rc = R1 + C1;\n'
            '    conectar V1.positivo -> Rc.a;\n'
            '    conectar Rc.b -> V1.negativo;\n'
            '    medir C1.a;\n'
            '}\n'
        )

        tokens = analizar(codigo)

        errores = [
            token for token in tokens
            if token.tipo == "ERROR_LEXICO"
        ]

        self.assertEqual(len(errores), 0)
        self.assertEqual(tokens[-1].tipo, "EOF")


if __name__ == "__main__":
    unittest.main()
