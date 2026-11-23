"""Interfaz del analizador léxico Ohmex (solo biblioteca estándar)."""

from collections import OrderedDict
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from ohmex.errores import ERRORES_LEXICOS
from ohmex.lexer import analizar


RAIZ_PROYECTO = Path(__file__).resolve().parent.parent
CARPETA_EJEMPLOS = RAIZ_PROYECTO / "ejemplos"

# Colores de la interfaz
FONDO = "#0b1220"
PANEL = "#111c2e"
EDITOR = "#0f172a"
ENCABEZADO = "#1e293b"
TEXTO = "#e2e8f0"
SECUNDARIO = "#94a3b8"
AZUL = "#2563eb"
VERDE = "#22c55e"
ROJO = "#fb7185"


class InterfazOhmex:
    def __init__(self, ventana: tk.Tk):
        self.ventana = ventana
        self.ventana.title("Ohmex | Analizador léxico")
        self.ventana.geometry("1360x820")
        self.ventana.minsize(1000, 620)
        self.ventana.configure(bg=FONDO)

        self.archivo_actual: Path | None = None
        self.hay_cambios = False
        self.ruta_visible = tk.StringVar(value="Archivo sin guardar")
        self.mensaje_estado = tk.StringVar(value="Listo para analizar")
        self.total_tokens = tk.StringVar(value="0")
        self.total_simbolos = tk.StringVar(value="0")
        self.total_errores = tk.StringVar(value="0")
        self.detalle_error = tk.StringVar(
            value="Selecciona un error para ver todos sus datos."
        )
        self.errores_por_fila = {}

        self._configurar_estilos()
        self._crear_interfaz()
        self._configurar_atajos()
        self._llenar_catalogo_errores()
        self.ventana.protocol("WM_DELETE_WINDOW", self.cerrar)

        ejemplo = CARPETA_EJEMPLOS / "filtro_rc.ohmex"
        if ejemplo.is_file():
            self._cargar_archivo(ejemplo)

    def _configurar_estilos(self):
        estilo = ttk.Style()
        estilo.theme_use("clam")
        estilo.configure("Panel.TFrame", background=PANEL)
        estilo.configure("Fondo.TFrame", background=FONDO)
        estilo.configure(
            "Resultados.TNotebook", background=PANEL, borderwidth=0
        )
        estilo.configure(
            "Resultados.TNotebook.Tab", background=ENCABEZADO,
            foreground=SECUNDARIO, padding=(12, 9), font=("Segoe UI", 10)
        )
        estilo.map(
            "Resultados.TNotebook.Tab",
            background=[("selected", AZUL)],
            foreground=[("selected", "#ffffff")]
        )
        estilo.configure(
            "Datos.Treeview", background=EDITOR, fieldbackground=EDITOR,
            foreground=TEXTO, rowheight=27, borderwidth=0,
            font=("Consolas", 10)
        )
        estilo.configure(
            "Datos.Treeview.Heading", background=ENCABEZADO,
            foreground=TEXTO, relief="flat", font=("Segoe UI", 10, "bold")
        )
        estilo.map(
            "Datos.Treeview", background=[("selected", AZUL)],
            foreground=[("selected", "#ffffff")]
        )
        estilo.map(
            "Datos.Treeview.Heading", background=[("active", "#334155")]
        )

    def _crear_boton(self, padre, texto, accion, principal=False):
        return tk.Button(
            padre, text=texto, command=accion,
            font=("Segoe UI", 10, "bold" if principal else "normal"),
            bg=AZUL if principal else ENCABEZADO,
            fg="#ffffff" if principal else TEXTO,
            activebackground="#1d4ed8" if principal else "#334155",
            activeforeground="#ffffff", bd=0, padx=12, pady=9,
            cursor="hand2"
        )

    def _crear_interfaz(self):
        cabecera = tk.Frame(self.ventana, bg=FONDO, padx=18, pady=10)
        cabecera.pack(fill="x")
        tk.Label(
            cabecera, text="OHMEX", bg=FONDO, fg=TEXTO,
            font=("Segoe UI", 23, "bold")
        ).pack(side="left")
        tk.Label(
            cabecera, text="  |  Analizador léxico", bg=FONDO,
            fg=SECUNDARIO, font=("Segoe UI", 12)
        ).pack(side="left", pady=(8, 0))

        herramientas = tk.Frame(self.ventana, bg=FONDO, padx=18, pady=4)
        herramientas.pack(fill="x")
        acciones = [
            ("Nuevo", self.nuevo),
            ("Abrir .ohmex", self.abrir),
            ("Guardar", self.guardar),
            ("Guardar como", self.guardar_como),
            ("Ejemplo válido", lambda: self.cargar_ejemplo("filtro_rc.ohmex")),
            ("Ejemplo con errores", lambda: self.cargar_ejemplo("prueba_errores.ohmex")),
        ]
        for titulo, accion in acciones:
            self._crear_boton(herramientas, titulo, accion).pack(
                side="left", padx=(0, 7)
            )
        self._crear_boton(
            herramientas, "Analizar  (F5)", self.analizar_codigo, principal=True
        ).pack(side="right")

        cuerpo = tk.PanedWindow(
            self.ventana, orient="horizontal", bg=FONDO,
            sashwidth=7, sashrelief="flat", bd=0
        )
        cuerpo.pack(fill="both", expand=True, padx=18, pady=(10, 8))

        panel_editor = tk.Frame(cuerpo, bg=PANEL, padx=12, pady=12)
        panel_resultados = tk.Frame(cuerpo, bg=PANEL, padx=12, pady=12)
        cuerpo.add(panel_editor, minsize=350, stretch="always")
        cuerpo.add(panel_resultados, minsize=550, stretch="always")

        tk.Label(
            panel_editor, text="CÓDIGO FUENTE", bg=PANEL, fg=TEXTO,
            font=("Segoe UI", 11, "bold")
        ).pack(anchor="w")
        tk.Label(
            panel_editor, textvariable=self.ruta_visible, bg=PANEL,
            fg=SECUNDARIO, anchor="w", font=("Segoe UI", 9)
        ).pack(fill="x", pady=(2, 10))

        caja_texto = tk.Frame(panel_editor, bg=EDITOR)
        caja_texto.pack(fill="both", expand=True)
        scroll_codigo = ttk.Scrollbar(caja_texto, orient="vertical")
        scroll_codigo.pack(side="right", fill="y")
        self.editor = tk.Text(
            caja_texto, wrap="none", undo=True, bg=EDITOR, fg=TEXTO,
            insertbackground="#ffffff", selectbackground=AZUL,
            font=("Consolas", 12), bd=0, padx=12, pady=10,
            spacing1=3, tabs=("32p",),
            yscrollcommand=scroll_codigo.set
        )
        self.editor.pack(side="left", fill="both", expand=True)
        scroll_codigo.config(command=self.editor.yview)
        self.editor.bind("<<Modified>>", self._editor_modificado)
        tk.Label(
            panel_editor,
            text="Ctrl+O: abrir   Ctrl+S: guardar   Ctrl+N: nuevo   F5: analizar",
            bg=PANEL, fg=SECUNDARIO, font=("Segoe UI", 9)
        ).pack(anchor="w", pady=(10, 0))

        tk.Label(
            panel_resultados, text="RESULTADOS DEL ANÁLISIS", bg=PANEL,
            fg=TEXTO, font=("Segoe UI", 11, "bold")
        ).pack(anchor="w", pady=(0, 10))

        indicadores = tk.Frame(panel_resultados, bg=PANEL)
        indicadores.pack(fill="x", pady=(0, 12))
        for etiqueta, variable in [
            ("Tokens válidos", self.total_tokens),
            ("Símbolos únicos", self.total_simbolos),
            ("Errores", self.total_errores),
        ]:
            tarjeta = tk.Frame(indicadores, bg=ENCABEZADO, padx=12, pady=9)
            tarjeta.pack(side="left", expand=True, fill="x", padx=(0, 8))
            tk.Label(
                tarjeta, text=etiqueta, bg=ENCABEZADO, fg=SECUNDARIO,
                font=("Segoe UI", 9)
            ).pack(anchor="w")
            tk.Label(
                tarjeta, textvariable=variable, bg=ENCABEZADO, fg=TEXTO,
                font=("Segoe UI", 17, "bold")
            ).pack(anchor="w")

        self.pestanas = ttk.Notebook(
            panel_resultados, style="Resultados.TNotebook"
        )
        self.pestanas.pack(fill="both", expand=True)

        tab_tokens = ttk.Frame(self.pestanas, style="Panel.TFrame")
        tab_simbolos = ttk.Frame(self.pestanas, style="Panel.TFrame")
        tab_encontrados = ttk.Frame(self.pestanas, style="Panel.TFrame")
        tab_catalogo = ttk.Frame(self.pestanas, style="Panel.TFrame")
        self.pestanas.add(tab_tokens, text="Tokens")
        self.pestanas.add(tab_simbolos, text="Símbolos")
        self.pestanas.add(tab_encontrados, text="Errores encontrados")
        self.pestanas.add(tab_catalogo, text="Catálogo E01–E13")
        self.tab_errores = tab_encontrados

        self.tabla_tokens = self._crear_tabla(tab_tokens, [
            ("linea", "Línea", 65), ("columna", "Columna", 78),
            ("tipo", "Token", 175), ("lexema", "Lexema", 175),
            ("valor", "Valor", 200),
        ])
        self.tabla_simbolos = self._crear_tabla(tab_simbolos, [
            ("lexema", "Símbolo / constante", 170),
            ("categoria", "Categoría", 130),
            ("linea", "1.ª línea", 80),
            ("columna", "Columna", 75),
            ("usos", "Apariciones", 95),
            ("valor", "Valor léxico", 180),
        ])

        tk.Label(
            tab_simbolos,
            text="Tabla preliminar: identificadores, literales y cadenas; "
                 "no asigna tipos ni relaciones semánticas.",
            bg=PANEL, fg=SECUNDARIO, font=("Segoe UI", 9),
            anchor="w", justify="left", wraplength=600
        ).pack(side="bottom", fill="x", pady=(8, 0))
        self.tabla_errores = self._crear_tabla(tab_encontrados, [
            ("codigo", "Código", 70), ("lexema", "Lexema", 175),
            ("linea", "Línea", 65), ("columna", "Columna", 75),
            ("mensaje", "Descripción", 350),
        ])
        self.tabla_errores.bind(
            "<<TreeviewSelect>>", self._mostrar_detalle_error
        )
        tk.Label(
            tab_encontrados, textvariable=self.detalle_error,
            bg=PANEL, fg=TEXTO, justify="left", anchor="w",
            font=("Segoe UI", 10), wraplength=630
        ).pack(side="bottom", fill="x", pady=(8, 0))
        self.tabla_catalogo = self._crear_tabla(tab_catalogo, [
            ("codigo", "Código", 80),
            ("descripcion", "Descripción del error", 600),
        ])

        pie = tk.Frame(self.ventana, bg=ENCABEZADO, padx=18, pady=9)
        pie.pack(fill="x")
        self.estado_label = tk.Label(
            pie, textvariable=self.mensaje_estado,
            bg=ENCABEZADO, fg=SECUNDARIO,
            anchor="w", font=("Segoe UI", 10)
        )
        self.estado_label.pack(fill="x")

    def _crear_tabla(self, padre, definiciones):
        contenedor = tk.Frame(padre, bg=PANEL)
        contenedor.pack(side="top", fill="both", expand=True)
        columnas = [identificador for identificador, _, _ in definiciones]
        tabla = ttk.Treeview(
            contenedor, columns=columnas, show="headings",
            style="Datos.Treeview", selectmode="browse"
        )
        for identificador, titulo, ancho in definiciones:
            tabla.heading(identificador, text=titulo)
            tabla.column(
                identificador, width=ancho, minwidth=60,
                stretch=False, anchor="w"
            )
        scroll_y = ttk.Scrollbar(
            contenedor, orient="vertical", command=tabla.yview
        )
        scroll_x = ttk.Scrollbar(
            contenedor, orient="horizontal", command=tabla.xview
        )
        tabla.configure(
            yscrollcommand=scroll_y.set, xscrollcommand=scroll_x.set
        )
        contenedor.grid_rowconfigure(0, weight=1)
        contenedor.grid_columnconfigure(0, weight=1)
        tabla.grid(row=0, column=0, sticky="nsew")
        scroll_y.grid(row=0, column=1, sticky="ns")
        scroll_x.grid(row=1, column=0, sticky="ew")
        return tabla

    def _configurar_atajos(self):
        self.ventana.bind_all("<Control-n>", lambda e: self._atajo(self.nuevo))
        self.ventana.bind_all("<Control-o>", lambda e: self._atajo(self.abrir))
        self.ventana.bind_all("<Control-s>", lambda e: self._atajo(self.guardar))
        self.ventana.bind_all(
            "<F5>", lambda e: self._atajo(self.analizar_codigo)
        )

    @staticmethod
    def _atajo(accion):
        accion()
        return "break"

    def _editor_modificado(self, _evento=None):
        if self.editor.edit_modified():
            self.hay_cambios = True
            self._actualizar_titulo()
            self.editor.edit_modified(False)

    def _actualizar_titulo(self):
        nombre = self.archivo_actual.name if self.archivo_actual else "Sin título"
        marca = " *" if self.hay_cambios else ""
        self.ventana.title(f"Ohmex | {nombre}{marca}")
        self.ruta_visible.set(
            (str(self.archivo_actual) if self.archivo_actual else "Archivo sin guardar")
            + marca
        )

    def _confirmar_cambios(self):
        if not self.hay_cambios:
            return True
        respuesta = messagebox.askyesnocancel(
            "Cambios sin guardar", "¿Deseas guardar los cambios antes de continuar?"
        )
        if respuesta is None:
            return False
        if respuesta:
            return self.guardar()
        return True

    def _poner_texto(self, contenido, ruta=None):
        self.editor.delete("1.0", "end")
        self.editor.insert("1.0", contenido)
        self.editor.edit_modified(False)
        self.archivo_actual = ruta
        self.hay_cambios = False
        self._actualizar_titulo()
        self._limpiar_resultados()
        self.mensaje_estado.set("Archivo cargado. Presiona Analizar (F5).")
        self.estado_label.configure(fg=SECUNDARIO)

    def _cargar_archivo(self, ruta):
        try:
            contenido = ruta.read_text(encoding="utf-8-sig")
        except (OSError, UnicodeError) as exc:
            messagebox.showerror("No se pudo abrir", str(exc))
            return False
        self._poner_texto(contenido, ruta)
        return True

    def nuevo(self):
        if self._confirmar_cambios():
            self._poner_texto("")

    def abrir(self):
        if not self._confirmar_cambios():
            return
        nombre = filedialog.askopenfilename(
            title="Abrir archivo Ohmex", initialdir=CARPETA_EJEMPLOS,
            filetypes=[("Archivos Ohmex", "*.ohmex"), ("Todos", "*.*")]
        )
        if nombre:
            self._cargar_archivo(Path(nombre))

    def cargar_ejemplo(self, nombre):
        if not self._confirmar_cambios():
            return
        ruta = CARPETA_EJEMPLOS / nombre
        if not ruta.is_file():
            messagebox.showerror(
                "Ejemplo no encontrado", f"No existe el archivo:\n{ruta}"
            )
            return
        self._cargar_archivo(ruta)

    def guardar(self):
        if self.archivo_actual is None:
            return self.guardar_como()
        try:
            self.archivo_actual.write_text(
                self.editor.get("1.0", "end-1c"), encoding="utf-8"
            )
        except OSError as exc:
            messagebox.showerror("No se pudo guardar", str(exc))
            return False
        self.hay_cambios = False
        self.editor.edit_modified(False)
        self._actualizar_titulo()
        self.mensaje_estado.set("Archivo guardado correctamente.")
        return True

    def guardar_como(self):
        nombre = filedialog.asksaveasfilename(
            title="Guardar programa Ohmex", initialdir=CARPETA_EJEMPLOS,
            defaultextension=".ohmex",
            filetypes=[("Archivos Ohmex", "*.ohmex")]
        )
        if not nombre:
            return False
        ruta = Path(nombre)
        if ruta.suffix.lower() != ".ohmex":
            messagebox.showerror(
                "Extensión incorrecta", "El archivo debe terminar en .ohmex"
            )
            return False
        self.archivo_actual = ruta
        return self.guardar()

    def _llenar_catalogo_errores(self):
        for codigo, descripcion in sorted(ERRORES_LEXICOS.items()):
            self.tabla_catalogo.insert(
                "", "end", values=(codigo, descripcion)
            )

    @staticmethod
    def _vaciar(tabla):
        for elemento in tabla.get_children():
            tabla.delete(elemento)

    def _limpiar_resultados(self):
        for tabla in (
            self.tabla_tokens, self.tabla_simbolos, self.tabla_errores
        ):
            self._vaciar(tabla)
        self.errores_por_fila.clear()
        self.total_tokens.set("0")
        self.total_simbolos.set("0")
        self.total_errores.set("0")
        self.detalle_error.set(
            "Selecciona un error para ver todos sus datos."
        )

    def analizar_codigo(self):
        codigo = self.editor.get("1.0", "end-1c")
        self._limpiar_resultados()
        try:
            tokens = analizar(codigo)
        except Exception as exc:
            self.mensaje_estado.set("El analizador encontró un fallo de ejecución.")
            self.estado_label.configure(fg=ROJO)
            messagebox.showerror(
                "Error de ejecución", f"El lexer no pudo analizar el texto:\n{exc}"
            )
            return

        simbolos = OrderedDict()
        errores = 0
        validos = 0
        for token in tokens:
            if token.tipo == "ERROR_LEXICO":
                codigo_error, lexema, mensaje, linea, columna = token.valor
                fila = self.tabla_errores.insert(
                    "", "end", values=(
                        codigo_error, repr(lexema), linea, columna, mensaje
                    )
                )
                self.errores_por_fila[fila] = (
                    codigo_error, lexema, mensaje, linea, columna
                )
                errores += 1
                continue

            self.tabla_tokens.insert("", "end", values=(
                token.linea, token.columna, token.tipo,
                repr(token.lexema), repr(token.valor)
            ))
            if token.tipo != "EOF":
                validos += 1

            # Tabla léxica preliminar, sin inferir tipo de componente.
            if token.tipo in {"IDENTIFICADOR", "LITERAL", "CADENA"}:
                clave = (token.tipo, token.lexema)
                if clave not in simbolos:
                    simbolos[clave] = [
                        token.linea, token.columna, 0, repr(token.valor)
                    ]
                simbolos[clave][2] += 1

        for (categoria, lexema), (linea, columna, usos, valor) in simbolos.items():
            self.tabla_simbolos.insert("", "end", values=(
                repr(lexema), categoria, linea, columna, usos, valor
            ))

        self.total_tokens.set(str(validos))
        self.total_simbolos.set(str(len(simbolos)))
        self.total_errores.set(str(errores))
        self.pestanas.select(
            self.tab_errores if errores else self.tabla_tokens.master.master
        )
        if errores:
            self.mensaje_estado.set(
                f"Análisis finalizado: {errores} error(es) léxico(s). "
                "Consulta 'Errores encontrados'."
            )
            self.estado_label.configure(fg=ROJO)
        else:
            self.mensaje_estado.set(
                f"Análisis léxico correcto: {validos} tokens válidos (sin EOF)."
            )
            self.estado_label.configure(fg=VERDE)

    def _mostrar_detalle_error(self, _evento=None):
        seleccion = self.tabla_errores.selection()
        if not seleccion:
            return
        datos = self.errores_por_fila.get(seleccion[0])
        if datos:
            codigo, lexema, mensaje, linea, columna = datos
            self.detalle_error.set(
                f"{codigo} | Línea {linea}, columna {columna} | "
                f"Lexema: {lexema!r}\n{mensaje}"
            )

    def cerrar(self):
        if self._confirmar_cambios():
            self.ventana.destroy()


def main():
    ventana = tk.Tk()
    InterfazOhmex(ventana)
    ventana.mainloop()


if __name__ == "__main__":
    main()
