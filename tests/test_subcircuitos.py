import unittest

from ohmex.lexer import analizar
from ohmex.parser import analizar_sintaxis


class TestSubcircuitos(unittest.TestCase):

    def analizar_programa(self, codigo):
        return analizar_sintaxis(analizar(codigo))

    def comprobar_error(self, codigo, esperado, token):
        errores = self.analizar_programa(codigo)
        self.assertEqual(len(errores), 1)
        self.assertEqual(errores[0].codigo, esperado)
        self.assertIn(token, errores[0].esperados)

    def test_subcircuito_vacio(self):
        codigo = 'circuito "X" { subcircuito Filtro {} }'
        self.assertEqual(self.analizar_programa(codigo), [])

    def test_subcircuitos_anidados(self):
        codigo = '''
        circuito "X" {
            subcircuito Filtro {
                subcircuito Entrada {
                    subcircuito Interno {}
                }
            }
        }
        '''
        self.assertEqual(self.analizar_programa(codigo), [])

    def test_sentencias_en_subcircuitos(self):
        codigo = '''
        circuito "X" {
            subcircuito Filtro {
                fuente V1 = 5V;
                resistencia R1 = 1kohm;
                capacitor C1 = 100nF;
                red Rc = R1 + C1;
                conectar V1.positivo -> Rc.a;
                medir C1.a;
            }
            subcircuito Salida {}
            medir R1.b;
        }
        '''
        self.assertEqual(self.analizar_programa(codigo), [])

    def test_identificador_faltante(self):
        self.comprobar_error(
            'circuito "X" { subcircuito {} }',
            'ES06', 'IDENTIFICADOR'
        )

    def test_llave_apertura_faltante(self):
        self.comprobar_error(
            'circuito "X" { subcircuito Filtro }',
            'ES03', 'LLAVE_ABRE'
        )

    def test_llave_cierre_faltante(self):
        casos = [
            ('circuito "X" { subcircuito Filtro {', 2),
            ('circuito "X" { subcircuito Filtro {}', 1),
            ('circuito "X" { subcircuito Filtro { subcircuito Interno {} }', 1)
        ]
        for codigo, cantidad in casos:
            with self.subTest(codigo=codigo):
                errores = self.analizar_programa(codigo)
                self.assertEqual(len(errores), cantidad)
                for error in errores:
                    self.assertEqual(error.codigo, 'ES04')
                    self.assertEqual(error.encontrado, 'EOF')
                    self.assertEqual(error.esperados, ('LLAVE_CIERRA',))

    def test_llave_cierre_adicional(self):
        self.comprobar_error(
            'circuito "X" { subcircuito Filtro {} }}',
            'ES10', 'EOF'
        )

    def test_instruccion_invalida_en_subcircuito(self):
        casos = [
            ('circuito "X" { subcircuito Filtro { medir R1.; } }',
             'ES13', 'IDENTIFICADOR'),
            ('circuito "X" { subcircuito Filtro {}; }',
             'ES05', 'LLAVE_CIERRA')
        ]
        for codigo, error, token in casos:
            with self.subTest(codigo=codigo):
                self.comprobar_error(codigo, error, token)


if __name__ == '__main__':
    unittest.main()
