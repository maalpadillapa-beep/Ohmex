import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

try:
    import tkinter as tk
except ImportError:
    tk = None

from ohmex.analisis import analizar_programa
from ohmex.exportacion_ast import ast_a_json, ast_a_dot
from ohmex.lexer import analizar
from ohmex.parser import analizar_con_ast

if tk is not None:
    from ohmex.interfaz import InterfazOhmex


@unittest.skipIf(tk is None, "Tkinter no está instalado")
class TestInterfazAST(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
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

    def comprobar_sin_ast(self):
        self.assertIsNone(self.app.ast_actual)
        self.assertFalse(self.app.tabla_ast.get_children())
        self.assertFalse(self.app.nodos_por_fila)
        self.assertEqual(self.app.boton_ast_json.cget("state"), "disabled")
        self.assertEqual(self.app.boton_ast_dot.cget("state"), "disabled")

    def test_inicial_sin_ast(self):
        self.comprobar_sin_ast()
        self.assertIn("F5", self.app.resumen_ast.get())

    def test_filtro_rc_19_nodos(self):
        codigo = ('circuito "Filtro RC" { fuente V1 = 5V; resistencia R1 = 1kohm; '
                  'capacitor C1 = 100nF; red Rc = R1 + C1; conectar V1.positivo -> Rc.a; '
                  'conectar Rc.b -> V1.negativo; medir C1.a; }')
        self.ejecutar(codigo)
        self.assertEqual(self.app.ast_actual, analizar_programa(codigo).ast)
        raiz, = self.app.tabla_ast.get_children()
        self.assertEqual(len(self.app.tabla_ast.get_children(raiz)), 7)
        self.assertEqual(len(self.app.nodos_por_fila), 19)
        self.assertIn("19 nodos", self.app.resumen_ast.get())

    def test_precedencia_y_relaciones(self):
        self.ejecutar('circuito "X" { red Rc = R1 + R2 || R3; }')
        tabla = self.app.tabla_ast
        raiz, = tabla.get_children()
        red, = tabla.get_children(raiz)
        serie, = tabla.get_children(red)
        izq, der = tabla.get_children(serie)
        self.assertEqual(tabla.item(izq, "text"), "izquierda: Identificador: R1")
        self.assertEqual(tabla.item(der, "text"), "derecha: OperacionBinaria: ||")
        self.assertEqual(len(tabla.get_children(der)), 2)

    def test_subcircuito_y_expandir_contraer(self):
        self.ejecutar('circuito "X" { subcircuito A { subcircuito B { medir R1.a; } } }')
        tabla = self.app.tabla_ast
        ramas = [f for f in self.app.nodos_por_fila if tabla.get_children(f)]
        self.app.boton_ast_contraer.invoke()
        self.assertTrue(all(not tabla.item(f, "open") for f in ramas))
        self.app.boton_ast_expandir.invoke()
        self.assertTrue(all(tabla.item(f, "open") for f in ramas))
        self.assertEqual(len(self.app.nodos_por_fila), 5)

    def test_detalle_y_navegacion(self):
        self.ejecutar('circuito "X" {\n    red Rc = R1 + R2;\n}')
        fila = next(f for f,n in self.app.nodos_por_fila.items() if n.tipo == "OperacionBinaria")
        self.app.tabla_ast.selection_set(fila)
        self.app._mostrar_detalle_ast()
        self.assertIn("operador: +", self.app.detalle_ast_widget.get("1.0", "end-1c"))
        self.app._ir_a_nodo_ast()
        self.assertEqual(self.app.editor.index("insert"), "2.16")
        self.assertEqual(self.app.tabla_ast.item(fila, "values"), ("2", "17"))

    def test_programa_vacio(self):
        self.ejecutar('circuito "X" {}')
        self.assertEqual(len(self.app.nodos_por_fila), 1)
        self.assertEqual(self.app.boton_ast_json.cget("state"), "normal")

    def test_errores_lexicos_sintacticos_y_mixtos(self):
        for codigo, totales in [
            ('circuito "X" { fuente V1 = @; }', ("1", "0")),
            ('circuito "X" { medir R1.a }', ("0", "1")),
            ('circuito "X" { fuente V1 = @; medir R1.a }', ("1", "1")),
        ]:
            with self.subTest(codigo=codigo):
                self.ejecutar('circuito "X" {}')
                self.ejecutar(codigo)
                self.comprobar_sin_ast()
                self.assertEqual((self.app.total_lexicos.get(), self.app.total_sintacticos.get()), totales)
                self.assertEqual(self.app.pestanas.select(), str(self.app.tab_errores))

    def test_editar_invalida_ast(self):
        self.ejecutar('circuito "X" {}')
        self.app.editor.insert("end-1c", " ")
        self.ventana.update()
        self.comprobar_sin_ast()
        with patch("ohmex.interfaz.filedialog.asksaveasfilename") as dialogo:
            self.assertFalse(self.app._exportar_ast("json"))
            dialogo.assert_not_called()

    def test_exportacion_json_y_dot(self):
        self.ejecutar('circuito "X" { red Rc = R1 || R2; }')
        with tempfile.TemporaryDirectory() as d:
            for formato, convertir in [("json", ast_a_json), ("dot", ast_a_dot)]:
                ruta = Path(d) / ("ast." + formato)
                with patch("ohmex.interfaz.filedialog.asksaveasfilename", return_value=str(ruta)):
                    self.assertTrue(self.app._exportar_ast(formato))
                self.assertEqual(ruta.read_text(encoding="utf-8"), convertir(self.app.ast_actual))

    def test_cancelar_exportacion(self):
        self.ejecutar('circuito "X" {}')
        with patch("ohmex.interfaz.filedialog.asksaveasfilename", return_value=""), \
                patch("ohmex.interfaz.exportar_json") as exportador:
            self.assertFalse(self.app._exportar_ast("json"))
            exportador.assert_not_called()

    def test_extension_incorrecta_y_fallo_escritura(self):
        self.ejecutar('circuito "X" {}')
        with tempfile.TemporaryDirectory() as d, patch("ohmex.interfaz.messagebox.showerror") as aviso:
            ruta = Path(d) / "ast.txt"
            with patch("ohmex.interfaz.filedialog.asksaveasfilename", return_value=str(ruta)):
                self.assertFalse(self.app._exportar_ast("json"))
            self.assertFalse(ruta.exists())
            with patch("ohmex.interfaz.filedialog.asksaveasfilename", return_value=str(Path(d)/"falta"/"ast.json")):
                self.assertFalse(self.app._exportar_ast("json"))
            self.assertEqual(aviso.call_count, 2)

    def test_proteger_fuente(self):
        self.ejecutar('circuito "X" {}')
        with tempfile.TemporaryDirectory() as d:
            ruta = Path(d)/"fuente.ohmex"
            ruta.write_text('circuito "X" {}', encoding="utf-8")
            self.app.archivo_actual = ruta
            with patch("ohmex.interfaz.filedialog.asksaveasfilename", return_value=str(ruta)), \
                    patch("ohmex.interfaz.messagebox.showerror") as aviso:
                self.assertFalse(self.app._exportar_ast("json"))
                aviso.assert_called_once()
            self.assertEqual(ruta.read_text(encoding="utf-8"), 'circuito "X" {}')

    def test_un_analisis_por_fase_y_sin_reanalizar_exportacion(self):
        with patch("ohmex.interfaz.analizar", wraps=analizar) as lexer, \
                patch("ohmex.interfaz.analizar_con_ast", wraps=analizar_con_ast) as parser:
            self.ejecutar('circuito "X" {}')
            with tempfile.TemporaryDirectory() as d, patch("ohmex.interfaz.filedialog.asksaveasfilename", return_value=str(Path(d)/"ast.json")):
                self.assertTrue(self.app._exportar_ast("json"))
            lexer.assert_called_once()
            parser.assert_called_once()

    def test_fallo_parser_invalida_ast_y_conserva_lexer(self):
        self.ejecutar('circuito "X" {}')
        with patch("ohmex.interfaz.analizar_con_ast", side_effect=RuntimeError("prueba")), \
                patch("ohmex.interfaz.messagebox.showerror"):
            self.ejecutar('circuito "X" { @; }')
        self.comprobar_sin_ast()
        self.assertEqual(self.app.total_lexicos.get(), "1")
        self.assertEqual(self.app.total_sintacticos.get(), "—")


if __name__ == "__main__":
    unittest.main()
