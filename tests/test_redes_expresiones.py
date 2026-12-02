
import unittest

from ohmex.lexer import analizar
from ohmex.parser import analizar_sintaxis


class TestRedesExpresiones(unittest.TestCase):

    # Funcion auxiliar para analizar una sentencia
    def analizar_sentencia(self, sentencia):

        codigo = (
            'circuito "X" { '
            + sentencia
            + ' }'
        )

        return analizar_sintaxis(
            analizar(codigo)
        )

    # Funcion auxiliar para comprobar errores
    def comprobar_error(
        self,
        sentencia,
        codigo,
        esperados
    ):

        errores = self.analizar_sentencia(sentencia)

        self.assertEqual(len(errores), 1)

        self.assertEqual(
            errores[0].codigo,
            codigo
        )

        self.assertEqual(
            errores[0].esperados,
            esperados
        )

        return errores[0]

    # Red con un solo identificador
    def test_red_simple(self):

        self.assertEqual(
            self.analizar_sentencia(
                'red Rc = R1;'
            ),
            []
        )

    # Expresiones en serie
    def test_serie(self):

        self.assertEqual(
            self.analizar_sentencia(
                'red Rc = R1 + R2 + R3;'
            ),
            []
        )

    # Expresiones en paralelo
    def test_paralelo(self):

        self.assertEqual(
            self.analizar_sentencia(
                'red Rc = R1 || R2 || R3;'
            ),
            []
        )

    # Combinacion de operadores
    def test_expresiones_mixtas(self):

        casos = [
            'R1 + R2 || R3',
            'R1 || R2 + R3',
            'R1 || R2 + R3 || R4'
        ]

        for expresion in casos:

            with self.subTest(expresion=expresion):

                self.assertEqual(
                    self.analizar_sentencia(
                        f'red Rc = {expresion};'
                    ),
                    []
                )

    # Expresiones con parentesis
    def test_parentesis_anidados(self):

        casos = [
            '(R1 + R2) || R3',
            'R1 + (R2 || R3)',
            '((R1))',
            'R1 + (R2 || (R3 + R4))'
        ]

        for expresion in casos:

            with self.subTest(expresion=expresion):

                self.assertEqual(
                    self.analizar_sentencia(
                        f'red Rc = {expresion};'
                    ),
                    []
                )

    # Combinar los tipos de sentencias implementados
    def test_sentencias_combinadas(self):

        codigo = '''
        fuente V1 = 5V;
        resistencia R1 = 1kohm;
        capacitor C1 = 100nF;

        red Rc = R1 + C1;

        conectar V1.positivo -> Rc.a;

        medir C1.a;
        '''

        self.assertEqual(
            self.analizar_sentencia(codigo),
            []
        )

    # Falta el identificador de la red
    def test_identificador_faltante(self):

        self.comprobar_error(
            'red = R1;',
            "ES06",
            ("IDENTIFICADOR",)
        )

    # Falta el operador de asignacion
    def test_asignacion_faltante(self):

        self.comprobar_error(
            'red Rc R1;',
            "ES07",
            ("OP_ASIGNACION",)
        )

    # Factores incorrectos o faltantes
    def test_factor_invalido(self):

        casos = [
            '',
            '+ R1',
            'R1 +',
            'R1 ||',
            'R1 + || R2',
            '()',
            '100ohm'
        ]

        for expresion in casos:

            with self.subTest(expresion=expresion):

                self.comprobar_error(
                    f'red Rc = {expresion};',
                    "ES15",
                    (
                        "IDENTIFICADOR",
                        "PAR_ABRE"
                    )
                )

    # Falta el parentesis de cierre
    def test_parentesis_cierre_faltante(self):

        self.comprobar_error(
            'red Rc = (R1 + R2;',
            "ES16",
            ("PAR_CIERRA",)
        )

    # Falta un operador entre dos elementos
    def test_operador_faltante(self):

        casos = [
            'R1 R2',
            'R1 (R2)',
            'R1 || R2 R3'
        ]

        for expresion in casos:

            with self.subTest(expresion=expresion):

                # Fuera de parentesis, ')' no es un final valido.
                self.comprobar_error(
                    f'red Rc = {expresion};',
                    "ES17",
                    (
                        "OP_SERIE",
                        "OP_PARALELO",
                        "PUNTO_COMA"
                    )
                )

    # Falta el punto y coma
    def test_punto_coma_faltante(self):

        casos = [
            'red Rc = R1 + R2',
            'red Rc = (R1 || R2) medir R1.a;'
        ]

        for sentencia in casos:

            with self.subTest(sentencia=sentencia):

                self.comprobar_error(
                    sentencia,
                    "ES09",
                    ("PUNTO_COMA",)
                )


if __name__ == "__main__":

    unittest.main()
