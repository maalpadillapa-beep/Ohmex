"""Interfaz del analizador léxico y sintáctico Ohmex. Utiliza solo la biblioteca estándar."""

from collections import OrderedDict
from dataclasses import dataclass, fields
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from ohmex.errores import ERRORES_LEXICOS
from ohmex.lexer import analizar
from ohmex.errores_sintacticos import ERRORES_SINTACTICOS
from ohmex.parser import analizar_con_ast
from ohmex.nodos_ast import Nodo, NodoPrograma
from ohmex.exportacion_ast import etiqueta_nodo, exportar_json, exportar_dot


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
AMBAR = "#fbbf24"
FONDO_ERROR_SINTACTICO = "#573b16"
COLOR_COMENTARIOS = "#7ca99b"

# Sugerencias orientativas para interpretar los diagnósticos.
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
    "E14": "Revisa la escritura de la palabra reservada sugerida.",
}


SUGERENCIAS_SINTACTICAS = {
    "ES01": "Comienza el programa con circuito.",
    "ES02": "Escribe el nombre del circuito entre comillas dobles.",
    "ES03": "Revisa si falta la llave de apertura del bloque.",
    "ES04": "Revisa si falta cerrar un bloque con }.",
    "ES05": "Revisa el inicio de la instrucción o el cierre del bloque.",
    "ES06": "Escribe el identificador que requiere la declaración.",
    "ES07": "Revisa si falta el signo =.",
    "ES08": "Escribe un literal numérico con una unidad permitida.",
    "ES09": "Agrega ; al final de la instrucción, en la posición indicada.",
    "ES10": "El programa debe terminar después de la llave del circuito principal.",
    "ES11": "Escribe el identificador antes del punto.",
    "ES12": "Separa los dos identificadores de la terminal con un punto.",
    "ES13": "Escribe el identificador de la terminal después del punto.",
    "ES14": "Revisa el operador -> entre las referencias a terminales.",
    "ES15": "Escribe un identificador o una expresión entre paréntesis.",
    "ES16": "Revisa el cierre de los paréntesis.",
    "ES17": "Revisa los operadores + y || y los delimitadores de la expresión.",
    "ES18": "Consulta los tokens esperados y revisa la estructura de la instrucción.",
}


@dataclass(frozen=True)
class DiagnosticoInterfaz:
    tipo: str
    codigo: str
    lexema: str
    mensaje: str
    linea: int
    columna: int
    encontrado: str
    esperados: tuple[str, ...] = ()
    es_insercion: bool = False
    linea_encontrado: int | None = None
    columna_encontrado: int | None = None


