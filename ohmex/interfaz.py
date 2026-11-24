"""Interfaz del analizador léxico Ohmex. Utiliza solo la biblioteca estándar."""

from collections import OrderedDict
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from ohmex.errores import ERRORES_LEXICOS
from ohmex.lexer import analizar


RAIZ_PROYECTO = Path(__file__).resolve().parent.parent
CARPETA_EJEMPLOS = RAIZ_PROYECTO / "ejemplos"

# Paleta de colores
FONDO = "#0b1220"
PANEL = "#111c2e"
EDITOR = "#0f172a"
ENCABEZADO = "#1e293b"
BARRA_LINEAS = "#172235"
TEXTO = "#e2e8f0"
SECUNDARIO = "#94a3b8"
AZUL = "#2563eb"
VERDE = "#22c55e"
ROJO = "#fb7185"
FONDO_ERROR = "#522433"
FONDO_ERROR_ACTIVO = "#9f1239"
COLOR_COMENTARIOS = "#7ca99b"

# Sugerencias orientativas (no constituyen análisis sintáctico).
# Nombre legible de cada prefijo usado por los literales del lexer.
NOMBRES_PREFIJOS = {
    "p": "pico", "n": "nano", "u": "micro", "µ": "micro",
    "m": "mili", "k": "kilo", "M": "mega", "G": "giga",
}

SUGERENCIAS = {
    "E01": "Revisa el carácter indicado y elimínalo si no pertenece al lenguaje.",
    "E02": "El identificador debe comenzar con una letra; revisa su primer carácter.",
    "E03": "Agrega una unidad permitida, como V, A, ohm, F, H o Hz.",
    "E04": "Escribe al menos un dígito después del punto decimal.",
    "E05": "Utiliza un solo punto decimal dentro del número.",
    "E06": "Comprueba que el sufijo use una unidad y un prefijo admitidos por Ohmex.",
    "E07": "Revisa el prefijo. Se permiten p, n, u, µ, m, k, M y G.",
    "E08": "Cierra la cadena con comillas dobles antes del salto de línea.",
    "E09": "Agrega el cierre */ al comentario de bloque.",
    "E10": "El operador de paralelo se escribe con dos barras: ||.",
    "E11": "El operador de conexión se escribe como ->.",
    "E12": "Revisa los delimitadores permitidos: { } ( ) y ;.",
    "E13": "En Ohmex los decimales utilizan punto, por ejemplo 3.5V.",
}


def buscar_comentarios(codigo: str) -> list[tuple[int, int, bool]]:
    """Encuentra comentarios reales sin confundir marcadores dentro de cadenas.

    Devuelve (inicio, fin, sin_cerrar). Los rangos son posiciones de caracteres
    para aplicar estilos en el editor; no crea ni modifica tokens del lexer.
    """
    comentarios = []
    posicion = 0
    longitud = len(codigo)

    while posicion < longitud:
        caracter = codigo[posicion]

        # Una cadena de Ohmex termina con comillas dobles o salto de línea.
        # Dentro de las comillas, // y /* no inician comentarios.
        if caracter == '"':
            posicion += 1
            while posicion < longitud and codigo[posicion] not in ('"', '\n', '\r'):
                posicion += 1
            if posicion < longitud and codigo[posicion] == '"':
                posicion += 1
            continue

        if codigo.startswith("//", posicion):
            inicio = posicion
            siguiente = codigo.find("\n", posicion + 2)
            fin = longitud if siguiente == -1 else siguiente
            comentarios.append((inicio, fin, False))
            posicion = fin
            continue

        if codigo.startswith("/*", posicion):
            inicio = posicion
            cierre = codigo.find("*/", posicion + 2)
            sin_cerrar = cierre == -1
            fin = longitud if sin_cerrar else cierre + 2
            comentarios.append((inicio, fin, sin_cerrar))
            posicion = fin
            continue

        posicion += 1

    return comentarios


