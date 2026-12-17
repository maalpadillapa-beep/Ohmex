import unittest

try:
    import tkinter as tk
    from ohmex.interfaz_nueva import EstudioOhmex
except ImportError:
    tk = None


@unittest.skipIf(tk is None, 'Tkinter no está instalado')
class TestInterfazNuevaReservadas(unittest.TestCase):
    def test_pestanas_y_errores(self):
        try:
            ventana = tk.Tk()
        except tk.TclError as exc:
            self.skipTest(str(exc))
        self.addCleanup(ventana.destroy)
        ventana.withdraw()
        app = EstudioOhmex(ventana)
        app._poner_texto('circuito "X" { resiste R1 = 100ohm; medir R1.a; }')
        app.analizar_ahora()
        self.assertEqual(list(app.pestanas), ['Flujo', 'Tabla de símbolos', 'AST', 'Catálogo'])
        self.assertEqual(tuple(app.tabla_tokens['columns']), ('pos', 'tipo', 'lexema', 'valor'))
        self.assertEqual(len(app.tabla_tokens.get_children()), len(app.tokens))
        self.assertEqual([e['codigo'] for e in app.errores], ['E14'])
        self.assertEqual([e['codigo'] for e in app.errores_sint], ['ES05'])
        self.assertEqual(len(app.tabla_problemas.get_children()), 2)
        app.mostrar_vista('Tabla de símbolos')
        app.cambiar_tema()
        ventana.update()
        self.assertEqual(app._vista_actual, 'Tabla de símbolos')
        self.assertIsNone(app.fallo_parser)
