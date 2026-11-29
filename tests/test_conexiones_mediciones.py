
import unittest

from ohmex.lexer import analizar
from ohmex.parser import analizar_sintaxis


class TestConexionesMediciones(unittest.TestCase):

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
        esperado
    ):

        errores = self.analizar_sentencia(sentencia)

        self.assertEqual(len(errores), 1)

        self.assertEqual(
            errores[0].codigo,
            codigo
        )

        self.assertEqual(
            errores[0].esperados,
            (esperado,)
        )

        return errores[0]

    # Conexiones correctas
    def test_conexiones_validas(self):

        codigo = '''
        conectar V1.positivo -> R1.a;
        conectar R1.b -> V1.negativo;
        '''

        self.assertEqual(
            self.analizar_sentencia(codigo),
            []
        )

    # Mediciones correctas
    def test_mediciones_validas(self):

        codigo = '''
        medir R1.a;
        medir V1.positivo;
        '''

        self.assertEqual(
            self.analizar_sentencia(codigo),
            []
        )

    # Diferentes tipos de instrucciones
    def test_sentencias_combinadas(self):

        codigo = '''
        fuente V1 = 9V;
        resistencia R1 = 100ohm;

        conectar V1.positivo -> R1.a;

        medir R1.a;
        '''

        self.assertEqual(
            self.analizar_sentencia(codigo),
            []
        )

    # Falta el identificador inicial
    def test_identificador_inicial_faltante(self):

        casos = [
            'conectar .positivo -> R1.a;',
            'conectar V1.positivo -> .a;',
            'medir .a;'
        ]

        for sentencia in casos:

            with self.subTest(sentencia=sentencia):

                self.comprobar_error(
                    sentencia,
                    "ES11",
                    "IDENTIFICADOR"
                )

    # Falta el punto
    def test_punto_faltante(self):

        casos = [
            'conectar V1 positivo -> R1.a;',
            'medir R1 a;'
        ]

        for sentencia in casos:

            with self.subTest(sentencia=sentencia):

                self.comprobar_error(
                    sentencia,
                    "ES12",
                    "PUNTO"
                )

    # Falta el nombre de la terminal
    def test_nombre_terminal_faltante(self):

        casos = [
            'conectar V1. -> R1.a;',
            'conectar V1.positivo -> R1.;',
            'medir R1.;'
        ]

        for sentencia in casos:

            with self.subTest(sentencia=sentencia):

                self.comprobar_error(
                    sentencia,
                    "ES13",
                    "IDENTIFICADOR"
                )

    # Falta el operador de conexion
    def test_operador_conexion_faltante(self):

        self.comprobar_error(
            'conectar V1.positivo R1.a;',
            "ES14",
            "OP_CONECTA"
        )

    # Falta el punto y coma
    def test_punto_coma_faltante(self):

        casos = [
            'conectar V1.positivo -> R1.a',
            'medir R1.a'
        ]

        for sentencia in casos:

            with self.subTest(sentencia=sentencia):

                self.comprobar_error(
                    sentencia,
                    "ES09",
                    "PUNTO_COMA"
                )

    # Comprobar solamente la estructura sintactica
    def test_terminales_sin_restriccion_de_nombre(self):

        codigo = '''
        conectar V1.hola -> R1.otra;
        medir X.cualquiera;
        '''

        self.assertEqual(
            self.analizar_sentencia(codigo),
            []
        )


if __name__ == "__main__":

    unittest.main()
