import unittest
from unittest.mock import patch

try:
    import tkinter as tk
except ImportError:
    tk = None

from ohmex.lexer import analizar
from ohmex.parser import analizar_sintaxis
from ohmex.errores import ERRORES_LEXICOS
from ohmex.errores_sintacticos import ERRORES_SINTACTICOS

if tk is not None:
    from ohmex.interfaz import InterfazOhmex, reunir_diagnosticos


@unittest.skipIf(tk is None, "Tkinter no está instalado")
class TestDiagnosticosInterfaz(unittest.TestCase):
    def test_orden_por_ubicacion(self):
        tokens = analizar('circuito "X" { medir R1.; fuente V1 = @; }')
        datos = reunir_diagnosticos(tokens, analizar_sintaxis(tokens))
        self.assertEqual([d.codigo for d in datos], ["ES13", "E01"])
        self.assertEqual([d.tipo for d in datos], ["Sintáctico", "Léxico"])

    def test_datos_sintacticos(self):
        tokens = analizar('circuito "X" { medir R1.; }')
        dato, = reunir_diagnosticos(tokens, analizar_sintaxis(tokens))
        self.assertEqual(dato.encontrado, "PUNTO_COMA")
        self.assertEqual(dato.esperados, ("IDENTIFICADOR",))
        self.assertEqual(dato.lexema, ";")
        self.assertEqual(dato.mensaje, ERRORES_SINTACTICOS["ES13"])

    def test_conservar_errores_en_misma_posicion(self):
        tokens = analizar('circuito "X" { subcircuito F {')
        datos = reunir_diagnosticos(tokens, analizar_sintaxis(tokens))
        self.assertEqual([d.codigo for d in datos], ["ES04", "ES04"])
        self.assertEqual((datos[0].linea, datos[0].columna),
                         (datos[1].linea, datos[1].columna))


@unittest.skipIf(tk is None, "Tkinter no está instalado")
class TestInterfazOhmex(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Las pruebas gráficas necesitan una sesión de escritorio o Xvfb.
        try:
            cls.ventana = tk.Tk()
        except tk.TclError as exc:
            raise unittest.SkipTest(f"No hay pantalla disponible: {exc}")
        cls.ventana.withdraw()
        cls.addClassCleanup(cls.ventana.destroy)
        cls.app = InterfazOhmex(cls.ventana)
        cls.ventana.update()

    def setUp(self):
        self.app._poner_texto("")
        self.ventana.update()

    def ejecutar(self, codigo):
        self.app._poner_texto(codigo)
        self.ventana.update()
        self.app.analizar_codigo()
        self.ventana.update()
        return list(self.app.errores_por_fila.values())

    def comprobar_totales(self, lexicos, sintacticos):
        self.assertEqual(self.app.total_lexicos.get(), str(lexicos))
        self.assertEqual(self.app.total_sintacticos.get(), str(sintacticos))

    def test_programa_valido_y_tablas_lexicas(self):
        datos = self.ejecutar('circuito "X" { resistencia R1 = 100ohm; }')
        self.assertEqual(datos, [])
        self.comprobar_totales(0, 0)
        self.assertEqual(self.app.total_tokens.get(), "9")
        self.assertEqual(self.app.total_simbolos.get(), "3")
        self.assertIn("100", self.app.tabla_simbolos.item(
            self.app.tabla_simbolos.get_children()[-1], "values")[-1])
        self.assertIn("correcto", self.app.mensaje_estado.get())

    def test_errores_mixtos_detalle_y_navegacion(self):
        codigo = ('circuito "X" {\n    resistencia R1 = @;\n'
                  '    capacitor C1 = 100nF\n    medir R1.a;\n}')
        datos = self.ejecutar(codigo)
        self.comprobar_totales(1, 1)
        self.assertEqual([d.codigo for d in datos], ["E01", "ES09"])
        self.assertTrue(self.app.editor.tag_ranges("error_lexico"))
        self.assertTrue(self.app.editor.tag_ranges("error_sintactico"))
        fila = self.app.tabla_errores.get_children()[1]
        self.app.tabla_errores.selection_set(fila)
        self.app._mostrar_detalle_error()
        detalle = self.app.detalle_error_widget.get("1.0", "end-1c")
        self.assertIn("Token encontrado: KW_MEDIR", detalle)
        self.assertIn("Tokens esperados: PUNTO_COMA", detalle)
        self.app._ir_a_error()
        self.assertEqual(self.app.editor.index("insert"), "3.24")
        self.assertEqual(tuple(map(str, self.app.editor.tag_ranges("error_sintactico"))),
                         ("3.23", "3.24"))
        self.assertEqual(self.app.tabla_errores.item(fila, "values")[2], "Falta ;")
        self.assertIn("Detección: línea 4, columna 5", detalle)
        self.assertIn("Recuperación", self.app.mensaje_estado.get())

    def test_solo_error_lexico(self):
        datos = self.ejecutar('circuito "X" { fuente V1 = @; }')
        self.comprobar_totales(1, 0)
        self.assertEqual([d.codigo for d in datos], ["E01"])
        self.assertNotIn("correcto", self.app.mensaje_estado.get())

    def test_solo_error_sintactico(self):
        datos = self.ejecutar('circuito "X" { medir R1.; }')
        self.comprobar_totales(0, 1)
        self.assertEqual([d.codigo for d in datos], ["ES13"])
        self.assertFalse(self.app.editor.tag_ranges("error_lexico"))

    def test_error_en_eof(self):
        datos = self.ejecutar('circuito "X" {')
        self.assertEqual(datos[0].encontrado, "EOF")
        fila, = self.app.tabla_errores.get_children()
        self.app.tabla_errores.selection_set(fila)
        self.app._mostrar_detalle_error()
        self.app._ir_a_error()
        self.assertEqual(self.app.editor.index("insert"), self.app.editor.index("end-1c"))
        self.assertIn("<EOF>", self.app.detalle_error_widget.get("1.0", "end-1c"))

    def test_edicion_limpia_resultados(self):
        self.ejecutar('circuito "X" { @; medir R1.; }')
        self.app.editor.insert("end-1c", " ")
        self.ventana.update()
        self.assertFalse(self.app.resultados_actualizados)
        self.comprobar_totales("—", "—")
        self.assertFalse(self.app.tabla_errores.get_children())
        self.assertFalse(self.app.editor.tag_ranges("error_sintactico"))
        self.assertFalse(self.app.editor.tag_ranges("error_lexico"))

    def test_catalogo_completo(self):
        codigos = {self.app.tabla_catalogo.item(fila, "values")[0]
                   for fila in self.app.tabla_catalogo.get_children()}
        self.assertEqual(codigos, set(ERRORES_LEXICOS) | set(ERRORES_SINTACTICOS))
        self.assertEqual(len(codigos), 32)
        self.assertIn("E14", codigos)

    def test_fallo_parser_no_muestra_cero(self):
        with patch("ohmex.interfaz.analizar_con_ast", side_effect=RuntimeError("prueba")), \
                patch("ohmex.interfaz.messagebox.showerror") as aviso:
            self.ejecutar('circuito "X" { @; }')
        self.comprobar_totales(1, "—")
        self.assertIn("Fallo", self.app.mensaje_estado.get())
        aviso.assert_called_once()

    def test_comentario_cerrado_sin_errores(self):
        datos = self.ejecutar('circuito "X" { /* @ medir R1.; */ }')
        self.comprobar_totales(0, 0)
        self.assertEqual(datos, [])
        self.assertTrue(self.app.editor.tag_ranges("comentario"))


if __name__ == "__main__":
    unittest.main()