def reunir_diagnosticos(tokens, errores_sintacticos):
    """Adapta ambos resultados a la presentación, sin modificar los tokens."""
    datos = []
    for token in tokens:
        if token.tipo == "ERROR_LEXICO":
            codigo, lexema, mensaje, linea, columna = token.valor
            datos.append(DiagnosticoInterfaz(
                "Léxico", codigo, lexema, mensaje, linea, columna, token.tipo
            ))
    for error in errores_sintacticos:
        datos.append(DiagnosticoInterfaz(
            "Sintáctico", error.codigo, error.lexema, error.mensaje,
            error.linea, error.columna, error.encontrado, error.esperados,
            error.es_insercion, error.linea_encontrado, error.columna_encontrado
        ))
    return sorted(datos, key=lambda dato: (dato.linea, dato.columna))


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
        self.ventana.title("Ohmex | Analizador léxico y sintáctico")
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
        self.total_lexicos = tk.StringVar(value="—")
        self.total_sintacticos = tk.StringVar(value="—")
        self.ast_actual: NodoPrograma | None = None
        self.codigo_ast: str | None = None
        self.nodos_por_fila: dict[str, Nodo] = {}
        self.resumen_ast = tk.StringVar(value="Presiona Analizar (F5) para generar el AST.")
        self.errores_por_fila: dict[str, DiagnosticoInterfaz] = {}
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
            padding=(9, 9),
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
            cabecera, text="  |  Analizador léxico y sintáctico", bg=FONDO,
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
            ("Errores léxicos", lambda: self.cargar_ejemplo("prueba_errores.ohmex")),
            ("Errores mixtos", lambda: self.cargar_ejemplo("prueba_errores_mixtos.ohmex")),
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
        cuerpo.add(panel_editor, minsize=350, width=540, stretch="always")
        cuerpo.add(panel_resultados, minsize=550, width=800, stretch="always")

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
            "error_sintactico", background=FONDO_ERROR_SINTACTICO,
            foreground="#fef3c7", underline=True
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
            bg=PANEL, fg=SECUNDARIO, font=("Segoe UI", 9),
            wraplength=330, justify="left"
        ).pack(side="bottom", anchor="w", pady=(10, 0), before=caja_texto)

        tk.Label(
            panel_resultados, text="RESULTADOS DEL ANÁLISIS", bg=PANEL,
            fg=TEXTO, font=("Segoe UI", 11, "bold")
        ).pack(anchor="w", pady=(0, 10))

        indicadores = tk.Frame(panel_resultados, bg=PANEL)
        indicadores.pack(fill="x", pady=(0, 12))
        for etiqueta, variable in [
            ("Tokens válidos", self.total_tokens),
            ("Símbolos únicos", self.total_simbolos),
            ("Err. léxicos", self.total_lexicos),
            ("Err. sintácticos", self.total_sintacticos),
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
        self.pestanas.add(self.tab_tokens, text="Tabla de símbolos")
        self.pestanas.add(self.tab_simbolos, text="Símbolos")
        self.pestanas.hide(self.tab_simbolos)
        self.pestanas.add(self.tab_errores, text="Errores")
        self.pestanas.add(self.tab_catalogo, text="Catálogo")
        self.tab_ast = ttk.Frame(self.pestanas, style="Panel.TFrame")
        self.pestanas.add(self.tab_ast, text="AST")
        self._crear_panel_ast()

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
            ("tipo", "Tipo", 90), ("codigo", "Código", 62),
            ("lexema", "Lexema", 100),
            ("linea", "Línea", 57), ("columna", "Columna", 70),
            ("mensaje", "Descripción", 255),
        ])
        self.tabla_errores.tag_configure("lexico", foreground=ROJO)
        self.tabla_errores.tag_configure("sintactico", foreground=AMBAR)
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
        pie.pack(side="bottom", fill="x", before=cuerpo)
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

    def _crear_panel_ast(self):
        tk.Label(self.tab_ast, textvariable=self.resumen_ast, bg=PANEL,
                 fg=SECUNDARIO, anchor="w", justify="left",
                 font=("Segoe UI", 9), wraplength=500).pack(fill="x", pady=(5, 6))
        herramientas = tk.Frame(self.tab_ast, bg=PANEL)
        herramientas.pack(fill="x", pady=(0, 5))
        self.boton_ast_expandir = self._crear_boton(herramientas, "Expandir", lambda: self._abrir_ramas_ast(True))
        self.boton_ast_contraer = self._crear_boton(herramientas, "Contraer", lambda: self._abrir_ramas_ast(False))
        self.boton_ast_json = self._crear_boton(herramientas, "Exportar JSON", lambda: self._exportar_ast("json"))
        self.boton_ast_dot = self._crear_boton(herramientas, "Exportar DOT", lambda: self._exportar_ast("dot"))
        for boton in (self.boton_ast_expandir, self.boton_ast_contraer,
                      self.boton_ast_json, self.boton_ast_dot):
            boton.configure(padx=7, pady=6, state="disabled", disabledforeground=SECUNDARIO)
            boton.pack(side="left", padx=(0, 4))

        self.detalle_ast_widget = self._crear_panel_detalle(self.tab_ast, "DETALLE DEL NODO", altura=5)
        zona = tk.Frame(self.tab_ast, bg=PANEL)
        zona.pack(fill="both", expand=True)
        self.tabla_ast = ttk.Treeview(zona, columns=("linea", "columna"),
                                      show="tree headings", style="Datos.Treeview", selectmode="browse")
        self.tabla_ast.heading("#0", text="Estructura del AST")
        self.tabla_ast.column("#0", width=365, minwidth=220, stretch=True)
        for clave, titulo in (("linea", "Línea"), ("columna", "Columna")):
            self.tabla_ast.heading(clave, text=titulo)
            self.tabla_ast.column(clave, width=68, minwidth=55, stretch=False, anchor="center")
        sy = ttk.Scrollbar(zona, orient="vertical", command=self.tabla_ast.yview)
        sx = ttk.Scrollbar(zona, orient="horizontal", command=self.tabla_ast.xview)
        self.tabla_ast.configure(yscrollcommand=sy.set, xscrollcommand=sx.set)
        zona.grid_rowconfigure(0, weight=1)
        zona.grid_columnconfigure(0, weight=1)
        self.tabla_ast.grid(row=0, column=0, sticky="nsew")
        sy.grid(row=0, column=1, sticky="ns")
        sx.grid(row=1, column=0, sticky="ew")
        self.tabla_ast.bind("<<TreeviewSelect>>", self._mostrar_detalle_ast)
        self.tabla_ast.bind("<Double-1>", self._ir_a_nodo_ast)
        self.tabla_ast.bind("<Return>", self._ir_a_nodo_ast)
        self._limpiar_ast()

    def _limpiar_ast(self, mensaje="Presiona Analizar (F5) para generar el AST."):
        self.ast_actual = None
        self.codigo_ast = None
        self._vaciar(self.tabla_ast)
        self.nodos_por_fila.clear()
        self.resumen_ast.set(mensaje)
        for boton in (self.boton_ast_expandir, self.boton_ast_contraer,
                      self.boton_ast_json, self.boton_ast_dot):
            boton.configure(state="disabled")
        self._poner_detalle(self.detalle_ast_widget, "Selecciona un nodo para consultar sus atributos.\nDoble clic para ir a su ubicación.")

    def _mostrar_ast(self, ast: NodoPrograma, codigo: str):
        # Recorrido en preorden. Los campos de los nodos definen sus hijos.
        self._limpiar_ast()
        pendientes = [("", "", ast)]
        while pendientes:
            padre, relacion, nodo = pendientes.pop()
            titulo = etiqueta_nodo(nodo).rsplit("\n", 1)[0]
            fila = self.tabla_ast.insert(padre, "end", text=(f"{relacion}: {titulo}" if relacion else titulo),
                                         values=(nodo.linea, nodo.columna), open=True)
            self.nodos_por_fila[fila] = nodo
            hijos = []
            for campo in fields(nodo):
                valor = getattr(nodo, campo.name)
                if isinstance(valor, Nodo):
                    hijos.append((fila, campo.name, valor))
                elif isinstance(valor, tuple):
                    hijos.extend((fila, f"sentencia {i}" if campo.name == "sentencias" else f"{campo.name} {i}", hijo)
                                 for i, hijo in enumerate(valor, 1) if isinstance(hijo, Nodo))
            pendientes.extend(reversed(hijos))
        self.ast_actual = ast
        self.codigo_ast = codigo
        self.resumen_ast.set(f"AST generado | {len(self.nodos_por_fila)} nodos | {len(ast.sentencias)} sentencias principales")
        for boton in (self.boton_ast_expandir, self.boton_ast_contraer,
                      self.boton_ast_json, self.boton_ast_dot):
            boton.configure(state="normal")
        raiz = self.tabla_ast.get_children()[0]
        self.tabla_ast.selection_set(raiz)
        self._mostrar_detalle_ast()

    def _abrir_ramas_ast(self, abrir: bool):
        for fila in self.nodos_por_fila:
            if self.tabla_ast.get_children(fila):
                self.tabla_ast.item(fila, open=abrir)

    def _nodo_ast_seleccionado(self):
        seleccion = self.tabla_ast.selection()
        return self.nodos_por_fila.get(seleccion[0]) if seleccion else None

    def _mostrar_detalle_ast(self, _evento=None):
        nodo = self._nodo_ast_seleccionado()
        if nodo is None:
            return
        partes = [f"Tipo: {nodo.tipo}", f"Ubicación: línea {nodo.linea}, columna {nodo.columna}"]
        for campo in fields(nodo):
            if campo.name in ("linea", "columna"):
                continue
            valor = getattr(nodo, campo.name)
            if isinstance(valor, Nodo):
                valor = etiqueta_nodo(valor).rsplit("\n", 1)[0]
            elif isinstance(valor, tuple):
                valor = f"{len(valor)} elementos"
            partes.append(f"{campo.name}: {valor}")
        self._poner_detalle(self.detalle_ast_widget, "\n".join(partes))

    def _ir_a_nodo_ast(self, evento=None):
        if evento is not None and getattr(evento, "num", None) == 1:
            fila = self.tabla_ast.identify_row(evento.y)
            if not fila or self.tabla_ast.identify_element(evento.x, evento.y).endswith("indicator"):
                return
            self.tabla_ast.selection_set(fila)
        nodo = self._nodo_ast_seleccionado()
        if nodo is None or self.codigo_ast != self.editor.get("1.0", "end-1c"):
            return
        indice = f"{nodo.linea}.{max(0, nodo.columna - 1)}"
        self.editor.mark_set("insert", indice)
        self.editor.see(indice)
        self.editor.focus_set()
        self._actualizar_cursor()
        self._programar_redibujo_lineas()
        return "break"

    def _ast_vigente(self):
        return (self.ast_actual is not None and self.resultados_actualizados
                and self.codigo_ast == self.editor.get("1.0", "end-1c"))

    def _exportar_ast(self, formato: str):
        if formato not in ("json", "dot"):
            raise ValueError("Formato AST no admitido")
        if not self._ast_vigente():
            return False
        extension = "." + formato
        nombre = self.archivo_actual.stem if self.archivo_actual else "ast"
        ruta = filedialog.asksaveasfilename(
            title=f"Exportar AST a {formato.upper()}", initialfile=nombre + extension,
            defaultextension=extension, filetypes=[(formato.upper(), "*" + extension)])
        if not ruta or not self._ast_vigente():
            return False
        destino = Path(ruta)
        if destino.suffix.lower() != extension:
            messagebox.showerror("Extensión incorrecta", f"El archivo debe terminar en {extension}.")
            return False
        try:
            if self.archivo_actual and (destino.resolve() == self.archivo_actual.resolve()
                    or (destino.exists() and self.archivo_actual.exists() and destino.samefile(self.archivo_actual))):
                messagebox.showerror("Destino incorrecto", "No se puede sobrescribir el código fuente.")
                return False
            exportador = exportar_json if formato == "json" else exportar_dot
            exportador(self.ast_actual, destino)
        except (OSError, UnicodeError, ValueError, RecursionError) as exc:
            messagebox.showerror("No se pudo exportar el AST", str(exc))
            return False
        self.mensaje_estado.set(f"AST exportado a {formato.upper()}: {destino.name}")
        self.estado_label.configure(fg=VERDE)
        return True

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
        self.editor.tag_raise("error_sintactico", "comentario")
        self.editor.tag_raise("error_seleccionado")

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
        for codigo, descripcion in (*sorted(ERRORES_LEXICOS.items()),
                                     *sorted(ERRORES_SINTACTICOS.items())):
            self.tabla_catalogo.insert(
                "", "end", values=(codigo, descripcion)
            )

    @staticmethod
    def _vaciar(tabla):
        for elemento in tabla.get_children():
            tabla.delete(elemento)

    def _limpiar_resultados(self):
        self._limpiar_ast()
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
        self.total_lexicos.set("—")
        self.total_sintacticos.set("—")
        self.resultados_actualizados = False
        self.editor.tag_remove("error_lexico", "1.0", "end")
        self.editor.tag_remove("error_sintactico", "1.0", "end")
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
        pestana_anterior = self.pestanas.select()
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

        # El parser recibe todos los tokens, incluidos los errores léxicos.
        # Si falla técnicamente, conservamos los resultados del lexer.
        fallo_parser = None
        ast = None
        try:
            ast, errores_sintacticos = analizar_con_ast(tokens)
        except Exception as exc:
            fallo_parser = exc
            errores_sintacticos = []

        validos = 0
        for token in tokens:
            if token.tipo == "ERROR_LEXICO":
                continue
            self.tabla_tokens.insert("", "end", values=(
                token.linea, token.columna, token.tipo,
                repr(token.lexema), self._valor_visible(token)
            ))
            if token.tipo != "EOF":
                validos += 1

        diagnosticos = reunir_diagnosticos(tokens, errores_sintacticos)
        total_lexicos = sum(d.tipo == "Léxico" for d in diagnosticos)
        total_sintacticos = len(errores_sintacticos)
        for dato in diagnosticos:
            lexema_corto = "<EOF>" if dato.encontrado == "EOF" else repr(dato.lexema)
            if dato.es_insercion:
                lexema_corto = "Falta " + (";" if dato.codigo == "ES09" else ")")
            if len(lexema_corto) > 36:
                lexema_corto = lexema_corto[:33] + "..."
            etiqueta = "lexico" if dato.tipo == "Léxico" else "sintactico"
            fila = self.tabla_errores.insert("", "end", values=(
                dato.tipo, dato.codigo, lexema_corto, dato.linea,
                dato.columna, dato.mensaje
            ), tags=(etiqueta,))
            self.errores_por_fila[fila] = dato
            self._resaltar_error(dato)

        self.entradas_lexicas = construir_entradas_lexicas(tokens)
        self._refrescar_tabla_simbolos()
        self.total_tokens.set(str(validos))
        self.total_simbolos.set(str(len(self.entradas_lexicas)))
        self.total_lexicos.set(str(total_lexicos))
        self.total_sintacticos.set("—" if fallo_parser is not None else str(total_sintacticos))
        self.resultados_actualizados = True
        if fallo_parser is not None:
            self._limpiar_ast("AST no disponible: fallo de ejecución del parser.")
        elif diagnosticos or ast is None:
            self._limpiar_ast("AST no disponible: corrige los errores y vuelve a analizar.")
        else:
            self._mostrar_ast(ast, codigo)
        self.pestanas.select(self.tab_errores if diagnosticos else
                            self.tab_ast if pestana_anterior == str(self.tab_ast) else self.tab_tokens)
        if fallo_parser is not None:
            self.mensaje_estado.set("Fallo de ejecución del parser; solo resultados léxicos disponibles.")
            self.estado_label.configure(fg=ROJO)
            messagebox.showerror("Error de ejecución", f"El parser no pudo completar el análisis:\n{fallo_parser}")
        elif diagnosticos:
            nota = " | Recuperación: pueden omitirse zonas dañadas." if total_lexicos else ""
            self.mensaje_estado.set(
                f"Errores léxicos: {total_lexicos} | Sintácticos: {total_sintacticos}{nota}"
            )
            self.estado_label.configure(fg=ROJO)
        else:
            self.mensaje_estado.set(
                f"Análisis léxico y sintáctico correcto: {validos} tokens válidos (sin EOF)."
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

    def _posicion_error(self, dato):
        # En una insercion, la posicion no coincide con el token encontrado.
        if dato.encontrado == "EOF" and not dato.es_insercion:
            return self.editor.index("end-1c")
        return self.editor.index(f"{dato.linea}.{max(0, dato.columna - 1)}")

    def _rango_error(self, dato):
        inicio = self._posicion_error(dato)
        if dato.es_insercion:
            # El delimitador ausente no se puede colorear. Marcar solo el
            # caracter anterior, sin resaltar el token de la siguiente linea.
            if self.editor.compare(inicio, ">", f"{inicio} linestart"):
                return self.editor.index(f"{inicio}-1c"), inicio
            return inicio, self.editor.index(f"{inicio}+1c")
        longitud = self._longitud_resaltado(dato.codigo, dato.lexema)
        if dato.encontrado == "EOF":
            # EOF no tiene lexema: señalamos el fin del texto, no el carácter anterior.
            inicio = self.editor.index("end-1c")
            return inicio, self.editor.index("end")
        return inicio, self.editor.index(f"{inicio}+{longitud}c")

    def _resaltar_error(self, dato):
        inicio, fin = self._rango_error(dato)
        etiqueta = "error_lexico" if dato.tipo == "Léxico" else "error_sintactico"
        self.editor.tag_add(etiqueta, inicio, fin)

    @staticmethod
    def _sugerencia(codigo):
        return SUGERENCIAS_SINTACTICAS.get(
            codigo, SUGERENCIAS.get(codigo, "Revisa la secuencia indicada en el código.")
        )

    def _mostrar_detalle_error(self, _evento=None):
        seleccion = self.tabla_errores.selection()
        self.editor.tag_remove("error_seleccionado", "1.0", "end")
        if not seleccion:
            return
        dato = self.errores_por_fila.get(seleccion[0])
        if dato is None:
            return
        lexema_visible = "<EOF>" if dato.encontrado == "EOF" else repr(dato.lexema)
        if dato.codigo == "E09" and len(dato.lexema) > 60:
            lexema_visible = (
                f"{dato.lexema[:60]!r}... (continúa hasta EOF; "
                f"{len(dato.lexema)} caracteres)"
            )
        detalle = (
            f"{dato.tipo} | Código: {dato.codigo}    Ubicación: línea {dato.linea}, columna {dato.columna}\n"
            f"{'Lexema encontrado' if dato.es_insercion else 'Lexema'}: {lexema_visible}\n"
            f"Descripción: {dato.mensaje}\n"
        )
        if dato.tipo == "Sintáctico":
            detalle += (f"Token encontrado: {dato.encontrado}\n"
                        f"Tokens esperados: {', '.join(dato.esperados)}\n")
        if dato.es_insercion:
            simbolo = ";" if dato.codigo == "ES09" else ")"
            detalle += (f"Insertar {simbolo!r} en la ubicación indicada.\n"
                        f"Detección: línea {dato.linea_encontrado}, columna {dato.columna_encontrado}.\n")
        detalle += f"Sugerencia: {self._sugerencia(dato.codigo)}"
        self._poner_detalle(self.detalle_error_widget, detalle)
        inicio, fin = self._rango_error(dato)
        self.editor.tag_configure(
            "error_seleccionado",
            background=FONDO_ERROR_ACTIVO if dato.tipo == "Léxico" else "#92400e"
        )
        self.editor.tag_add("error_seleccionado", inicio, fin)
        self.editor.tag_raise("error_seleccionado")

    def _ir_a_error(self, _evento=None):
        seleccion = self.tabla_errores.selection()
        if not seleccion:
            return
        dato = self.errores_por_fila.get(seleccion[0])
        if dato is None:
            return
        indice = self._posicion_error(dato)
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
        tipo = "Sintáctico" if codigo in ERRORES_SINTACTICOS else "Léxico"
        self._poner_detalle(
            self.detalle_catalogo_widget,
            f"Tipo: {tipo} | Código: {codigo}\nDescripción: {descripcion}\n"
            f"Sugerencia: {self._sugerencia(codigo)}"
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