def construir_entradas_lexicas(tokens):
    """Agrupa identificadores, literales y cadenas sin inferir información semántica.

    Mantiene el orden de primera aparición y las posiciones de cada ocurrencia.
    Los valores originales de los tokens no se modifican.
    """
    entradas = OrderedDict()
    for token in tokens:
        if token.tipo not in {"IDENTIFICADOR", "LITERAL", "CADENA"}:
            continue
        clave = (token.tipo, token.lexema)
        if clave not in entradas:
            entradas[clave] = {
                "token": token,
                "lexema": token.lexema,
                "categoria": token.tipo,
                "posiciones": [],
            }
        entradas[clave]["posiciones"].append((token.linea, token.columna))
    return list(entradas.values())


class InterfazOhmex:
    def __init__(self, ventana: tk.Tk):
        self.ventana = ventana
        self.ventana.title("Ohmex | Analizador léxico")
        self.ventana.geometry("1420x850")
        self.ventana.minsize(1050, 650)
        self.ventana.configure(bg=FONDO)

        self.archivo_actual: Path | None = None
        self.hay_cambios = False
        self.resultados_actualizados = False
        self._cargando_texto = False
        self._redibujo_pendiente = False
        self._coloreado_pendiente = False
        self.ruta_visible = tk.StringVar(value="Archivo sin guardar")
        self.mensaje_estado = tk.StringVar(value="Listo para analizar")
        self.posicion_cursor = tk.StringVar(value="Línea 1, columna 1")
        self.total_tokens = tk.StringVar(value="0")
        self.total_simbolos = tk.StringVar(value="0")
        self.total_errores = tk.StringVar(value="0")
        self.errores_por_fila: dict[str, tuple] = {}
        self.entradas_lexicas: list[dict] = []
        self.simbolos_por_fila: dict[str, dict] = {}
        self.busqueda_simbolos = tk.StringVar(value="")
        self.categoria_simbolos = tk.StringVar(value="Todas")
        self.resumen_filtro_simbolos = tk.StringVar(value="0 entradas")

        self._configurar_estilos()
        self._crear_interfaz()
        self._configurar_atajos()
        self._llenar_catalogo_errores()
        self.ventana.protocol("WM_DELETE_WINDOW", self.cerrar)

        ejemplo = CARPETA_EJEMPLOS / "filtro_rc.ohmex"
        if ejemplo.is_file():
            self._cargar_archivo(ejemplo)
        self._programar_redibujo_lineas()

    def _configurar_estilos(self):
        estilo = ttk.Style()
        estilo.theme_use("clam")
        estilo.configure("Panel.TFrame", background=PANEL)
        estilo.configure(
            "Resultados.TNotebook", background=PANEL, borderwidth=0
        )
        estilo.configure(
            "Resultados.TNotebook.Tab",
            background=ENCABEZADO,
            foreground=SECUNDARIO,
            padding=(12, 9),
            font=("Segoe UI", 10),
        )
        estilo.map(
            "Resultados.TNotebook.Tab",
            background=[("selected", AZUL)],
            foreground=[("selected", "#ffffff")],
        )
        estilo.configure(
            "Datos.Treeview",
            background=EDITOR,
            fieldbackground=EDITOR,
            foreground=TEXTO,
            rowheight=28,
            borderwidth=0,
            font=("Consolas", 10),
        )
        estilo.configure(
            "Datos.Treeview.Heading",
            background=ENCABEZADO,
            foreground=TEXTO,
            relief="flat",
            font=("Segoe UI", 10, "bold"),
        )
        estilo.map(
            "Datos.Treeview",
            background=[("selected", AZUL)],
            foreground=[("selected", "#ffffff")],
        )
        estilo.map(
            "Datos.Treeview.Heading", background=[("active", "#334155")]
        )

    def _crear_boton(self, padre, texto, accion, principal=False):
        return tk.Button(
            padre,
            text=texto,
            command=accion,
            font=("Segoe UI", 10, "bold" if principal else "normal"),
            bg=AZUL if principal else ENCABEZADO,
            fg="#ffffff" if principal else TEXTO,
            activebackground="#1d4ed8" if principal else "#334155",
            activeforeground="#ffffff",
            bd=0,
            padx=12,
            pady=9,
            cursor="hand2",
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
            herramientas, "Analizar (F5)", self.analizar_codigo, principal=True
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
        caja_texto.grid_rowconfigure(0, weight=1)
        caja_texto.grid_columnconfigure(1, weight=1)

        self.numeros_linea = tk.Canvas(
            caja_texto, width=51, bg=BARRA_LINEAS,
            highlightthickness=0, bd=0
        )
        self.numeros_linea.grid(row=0, column=0, sticky="ns")
        self.scroll_codigo = ttk.Scrollbar(caja_texto, orient="vertical")
        scroll_horizontal = ttk.Scrollbar(caja_texto, orient="horizontal")

        self.editor = tk.Text(
            caja_texto, wrap="none", undo=True, bg=EDITOR, fg=TEXTO,
            insertbackground="#ffffff", selectbackground=AZUL,
            font=("Consolas", 12), bd=0, padx=12, pady=10,
            spacing1=3, tabs=("32p",), highlightthickness=0,
            yscrollcommand=self._al_desplazar_editor,
            xscrollcommand=scroll_horizontal.set,
        )
        self.editor.grid(row=0, column=1, sticky="nsew")
        self.scroll_codigo.grid(row=0, column=2, sticky="ns")
        scroll_horizontal.grid(row=1, column=1, sticky="ew")
        self.scroll_codigo.config(command=self.editor.yview)
        scroll_horizontal.config(command=self.editor.xview)

        # Los comentarios son texto descartado por el lexer: se colorean
        # únicamente para facilitar la lectura, sin convertirlos en errores.
        self.editor.tag_configure(
            "comentario", foreground=COLOR_COMENTARIOS
        )
        self.editor.tag_configure(
            "error_lexico", background=FONDO_ERROR, foreground="#ffe4e6"
        )
        self.editor.tag_configure(
            "error_seleccionado", background=FONDO_ERROR_ACTIVO,
            foreground="#ffffff"
        )
        self.editor.tag_raise("error_seleccionado")

        self.editor.bind("<<Modified>>", self._editor_modificado)
        for evento in (
            "<Configure>", "<KeyRelease>", "<ButtonRelease-1>",
            "<MouseWheel>", "<Button-4>", "<Button-5>",
        ):
            self.editor.bind(evento, self._editor_visual_actualizado, add="+")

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
        self.tab_tokens = ttk.Frame(self.pestanas, style="Panel.TFrame")
        self.tab_simbolos = ttk.Frame(self.pestanas, style="Panel.TFrame")
        self.tab_errores = ttk.Frame(self.pestanas, style="Panel.TFrame")
        self.tab_catalogo = ttk.Frame(self.pestanas, style="Panel.TFrame")
        self.pestanas.add(self.tab_tokens, text="Tokens")
        self.pestanas.add(self.tab_simbolos, text="Símbolos")
        self.pestanas.add(self.tab_errores, text="Errores encontrados")
        self.pestanas.add(self.tab_catalogo, text="Catálogo E01–E13")

        self.tabla_tokens = self._crear_tabla(self.tab_tokens, [
            ("linea", "Línea", 58), ("columna", "Columna", 73),
            ("tipo", "Token", 175), ("lexema", "Lexema", 155),
            ("valor", "Valor", 185),
        ])
        filtros_simbolos = tk.Frame(self.tab_simbolos, bg=PANEL)
        filtros_simbolos.pack(side="top", fill="x", pady=(0, 8))
        tk.Label(
            filtros_simbolos, text="Buscar:", bg=PANEL, fg=SECUNDARIO,
            font=("Segoe UI", 9)
        ).pack(side="left", padx=(0, 5))
        tk.Entry(
            filtros_simbolos, textvariable=self.busqueda_simbolos,
            bg=EDITOR, fg=TEXTO, insertbackground=TEXTO,
            relief="flat", font=("Segoe UI", 10), width=19
        ).pack(side="left", padx=(0, 10), ipady=5)
        tk.Label(
            filtros_simbolos, text="Categoría:", bg=PANEL, fg=SECUNDARIO,
            font=("Segoe UI", 9)
        ).pack(side="left", padx=(0, 5))
        filtro_categoria = ttk.Combobox(
            filtros_simbolos, state="readonly", width=17,
            textvariable=self.categoria_simbolos,
            values=("Todas", "IDENTIFICADOR", "LITERAL", "CADENA"),
        )
        filtro_categoria.pack(side="left")
        self.busqueda_simbolos.trace_add(
            "write", lambda *_: self._refrescar_tabla_simbolos()
        )
        self.categoria_simbolos.trace_add(
            "write", lambda *_: self._refrescar_tabla_simbolos()
        )

        aviso_simbolos = tk.Label(
            self.tab_simbolos,
            text="Tabla léxica preliminar: no identifica clases de componentes ni verifica declaraciones.",
            bg=PANEL, fg=SECUNDARIO, font=("Segoe UI", 9),
            anchor="w", justify="left"
        )
        aviso_simbolos.pack(side="bottom", fill="x", pady=(8, 0))
        self.detalle_simbolo_widget = self._crear_panel_detalle(
            self.tab_simbolos, "DETALLE Y UBICACIONES", altura=5
        )
        tk.Label(
            self.tab_simbolos, textvariable=self.resumen_filtro_simbolos,
            bg=PANEL, fg=SECUNDARIO, anchor="w", font=("Segoe UI", 9)
        ).pack(side="bottom", fill="x", pady=(4, 0))
        self.tabla_simbolos = self._crear_tabla(self.tab_simbolos, [
            ("lexema", "Lexema", 155),
            ("categoria", "Categoría", 123),
            ("usos", "Apariciones", 92),
            ("primera", "1.ª ubicación", 112),
            ("valor", "Valor léxico", 185),
        ])
        self.tabla_simbolos.bind(
            "<<TreeviewSelect>>", self._mostrar_detalle_simbolo
        )
        self.tabla_simbolos.bind("<Double-1>", self._ir_a_simbolo)

        self.detalle_error_widget = self._crear_panel_detalle(
            self.tab_errores, "DETALLE DEL ERROR Y SUGERENCIA", altura=6
        )
        self.tabla_errores = self._crear_tabla(self.tab_errores, [
            ("codigo", "Código", 62), ("lexema", "Lexema", 115),
            ("linea", "Línea", 57), ("columna", "Columna", 70),
            ("mensaje", "Descripción", 255),
        ])
        self.tabla_errores.bind(
            "<<TreeviewSelect>>", self._mostrar_detalle_error
        )
        self.tabla_errores.bind("<Double-1>", self._ir_a_error)

        self.detalle_catalogo_widget = self._crear_panel_detalle(
            self.tab_catalogo, "DESCRIPCIÓN Y ORIENTACIÓN", altura=4
        )
        self.tabla_catalogo = self._crear_tabla(self.tab_catalogo, [
            ("codigo", "Código", 72),
            ("descripcion", "Descripción del error", 560),
        ])
        self.tabla_catalogo.bind(
            "<<TreeviewSelect>>", self._mostrar_detalle_catalogo
        )

        pie = tk.Frame(self.ventana, bg=ENCABEZADO, padx=18, pady=9)
        pie.pack(fill="x")
        tk.Label(
            pie, textvariable=self.posicion_cursor, bg=ENCABEZADO,
            fg=SECUNDARIO, font=("Segoe UI", 9)
        ).pack(side="right")
        self.estado_label = tk.Label(
            pie, textvariable=self.mensaje_estado,
            bg=ENCABEZADO, fg=SECUNDARIO,
            anchor="w", font=("Segoe UI", 10)
        )
        self.estado_label.pack(side="left", fill="x", expand=True)

        self._poner_detalle(
            self.detalle_simbolo_widget,
            "Selecciona una entrada para consultar todas sus apariciones.\n"
            "Haz doble clic para ir a su primera ubicación en el editor."
        )
        self._poner_detalle(
            self.detalle_error_widget,
            "Selecciona un error de la tabla para ver su descripción completa.\n"
            "Haz doble clic para ir a su ubicación en el código."
        )
        self._poner_detalle(
            self.detalle_catalogo_widget,
            "Selecciona un código para consultar su descripción y sugerencia."
        )

    def _crear_panel_detalle(self, padre, titulo, altura):
        marco = tk.Frame(padre, bg=ENCABEZADO, padx=10, pady=8)
        marco.pack(side="bottom", fill="x", pady=(8, 0))
        tk.Label(
            marco, text=titulo, bg=ENCABEZADO, fg=TEXTO,
            anchor="w", font=("Segoe UI", 9, "bold")
        ).pack(fill="x")
        zona = tk.Frame(marco, bg=ENCABEZADO)
        zona.pack(fill="x", pady=(4, 0))
        detalle = tk.Text(
            zona, height=altura, wrap="word", bg=ENCABEZADO, fg=TEXTO,
            font=("Segoe UI", 10), bd=0, highlightthickness=0,
            relief="flat", cursor="arrow", padx=2, pady=2
        )
        detalle.pack(side="left", fill="both", expand=True)
        scroll = ttk.Scrollbar(zona, orient="vertical", command=detalle.yview)
        scroll.pack(side="right", fill="y")
        detalle.configure(yscrollcommand=scroll.set, state="disabled")
        return detalle

    @staticmethod
    def _poner_detalle(widget: tk.Text, contenido: str):
        widget.configure(state="normal")
        widget.delete("1.0", "end")
        widget.insert("1.0", contenido)
        widget.configure(state="disabled")
        widget.yview_moveto(0)

    def _crear_tabla(self, padre, definiciones):
        contenedor = tk.Frame(padre, bg=PANEL)
        contenedor.pack(side="top", fill="both", expand=True)
        columnas = [identificador for identificador, _, _ in definiciones]
        tabla = ttk.Treeview(
            contenedor, columns=columnas, show="headings",
            style="Datos.Treeview", selectmode="browse"
        )
        for indice, (identificador, titulo, ancho) in enumerate(definiciones):
            tabla.heading(identificador, text=titulo)
            tabla.column(
                identificador, width=ancho, minwidth=55,
                stretch=(indice == len(definiciones) - 1), anchor="w"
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

    def _al_desplazar_editor(self, primero, ultimo):
        self.scroll_codigo.set(primero, ultimo)
        self._programar_redibujo_lineas()

    def _editor_visual_actualizado(self, _evento=None):
        self._programar_redibujo_lineas()
        self.ventana.after_idle(self._actualizar_cursor)

    def _programar_coloreado_comentarios(self):
        if not self._coloreado_pendiente:
            self._coloreado_pendiente = True
            self.ventana.after_idle(self._colorear_comentarios)

    def _colorear_comentarios(self):
        self._coloreado_pendiente = False
        self.editor.tag_remove("comentario", "1.0", "end")
        codigo = self.editor.get("1.0", "end-1c")
        for inicio, fin, _sin_cerrar in buscar_comentarios(codigo):
            if inicio < fin:
                self.editor.tag_add(
                    "comentario", f"1.0+{inicio}c", f"1.0+{fin}c"
                )
        # Un error se destaca sobre el verde tenue del comentario.
        self.editor.tag_raise("error_lexico", "comentario")
        self.editor.tag_raise("error_seleccionado", "error_lexico")

    def _programar_redibujo_lineas(self):
        if not self._redibujo_pendiente:
            self._redibujo_pendiente = True
            self.ventana.after_idle(self._dibujar_numeros_linea)

    def _dibujar_numeros_linea(self):
        self._redibujo_pendiente = False
        self.numeros_linea.delete("all")
        try:
            linea = self.editor.index("@0,0")
            ultima = int(self.editor.index("end-1c").split(".")[0])
            while int(linea.split(".")[0]) <= ultima:
                ubicacion = self.editor.dlineinfo(linea)
                if ubicacion is None:
                    break
                numero = int(linea.split(".")[0])
                self.numeros_linea.create_text(
                    43, ubicacion[1] + ubicacion[3] // 2,
                    anchor="e", text=str(numero), fill=SECUNDARIO,
                    font=("Consolas", 10)
                )
                siguiente = self.editor.index(f"{numero + 1}.0")
                if siguiente == linea:
                    break
                linea = siguiente
        except tk.TclError:
            pass

    def _actualizar_cursor(self):
        linea, columna = self.editor.index("insert").split(".")
        self.posicion_cursor.set(
            f"Línea {linea}, columna {int(columna) + 1}"
        )

    def _editor_modificado(self, _evento=None):
        if not self.editor.edit_modified():
            return
        self.editor.edit_modified(False)
        self._programar_redibujo_lineas()
        self._programar_coloreado_comentarios()
        if self._cargando_texto:
            return
        self.hay_cambios = True
        self._actualizar_titulo()
        if self.resultados_actualizados:
            self._limpiar_resultados()
            self.mensaje_estado.set(
                "El código cambió. Presiona Analizar (F5) para actualizar los resultados."
            )
            self.estado_label.configure(fg=SECUNDARIO)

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
        self._cargando_texto = True
        try:
            self.editor.delete("1.0", "end")
            self.editor.insert("1.0", contenido)
            self.editor.edit_modified(False)
        finally:
            self._cargando_texto = False
        self.archivo_actual = ruta
        self.hay_cambios = False
        self._actualizar_titulo()
        self._limpiar_resultados()
        self.busqueda_simbolos.set("")
        self.categoria_simbolos.set("Todas")
        self.mensaje_estado.set("Archivo cargado. Presiona Analizar (F5).")
        self.estado_label.configure(fg=SECUNDARIO)
        self._programar_redibujo_lineas()
        self._programar_coloreado_comentarios()
        self._actualizar_cursor()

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
        self.entradas_lexicas.clear()
        self.simbolos_por_fila.clear()
        self.resumen_filtro_simbolos.set("0 entradas")
        self._poner_detalle(
            self.detalle_simbolo_widget,
            "Selecciona una entrada para consultar todas sus apariciones.\n"
            "Haz doble clic para ir a su primera ubicación en el editor."
        )
        self.total_tokens.set("0")
        self.total_simbolos.set("0")
        self.total_errores.set("0")
        self.resultados_actualizados = False
        self.editor.tag_remove("error_lexico", "1.0", "end")
        self.editor.tag_remove("error_seleccionado", "1.0", "end")
        self._poner_detalle(
            self.detalle_error_widget,
            "Selecciona un error para ver todos sus datos.\n"
            "Haz doble clic para ir a su ubicación en el código."
        )

    @staticmethod
    def _valor_visible(token):
        """Presentación de valores para tablas; nunca cambia el Token original."""
        valor = token.valor
        if valor is None:
            return "—"

        # En Ohmex un literal válido contiene (número, prefijo, unidad).
        if token.tipo == "LITERAL" and isinstance(valor, tuple) and len(valor) == 3:
            numero, prefijo, unidad = valor
            if not prefijo:
                return f"{numero} {unidad} (sin prefijo)"
            nombre = NOMBRES_PREFIJOS.get(prefijo)
            if nombre:
                return f"{numero} {prefijo}{unidad} ({nombre})"
            return f"{numero} {prefijo}{unidad}"

        # Preservamos la representación conocida de cadenas e identificadores.
        return repr(valor)

    def analizar_codigo(self):
        codigo = self.editor.get("1.0", "end-1c")
        self._limpiar_resultados()
        self._colorear_comentarios()
        try:
            tokens = analizar(codigo)
        except Exception as exc:
            self.mensaje_estado.set("El analizador encontró un fallo de ejecución.")
            self.estado_label.configure(fg=ROJO)
            messagebox.showerror(
                "Error de ejecución", f"El lexer no pudo analizar el texto:\n{exc}"
            )
            return

        errores = 0
        validos = 0
        for token in tokens:
            if token.tipo == "ERROR_LEXICO":
                codigo_error, lexema, mensaje, linea, columna = token.valor
                # Solo la vista previa se acorta: el detalle conserva el
                # lexema completo, incluso si contiene muchas líneas.
                lexema_corto = repr(lexema)
                if len(lexema_corto) > 36:
                    lexema_corto = lexema_corto[:33] + "..."
                fila = self.tabla_errores.insert(
                    "", "end", values=(
                        codigo_error, lexema_corto, linea, columna, mensaje
                    )
                )
                self.errores_por_fila[fila] = (
                    codigo_error, lexema, mensaje, linea, columna
                )
                self._resaltar_error(linea, columna, lexema, codigo_error)
                errores += 1
                continue

            self.tabla_tokens.insert("", "end", values=(
                token.linea, token.columna, token.tipo,
                repr(token.lexema), self._valor_visible(token)
            ))
            if token.tipo != "EOF":
                validos += 1

        self.entradas_lexicas = construir_entradas_lexicas(tokens)
        self._refrescar_tabla_simbolos()

        self.total_tokens.set(str(validos))
        self.total_simbolos.set(str(len(self.entradas_lexicas)))
        self.total_errores.set(str(errores))
        self.resultados_actualizados = True
        self.pestanas.select(self.tab_errores if errores else self.tab_tokens)
        if errores:
            self.mensaje_estado.set(
                f"Análisis finalizado: {errores} error(es) léxico(s). "
                "Selecciona una fila para consultar el detalle."
            )
            self.estado_label.configure(fg=ROJO)
        else:
            self.mensaje_estado.set(
                f"Análisis léxico correcto: {validos} tokens válidos (sin EOF)."
            )
            self.estado_label.configure(fg=VERDE)
        self._programar_redibujo_lineas()

    def _refrescar_tabla_simbolos(self):
        """Actualiza el filtro sin alterar las entradas obtenidas del lexer."""
        if not hasattr(self, "tabla_simbolos"):
            return
        self._vaciar(self.tabla_simbolos)
        self.simbolos_por_fila.clear()
        consulta = self.busqueda_simbolos.get().strip().casefold()
        categoria = self.categoria_simbolos.get()
        visibles = 0
        for entrada in self.entradas_lexicas:
            if categoria != "Todas" and entrada["categoria"] != categoria:
                continue
            if consulta and consulta not in entrada["lexema"].casefold():
                continue
            primera_linea, primera_columna = entrada["posiciones"][0]
            fila = self.tabla_simbolos.insert("", "end", values=(
                entrada["lexema"], entrada["categoria"],
                len(entrada["posiciones"]),
                f"{primera_linea}:{primera_columna}",
                self._valor_visible(entrada["token"]),
            ))
            self.simbolos_por_fila[fila] = entrada
            visibles += 1
        self.resumen_filtro_simbolos.set(
            f"Mostrando {visibles} de {len(self.entradas_lexicas)} entradas léxicas"
        )
        self._poner_detalle(
            self.detalle_simbolo_widget,
            "Selecciona una entrada para ver sus ubicaciones y valor.\n"
            "Haz doble clic para ir a la primera aparición."
        )

    def _mostrar_detalle_simbolo(self, _evento=None):
        seleccion = self.tabla_simbolos.selection()
        if not seleccion:
            return
        entrada = self.simbolos_por_fila.get(seleccion[0])
        if entrada is None:
            return
        posiciones = entrada["posiciones"]
        ubicaciones = ", ".join(f"{linea}:{columna}" for linea, columna in posiciones)
        self._poner_detalle(
            self.detalle_simbolo_widget,
            f"Lexema: {entrada['lexema']}\n"
            f"Categoría léxica: {entrada['categoria']}\n"
            f"Valor: {self._valor_visible(entrada['token'])}\n"
            f"Apariciones: {len(posiciones)}\n"
            f"Ubicaciones (línea:columna): {ubicaciones}\n"
            "Nota: todavía no se determina si un identificador es una fuente, resistencia o red."
        )

    def _ir_a_simbolo(self, _evento=None):
        seleccion = self.tabla_simbolos.selection()
        if not seleccion:
            return
        entrada = self.simbolos_por_fila.get(seleccion[0])
        if entrada is None:
            return
        linea, columna = entrada["posiciones"][0]
        indice = f"{linea}.{max(0, columna - 1)}"
        self.editor.mark_set("insert", indice)
        self.editor.see(indice)
        self.editor.focus_set()
        self._actualizar_cursor()
        self._programar_redibujo_lineas()

    @staticmethod
    def _longitud_resaltado(codigo_error, lexema):
        # E09 abarca todo el comentario hasta EOF, pero solo se colorea
        # el marcador inicial para no hacer parecer errónea cada línea.
        return min(2, len(lexema)) if codigo_error == "E09" else len(lexema)

    def _resaltar_error(self, linea, columna, lexema, codigo_error):
        # Tk usa columnas de base cero, pero el lexer usa base uno.
        inicio = f"{linea}.{max(0, columna - 1)}"
        longitud = self._longitud_resaltado(codigo_error, lexema)
        if longitud:
            self.editor.tag_add("error_lexico", inicio, f"{inicio}+{longitud}c")

    def _mostrar_detalle_error(self, _evento=None):
        seleccion = self.tabla_errores.selection()
        if not seleccion:
            return
        datos = self.errores_por_fila.get(seleccion[0])
        if not datos:
            return
        codigo, lexema, mensaje, linea, columna = datos
        sugerencia = SUGERENCIAS.get(
            codigo, "Revisa la secuencia indicada en el código."
        )
        # E09 puede contener todo el archivo. Su vista previa no debe
        # ocultar la explicación ni la sugerencia del panel.
        lexema_visible = repr(lexema)
        if codigo == "E09" and len(lexema) > 60:
            lexema_visible = (
                f"{lexema[:60]!r}... (continúa hasta EOF; "
                f"{len(lexema)} caracteres)"
            )
        self._poner_detalle(
            self.detalle_error_widget,
            f"Código: {codigo}    Ubicación: línea {linea}, columna {columna}\n"
            f"Lexema: {lexema_visible}\n"
            f"Descripción: {mensaje}\n"
            f"Sugerencia: {sugerencia}"
        )
        self.editor.tag_remove("error_seleccionado", "1.0", "end")
        inicio = f"{linea}.{max(0, columna - 1)}"
        longitud = self._longitud_resaltado(codigo, lexema)
        if longitud:
            self.editor.tag_add(
                "error_seleccionado", inicio, f"{inicio}+{longitud}c"
            )
        self.editor.tag_raise("error_seleccionado")

    def _ir_a_error(self, _evento=None):
        seleccion = self.tabla_errores.selection()
        if not seleccion:
            return
        datos = self.errores_por_fila.get(seleccion[0])
        if not datos:
            return
        _, _, _, linea, columna = datos
        indice = f"{linea}.{max(0, columna - 1)}"
        self.editor.mark_set("insert", indice)
        self.editor.see(indice)
        self.editor.focus_set()
        self._actualizar_cursor()
        self._programar_redibujo_lineas()

    def _mostrar_detalle_catalogo(self, _evento=None):
        seleccion = self.tabla_catalogo.selection()
        if not seleccion:
            return
        valores = self.tabla_catalogo.item(seleccion[0], "values")
        if not valores:
            return
        codigo, descripcion = valores[0], valores[1]
        sugerencia = SUGERENCIAS.get(codigo, "Revisa la regla léxica asociada.")
        self._poner_detalle(
            self.detalle_catalogo_widget,
            f"Código: {codigo}\nDescripción: {descripcion}\nSugerencia: {sugerencia}"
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
