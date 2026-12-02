"""Ohmex Estudio: interfaz alternativa del analizador léxico y sintáctico.

Diseño independiente de ``interfaz.py`` (solo reutiliza de ella las
sugerencias y la unión de diagnósticos):

- Dos temas, claro ("cuaderno de ingeniería": papel crema y acento
  cobre) y oscuro (grafito cálido con el mismo cobre). Se cambia con el
  botón ☀ / ☾ de la cabecera o con Ctrl+T.
- Análisis en vivo (léxico + sintáctico): se vuelve a analizar al
  dejar de escribir.
- Editor con números de línea, coloreado de sintaxis y línea actual.
- Los errores se distinguen por fase en todos lados:
    ● léxico     → rojo, fondo relleno, círculo en el margen.
    ▲ sintáctico → azul, subrayado, triángulo en el margen y, si falta
                   un símbolo (; o )), una ficha "falta ;" en el Flujo.
- Panel de "Problemas" con filtros por fase y detalle del error
  seleccionado (token encontrado, esperados y sugerencia).
- Inspector con el recorrido de fases (Léxico → Sintáctico → AST),
  resumen, barra de distribución y cinco vistas: Flujo, Tokens,
  Símbolos, AST (con exportación a JSON y DOT) y Catálogo de errores.
- Barra de estado con el token o error que está bajo el cursor.

Solo usa la biblioteca estándar. Ejecutar con:
    python -m ohmex.interfaz_nueva
"""

import bisect
import re
import tkinter as tk
from collections import Counter, OrderedDict
from dataclasses import fields
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from tkinter import font as tkfont

from ohmex.errores import ERRORES_LEXICOS
from ohmex.errores_sintacticos import ERRORES_SINTACTICOS
from ohmex.exportacion_ast import etiqueta_nodo, exportar_dot, exportar_json
from ohmex.interfaz import (
    SUGERENCIAS, SUGERENCIAS_SINTACTICAS, reunir_diagnosticos,
)
from ohmex.lexer import analizar
from ohmex.nodos_ast import Nodo
from ohmex.parser import analizar_con_ast


RAIZ_PROYECTO = Path(__file__).resolve().parent.parent
CARPETA_EJEMPLOS = RAIZ_PROYECTO / "ejemplos"

# ----------------------------------------------------------------------
# Temas
# ----------------------------------------------------------------------
# Los dos temas tienen las mismas claves. Donde el tema claro repite un
# color (p. ej. "cobre" y "literal"), el oscuro también lo repite: así
# el cambio de tema puede traducir cada color al del otro tema.
TEMAS = {
    "claro": {
        "papel": "#f4efe4", "panel": "#faf6ee", "hoja": "#fffdf8",
        "margen": "#f2ecdf", "borde": "#e4dccb", "borde_fuerte": "#cdc2aa",
        "tinta": "#2b2925", "tinta_suave": "#6f685c",
        "tinta_tenue": "#a39b8b",
        "cobre": "#b45309", "cobre_hover": "#8f4207",
        "cobre_tinte": "#fbe7cc", "sobre_cobre": "#ffffff",
        "rojo": "#c2261d", "rojo_tinte": "#fde2de", "verde": "#2f7d32",
        "verde_tinte": "#e2efdb",
        "sintactico": "#2557d6", "sintactico_tinte": "#dfe8fb",
        "linea_actual": "#f7f0e0", "seleccion": "#f1d6ad",
        "reservada": "#6d28d9", "reservada_ficha": "#ece6fb",
        "identificador": "#0e7490", "identificador_ficha": "#d8f1f4",
        "literal": "#b45309", "literal_ficha": "#fbe7cc",
        "cadena": "#2f7d32", "cadena_ficha": "#e0f0da",
        "operador": "#be185d", "operador_ficha": "#fbe0eb",
        "puntuacion": "#78716c", "puntuacion_ficha": "#ece8df",
    },
    "oscuro": {
        "papel": "#141210", "panel": "#1c1a17", "hoja": "#181614",
        "margen": "#211e1a", "borde": "#2e2a25", "borde_fuerte": "#4a443c",
        "tinta": "#ece6da", "tinta_suave": "#b3aa9a",
        "tinta_tenue": "#7d7568",
        "cobre": "#e08a3c", "cobre_hover": "#f2a35c",
        "cobre_tinte": "#3a2919", "sobre_cobre": "#1b1308",
        "rojo": "#f2685b", "rojo_tinte": "#3c1f1b", "verde": "#86c46f",
        "verde_tinte": "#1f3121",
        "sintactico": "#7aa2f7", "sintactico_tinte": "#1d2740",
        "linea_actual": "#211e1b", "seleccion": "#4a3521",
        "reservada": "#b794f6", "reservada_ficha": "#2c2440",
        "identificador": "#5cc6d6", "identificador_ficha": "#16313a",
        "literal": "#e08a3c", "literal_ficha": "#3a2919",
        "cadena": "#86c46f", "cadena_ficha": "#1e3320",
        "operador": "#f06ba8", "operador_ficha": "#3a1c2b",
        "puntuacion": "#a8a196", "puntuacion_ficha": "#2a2723",
    },
}

CATEGORIAS = OrderedDict([
    ("reservada", "Reservadas"),
    ("identificador", "Identificadores"),
    ("literal", "Valores"),
    ("cadena", "Cadenas"),
    ("operador", "Operadores"),
    ("puntuacion", "Puntuación"),
])

# Opciones de color de los widgets de Tk que se traducen al cambiar tema
OPCIONES_COLOR = (
    "background", "foreground", "activebackground", "activeforeground",
    "highlightbackground", "highlightcolor", "insertbackground",
    "selectbackground", "selectforeground", "inactiveselectbackground",
    "disabledforeground", "troughcolor",
)

FUENTES_UI = ["Segoe UI", "Inter", "Noto Sans", "Cantarell", "DejaVu Sans"]
FUENTES_CODIGO = [
    "Consolas", "JetBrains Mono", "JetBrainsMono Nerd Font Mono",
    "Cascadia Code", "Fira Code", "Source Code Pro", "Hack",
    "Noto Sans Mono", "DejaVu Sans Mono",
]

COMENTARIO = re.compile(r"//[^\n]*|/\*.*?(?:\*/|\Z)", re.S)
CATEGORIAS_SIMBOLO = {"IDENTIFICADOR", "LITERAL", "CADENA"}

# Cada fase de error tiene su color (clave del tema) y su forma
FASES = OrderedDict([
    ("lexico", {"nombre": "Léxico", "simbolo": "●", "color": "rojo",
                "tinte": "rojo_tinte"}),
    ("sintactico", {"nombre": "Sintáctico", "simbolo": "▲",
                    "color": "sintactico", "tinte": "sintactico_tinte"}),
])

# Color de cada tipo de nodo del AST (reutiliza las categorías léxicas)
CATEGORIA_NODO = {
    "Programa": "reservada", "Subcircuito": "reservada",
    "Declaracion": "reservada", "Red": "reservada",
    "Medicion": "reservada", "Conexion": "operador",
    "OperacionBinaria": "operador", "Terminal": "identificador",
    "Identificador": "identificador", "Literal": "literal",
}


def categoria_token(tipo):
    if tipo.startswith("KW_"):
        return "reservada"
    if tipo.startswith("OP_"):
        return "operador"
    return {
        "IDENTIFICADOR": "identificador",
        "LITERAL": "literal",
        "CADENA": "cadena",
    }.get(tipo, "puntuacion")


def primera_fuente(candidatas, familias, respaldo):
    for nombre in candidatas:
        if nombre in familias:
            return nombre
    return tkfont.nametofont(respaldo).actual("family")


def visible(texto):
    """Lexema en una sola línea, apto para mostrarse en fichas o tablas."""
    return texto.replace("\n", "⏎").replace("\t", "⇥") or "∅"


def recortar(texto, maximo=40):
    return texto if len(texto) <= maximo else texto[:maximo - 1] + "…"


def simbolo_faltante(codigo):
    """Delimitador que el parser pide insertar (ES09 → ;, ES16 → ))."""
    return ";" if codigo == "ES09" else ")"


def sugerencia(codigo):
    return SUGERENCIAS_SINTACTICAS.get(
        codigo, SUGERENCIAS.get(codigo, "Revisa la secuencia indicada.")
    )


class EstudioOhmex:

    def __init__(self, ventana: tk.Tk, tema="claro"):
        self.ventana = ventana
        self.tema = tema
        self.c = TEMAS[tema]
        self.ventana.configure(bg=self.c["papel"])

        familias = set(tkfont.families(ventana))
        self.ui = primera_fuente(FUENTES_UI, familias, "TkDefaultFont")
        self.mono = primera_fuente(FUENTES_CODIGO, familias, "TkFixedFont")

        self.archivo_actual: Path | None = None
        self.hay_cambios = False
        self.tokens = []          # tokens válidos (sin EOF), como dicts
        self.errores = []         # errores léxicos, como dicts
        self.errores_sint = []    # errores sintácticos, como dicts
        self.fallo_parser = None  # excepción si el parser no terminó
        self.ast_actual = None
        self.codigo_ast = None    # texto con el que se generó el AST
        self._todos = []          # tokens y errores ordenados por posición
        self.inicios_tokens = []  # desplazamientos para buscar con bisect
        self.conteo = Counter()
        self.lineas_con_error = set()
        self.lineas_con_error_sint = set()
        self._filtro = "todos"
        self._problemas = {}
        self._filas_tokens = {}
        self._filas_simbolos = {}
        self._filas_ast = {}
        self._analisis_pendiente = None
        self._redibujo_pendiente = False
        self._vista_actual = None

        self.var_archivo = tk.StringVar()
        self.var_posicion = tk.StringVar(value="Ln 1, Col 1")
        self.var_token = tk.StringVar()

        self._estilos()
        self._construir()
        self._atajos()
        self._ajustar_a_pantalla()
        self.ventana.protocol("WM_DELETE_WINDOW", self.cerrar)

        ejemplo = CARPETA_EJEMPLOS / "filtro_rc.ohmex"
        if ejemplo.is_file():
            self._cargar_archivo(ejemplo)
        else:
            self._poner_texto("")
        self.editor.focus_set()

    # ==================================================================
    # Estilos y temas
    # ==================================================================
    def _estilos(self):
        c = self.c
        estilo = ttk.Style()
        estilo.theme_use("clam")

        estilo.configure(
            "Estudio.Treeview", background=c["hoja"],
            fieldbackground=c["hoja"], foreground=c["tinta"], rowheight=27,
            font=(self.mono, 10), bordercolor=c["hoja"],
            lightcolor=c["hoja"], darkcolor=c["hoja"]
        )
        estilo.layout("Estudio.Treeview", [
            ("Treeview.treearea", {"sticky": "nswe"}),
        ])
        estilo.map(
            "Estudio.Treeview",
            background=[("selected", c["cobre_tinte"])],
            foreground=[("selected", c["tinta"])],
        )
        estilo.configure(
            "Estudio.Treeview.Heading", background=c["panel"],
            foreground=c["tinta_suave"], font=(self.ui, 9, "bold"),
            relief="flat", padding=(8, 6), bordercolor=c["borde"],
            lightcolor=c["panel"], darkcolor=c["panel"]
        )
        estilo.map(
            "Estudio.Treeview.Heading", background=[("active", c["margen"])]
        )

        for orientacion, eje in (("Vertical", "ns"), ("Horizontal", "ew")):
            nombre = f"{orientacion}.TScrollbar"
            estilo.layout(nombre, [
                (f"{orientacion}.Scrollbar.trough", {
                    "sticky": eje, "children": [
                        (f"{orientacion}.Scrollbar.thumb", {
                            "expand": "1", "sticky": "nswe"
                        }),
                    ],
                }),
            ])
            estilo.configure(
                nombre, troughcolor=c["hoja"], background=c["borde"],
                bordercolor=c["hoja"], lightcolor=c["borde"],
                darkcolor=c["borde"], gripcount=0, arrowsize=9,
                relief="flat"
            )
            activos = [("pressed", c["tinta_tenue"]),
                       ("active", c["borde_fuerte"])]
            estilo.map(
                nombre, background=activos, lightcolor=activos,
                darkcolor=activos
            )

    def cambiar_tema(self):
        anterior = self.c
        self.tema = "oscuro" if self.tema == "claro" else "claro"
        self.c = TEMAS[self.tema]

        # Traducción color a color entre los dos temas
        mapa = {
            anterior[clave].lower(): self.c[clave] for clave in anterior
        }
        self._traducir_colores(self.ventana, mapa)

        self._estilos()
        self._configurar_marcas_editor()
        self._configurar_marcas_flujo()
        for tabla in (
            self.tabla_tokens, self.tabla_simbolos, self.tabla_catalogo,
            self.tabla_problemas, self.tabla_ast,
        ):
            self._configurar_marcas_tabla(tabla)
        self.boton_tema.configure(text=self._icono_tema())
        self.mostrar_vista(self._vista_actual)
        self._pintar_filtros()
        self._dibujar_distribucion()
        self._programar_redibujo()

    def _traducir_colores(self, widget, mapa):
        for opcion in OPCIONES_COLOR:
            try:
                valor = str(widget.cget(opcion))
            except tk.TclError:
                continue
            nuevo = mapa.get(valor.lower())
            if nuevo:
                widget.configure(**{opcion: nuevo})
        for hijo in widget.winfo_children():
            self._traducir_colores(hijo, mapa)

    def _icono_tema(self):
        # Muestra el tema al que se cambiará
        return "☀" if self.tema == "oscuro" else "☾"

    def _boton(self, padre, texto, accion, primario=False):
        c = self.c
        if primario:
            boton = tk.Button(
                padre, text=texto, command=accion,
                font=(self.ui, 10, "bold"), bg=c["cobre"],
                fg=c["sobre_cobre"], activebackground=c["cobre_hover"],
                activeforeground=c["sobre_cobre"], padx=14
            )
            claves = ("cobre", "cobre_hover", "sobre_cobre", "sobre_cobre")
        else:
            boton = tk.Button(
                padre, text=texto, command=accion, font=(self.ui, 10),
                bg=c["panel"], fg=c["tinta_suave"],
                activebackground=c["margen"], activeforeground=c["tinta"],
                padx=10
            )
            claves = ("panel", "margen", "tinta_suave", "tinta")
        boton.configure(
            relief="flat", bd=0, highlightthickness=0, pady=6,
            cursor="hand2"
        )
        normal, encima, color, color_encima = claves
        # Se lee self.c al momento del evento para respetar el tema actual
        boton.bind("<Enter>", lambda e: boton.configure(
            bg=self.c[encima], fg=self.c[color_encima]))
        boton.bind("<Leave>", lambda e: boton.configure(
            bg=self.c[normal], fg=self.c[color]))
        return boton

    def _linea(self, padre, orient="h"):
        if orient == "h":
            return tk.Frame(padre, bg=self.c["borde"], height=1)
        return tk.Frame(padre, bg=self.c["borde"], width=1)

    # ==================================================================
    # Construcción
    # ==================================================================
    def _construir(self):
        c = self.c
        self._construir_cabecera()
        self._construir_barra_estado()

        cuerpo = tk.PanedWindow(
            self.ventana, orient="horizontal", bg=c["papel"], bd=0,
            sashwidth=10, sashrelief="flat", sashcursor="sb_h_double_arrow"
        )
        cuerpo.pack(fill="both", expand=True, padx=14, pady=12)

        izquierda = tk.PanedWindow(
            cuerpo, orient="vertical", bg=c["papel"], bd=0,
            sashwidth=10, sashrelief="flat", sashcursor="sb_v_double_arrow"
        )
        inspector = tk.Frame(
            cuerpo, bg=c["panel"], highlightthickness=1,
            highlightbackground=c["borde"], highlightcolor=c["borde"]
        )
        cuerpo.add(izquierda, minsize=420, stretch="always", width=720)
        cuerpo.add(inspector, minsize=440, stretch="always")

        editor = self._construir_editor(izquierda)
        problemas = self._construir_problemas(izquierda)
        izquierda.add(editor, minsize=200, stretch="always")
        izquierda.add(problemas, minsize=140, height=190, stretch="never")

        self._construir_inspector(inspector)

    def _construir_cabecera(self):
        c = self.c
        cabecera = tk.Frame(self.ventana, bg=c["panel"], padx=16, pady=10)
        cabecera.pack(fill="x")
        self._linea(self.ventana).pack(fill="x")

        marca = tk.Frame(cabecera, bg=c["panel"])
        marca.pack(side="left")
        tk.Label(
            marca, text="Ω", bg=c["cobre"], fg=c["sobre_cobre"], width=2,
            font=(self.ui, 14, "bold")
        ).pack(side="left", padx=(0, 10))
        tk.Label(
            marca, text="ohmex", bg=c["panel"], fg=c["tinta"],
            font=(self.ui, 15, "bold")
        ).pack(side="left")
        tk.Label(
            marca, text="estudio léxico · sintáctico", bg=c["panel"],
            fg=c["tinta_tenue"],
            font=(self.ui, 10)
        ).pack(side="left", padx=(8, 0), pady=(4, 0))

        self._linea(cabecera, "v").pack(side="left", fill="y", padx=16)
        tk.Label(
            cabecera, textvariable=self.var_archivo, bg=c["panel"],
            fg=c["tinta_suave"], font=(self.mono, 10)
        ).pack(side="left")

        self._boton(
            cabecera, "▶  Analizar", self.analizar_ahora, primario=True
        ).pack(side="right")
        self._linea(cabecera, "v").pack(side="right", fill="y", padx=10)

        # Botón chiquito para cambiar entre tema claro y oscuro
        self.boton_tema = self._boton(
            cabecera, self._icono_tema(), self.cambiar_tema
        )
        self.boton_tema.configure(font=(self.ui, 13), padx=8, pady=2)
        self.boton_tema.pack(side="right", padx=(4, 0))

        ejemplos = tk.Menubutton(
            cabecera, text="Ejemplos ▾", bg=c["panel"], fg=c["tinta_suave"],
            activebackground=c["margen"], activeforeground=c["tinta"],
            font=(self.ui, 10), relief="flat", bd=0, highlightthickness=0,
            padx=10, pady=6, cursor="hand2"
        )
        menu = tk.Menu(
            ejemplos, tearoff=False, bg=c["hoja"], fg=c["tinta"],
            activebackground=c["cobre_tinte"], activeforeground=c["tinta"],
            font=(self.ui, 10), bd=1, relief="solid"
        )
        menu.add_command(
            label="Filtro RC (válido)",
            command=lambda: self.cargar_ejemplo("filtro_rc.ohmex")
        )
        menu.add_command(
            label="Circuito completo (válido)",
            command=lambda: self.cargar_ejemplo(
                "pruebas_finales/circuito_completo.ohmex")
        )
        menu.add_separator()
        for etiqueta, archivo in [
            ("● Errores léxicos", "prueba_errores.ohmex"),
            ("▲ Errores sintácticos", "prueba_errores_sintacticos.ohmex"),
            ("●▲ Errores mixtos", "prueba_errores_mixtos.ohmex"),
            ("●▲ Errores combinados",
             "pruebas_finales/errores_combinados.ohmex"),
        ]:
            menu.add_command(
                label=etiqueta,
                command=lambda a=archivo: self.cargar_ejemplo(a)
            )
        ejemplos.configure(menu=menu)
        ejemplos.pack(side="right")

        for texto, accion in [
            ("Guardar como", self.guardar_como),
            ("Guardar", self.guardar),
            ("Abrir", self.abrir),
            ("Nuevo", self.nuevo),
        ]:
            self._boton(cabecera, texto, accion).pack(side="right")

    def _construir_barra_estado(self):
        c = self.c
        # Se empaca antes que el cuerpo para que nunca se quede sin sitio
        barra = tk.Frame(self.ventana, bg=c["panel"], padx=16, pady=6)
        barra.pack(side="bottom", fill="x")
        self._linea(self.ventana).pack(side="bottom", fill="x")

        self.estado = tk.Label(
            barra, bg=c["panel"], fg=c["verde"], font=(self.ui, 10, "bold")
        )
        self.estado.pack(side="left")
        self.estado_sint = tk.Label(
            barra, bg=c["panel"], fg=c["sintactico"],
            font=(self.ui, 10, "bold")
        )
        self.estado_sint.pack(side="left", padx=(12, 0))
        self._linea(barra, "v").pack(side="left", fill="y", padx=12)
        tk.Label(
            barra, textvariable=self.var_token, bg=c["panel"],
            fg=c["tinta_suave"], font=(self.mono, 10)
        ).pack(side="left")

        tk.Label(
            barra, text="UTF-8 · .ohmex", bg=c["panel"], fg=c["tinta_tenue"],
            font=(self.ui, 9)
        ).pack(side="right")
        tk.Label(
            barra, textvariable=self.var_posicion, bg=c["panel"],
            fg=c["tinta_suave"], font=(self.ui, 10)
        ).pack(side="right", padx=(0, 16))

    # ------------------------------------------------------------------
    # Editor
    # ------------------------------------------------------------------
    def _construir_editor(self, padre):
        c = self.c
        marco = tk.Frame(
            padre, bg=c["hoja"], highlightthickness=1,
            highlightbackground=c["borde"], highlightcolor=c["borde"]
        )
        marco.grid_rowconfigure(0, weight=1)
        marco.grid_columnconfigure(1, weight=1)

        self.margen = tk.Canvas(
            marco, width=52, bg=c["margen"], highlightthickness=0, bd=0
        )
        self.margen.grid(row=0, column=0, sticky="ns")

        barra_y = ttk.Scrollbar(marco, orient="vertical")
        barra_x = ttk.Scrollbar(marco, orient="horizontal")
        self.editor = tk.Text(
            marco, wrap="none", undo=True, maxundo=-1,
            bg=c["hoja"], fg=c["tinta"], insertbackground=c["cobre"],
            insertwidth=2, selectbackground=c["seleccion"],
            selectforeground=c["tinta"],
            inactiveselectbackground=c["seleccion"],
            font=(self.mono, 12), bd=0, highlightthickness=0,
            padx=14, pady=10, spacing1=4, spacing3=1, tabs=("32p",),
            width=40, height=10
        )
        self.editor.grid(row=0, column=1, sticky="nsew")
        barra_y.grid(row=0, column=2, sticky="ns")
        barra_x.grid(row=1, column=1, columnspan=2, sticky="ew")

        def al_desplazar(inicio, fin):
            barra_y.set(inicio, fin)
            self._programar_redibujo()

        self.editor.configure(
            yscrollcommand=al_desplazar, xscrollcommand=barra_x.set
        )
        barra_y.configure(command=self.editor.yview)
        barra_x.configure(command=self.editor.xview)

        # Marcas: el orden de creación define la prioridad
        self.editor.tag_configure("linea_actual")
        for clave in CATEGORIAS:
            self.editor.tag_configure(f"sx_{clave}")
        self.editor.tag_configure(
            "sx_comentario", font=(self.mono, 12, "italic")
        )
        self.editor.tag_configure("error", underline=True)
        self.editor.tag_configure("error_sint", underline=True)
        self.editor.tag_configure("destello")
        self.editor.tag_raise("sel")
        self._configurar_marcas_editor()

        self.editor.bind("<<Modified>>", self._editor_modificado)
        for evento in ("<KeyRelease>", "<ButtonRelease-1>", "<FocusIn>"):
            self.editor.bind(
                evento, lambda e: self._cursor_movido(), add="+"
            )
        self.editor.bind(
            "<Configure>", lambda e: self._programar_redibujo(), add="+"
        )
        self.editor.bind(
            "<FocusIn>", lambda e: marco.configure(
                highlightbackground=self.c["cobre"]), add="+"
        )
        self.editor.bind(
            "<FocusOut>", lambda e: marco.configure(
                highlightbackground=self.c["borde"]), add="+"
        )
        return marco

    def _configurar_marcas_editor(self):
        c = self.c
        self.editor.tag_configure("linea_actual", background=c["linea_actual"])
        for clave in CATEGORIAS:
            self.editor.tag_configure(f"sx_{clave}", foreground=c[clave])
        self.editor.tag_configure(
            "sx_comentario", foreground=c["tinta_tenue"]
        )
        self.editor.tag_configure("error", background=c["rojo_tinte"])
        self.editor.tag_configure(
            "error_sint", background=c["sintactico_tinte"]
        )
        try:
            self.editor.tag_configure("error", underlinefg=c["rojo"])
            self.editor.tag_configure(
                "error_sint", underlinefg=c["sintactico"]
            )
        except tk.TclError:
            pass
        self.editor.tag_configure("destello", background=c["cobre_tinte"])

    # ------------------------------------------------------------------
    # Panel de problemas
    # ------------------------------------------------------------------
    def _construir_problemas(self, padre):
        c = self.c
        marco = tk.Frame(
            padre, bg=c["hoja"], highlightthickness=1,
            highlightbackground=c["borde"], highlightcolor=c["borde"]
        )
        cabeza = tk.Frame(marco, bg=c["panel"], padx=12, pady=6)
        cabeza.pack(fill="x")
        tk.Label(
            cabeza, text="PROBLEMAS", bg=c["panel"], fg=c["tinta_suave"],
            font=(self.ui, 9, "bold")
        ).pack(side="left", padx=(0, 10))

        # Filtros por fase: funcionan también como contadores
        self.filtros = {}
        for clave, texto in [
            ("todos", "Todos"),
            ("lexico", f"{FASES['lexico']['simbolo']} Léxicos"),
            ("sintactico", f"{FASES['sintactico']['simbolo']} Sintácticos"),
        ]:
            chip = tk.Label(
                cabeza, text=f"{texto}  0", bg=c["margen"],
                fg=c["tinta_suave"], font=(self.ui, 9, "bold"), padx=8,
                pady=1, cursor="hand2"
            )
            chip.pack(side="left", padx=(0, 6))
            chip.bind("<Button-1>", lambda e, k=clave: self.filtrar(k))
            self.filtros[clave] = (chip, texto)
        self._linea(marco).pack(fill="x")

        # Detalle del problema seleccionado (abajo, siempre visible)
        self.detalle_problema = tk.Label(
            marco, bg=c["panel"], fg=c["tinta_suave"], font=(self.ui, 9),
            anchor="w", justify="left", padx=12, pady=6
        )
        self.detalle_problema.pack(side="bottom", fill="x")
        self.detalle_problema.bind(
            "<Configure>", lambda e: self.detalle_problema.configure(
                wraplength=max(200, e.width - 24))
        )
        self._linea(marco).pack(side="bottom", fill="x")

        self.contenido_problemas = tk.Frame(marco, bg=c["hoja"])
        self.contenido_problemas.pack(fill="both", expand=True)

        self.sin_problemas = tk.Label(
            self.contenido_problemas,
            text="✓  Sin problemas léxicos ni sintácticos",
            bg=c["hoja"], fg=c["verde"], font=(self.ui, 10), anchor="w",
            padx=14
        )
        self.tabla_problemas = ttk.Treeview(
            self.contenido_problemas,
            columns=("fase", "codigo", "mensaje", "pos"),
            show="", style="Estudio.Treeview", selectmode="browse",
            height=3
        )
        self.tabla_problemas.column("fase", width=110, stretch=False)
        self.tabla_problemas.column("codigo", width=56, stretch=False)
        self.tabla_problemas.column("mensaje", width=360, stretch=True)
        self.tabla_problemas.column(
            "pos", width=110, stretch=False, anchor="e"
        )
        self._configurar_marcas_tabla(self.tabla_problemas)
        self.tabla_problemas.bind(
            "<<TreeviewSelect>>", self._problema_elegido
        )
        return marco

    def filtrar(self, clave):
        self._filtro = clave
        self._llenar_problemas()

    def _pintar_filtros(self):
        c = self.c
        totales = {
            "todos": len(self.errores) + len(self.errores_sint),
            "lexico": len(self.errores),
            "sintactico": len(self.errores_sint),
        }
        for clave, (chip, texto) in self.filtros.items():
            total = totales[clave]
            activo = clave == self._filtro
            if clave in FASES:
                fuerte = c[FASES[clave]["color"]]
                suave = c[FASES[clave]["tinte"]]
            else:
                fuerte, suave = c["cobre"], c["cobre_tinte"]
            if activo:
                # Filtro activo: color lleno de su fase
                fondo, color = fuerte, c["hoja"]
            elif total:
                fondo, color = suave, fuerte
            else:
                fondo, color = c["margen"], c["tinta_suave"]
            chip.configure(text=f"{texto}  {total}", bg=fondo, fg=color)

    # ------------------------------------------------------------------
    # Inspector
    # ------------------------------------------------------------------
    def _construir_inspector(self, padre):
        c = self.c
        resumen = tk.Frame(padre, bg=c["panel"], padx=18, pady=14)
        resumen.pack(fill="x")

        # Recorrido de fases: Léxico → Sintáctico → AST
        recorrido = tk.Frame(resumen, bg=c["panel"])
        recorrido.pack(fill="x", pady=(0, 12))
        self.fases = {}
        for indice, clave in enumerate(("lexico", "sintactico", "ast")):
            if indice:
                tk.Label(
                    recorrido, text="→", bg=c["panel"], fg=c["tinta_tenue"],
                    font=(self.ui, 10)
                ).pack(side="left", padx=4)
            chip = tk.Label(
                recorrido, bg=c["margen"], fg=c["tinta_suave"],
                font=(self.ui, 9, "bold"), padx=9, pady=3
            )
            chip.pack(side="left")
            self.fases[clave] = chip

        cifras = tk.Frame(resumen, bg=c["panel"])
        cifras.pack(fill="x")
        self.cifras = {}
        for clave, titulo in [
            ("tokens", "tokens"), ("simbolos", "símbolos"),
            ("lexico", "léxicos"), ("sintactico", "sintácticos"),
        ]:
            bloque = tk.Frame(cifras, bg=c["panel"])
            bloque.pack(side="left", padx=(0, 20))
            numero = tk.Label(
                bloque, text="0", bg=c["panel"], fg=c["tinta"],
                font=(self.ui, 20, "bold")
            )
            numero.pack(side="left")
            tk.Label(
                bloque, text=titulo, bg=c["panel"], fg=c["tinta_tenue"],
                font=(self.ui, 10)
            ).pack(side="left", padx=(6, 0), pady=(10, 0))
            self.cifras[clave] = numero

        self.distribucion = tk.Canvas(
            resumen, height=8, bg=c["margen"], highlightthickness=0, bd=0
        )
        self.distribucion.pack(fill="x", pady=(12, 8))
        self.distribucion.bind(
            "<Configure>", lambda e: self._dibujar_distribucion()
        )

        leyenda = tk.Frame(resumen, bg=c["panel"])
        leyenda.pack(fill="x")
        self.leyenda = {}
        for indice, (clave, nombre) in enumerate(CATEGORIAS.items()):
            celda = tk.Frame(leyenda, bg=c["panel"])
            celda.grid(row=indice // 3, column=indice % 3, sticky="w",
                       padx=(0, 18), pady=1)
            tk.Frame(celda, bg=c[clave], width=8, height=8).pack(
                side="left", padx=(0, 6)
            )
            etiqueta = tk.Label(
                celda, text=f"{nombre}  0", bg=c["panel"],
                fg=c["tinta_suave"], font=(self.ui, 9)
            )
            etiqueta.pack(side="left")
            self.leyenda[clave] = (etiqueta, nombre)

        self._linea(padre).pack(fill="x")

        # Selector de vistas (pestañas subrayadas)
        selector = tk.Frame(padre, bg=c["panel"], padx=10)
        selector.pack(fill="x")
        self._linea(padre).pack(fill="x")
        contenedor = tk.Frame(padre, bg=c["hoja"])
        contenedor.pack(fill="both", expand=True)
        contenedor.grid_rowconfigure(0, weight=1)
        contenedor.grid_columnconfigure(0, weight=1)

        self.vistas = OrderedDict([
            ("Flujo", self._vista_flujo(contenedor)),
            ("Tokens", self._vista_tokens(contenedor)),
            ("Símbolos", self._vista_simbolos(contenedor)),
            ("AST", self._vista_ast(contenedor)),
            ("Catálogo", self._vista_catalogo(contenedor)),
        ])
        self.pestanas = {}
        for nombre, vista in self.vistas.items():
            vista.grid(row=0, column=0, sticky="nsew")
            pestana = tk.Frame(selector, bg=c["panel"])
            pestana.pack(side="left", padx=(0, 4))
            texto = tk.Label(
                pestana, text=nombre, bg=c["panel"], fg=c["tinta_suave"],
                font=(self.ui, 10), padx=10, pady=8, cursor="hand2"
            )
            texto.pack()
            subrayado = tk.Frame(pestana, bg=c["panel"], height=2)
            subrayado.pack(fill="x")
            texto.bind(
                "<Button-1>", lambda e, n=nombre: self.mostrar_vista(n)
            )
            texto.bind(
                "<Enter>", lambda e, t=texto: t.configure(fg=self.c["tinta"])
            )
            texto.bind("<Leave>", lambda e, n=nombre, t=texto: t.configure(
                fg=self.c["tinta"] if self._vista_actual == n
                else self.c["tinta_suave"]))
            self.pestanas[nombre] = (texto, subrayado)
        self.mostrar_vista("Flujo")

    def _tabla(self, padre, columnas):
        marco = tk.Frame(padre, bg=self.c["hoja"])
        marco.grid_rowconfigure(0, weight=1)
        marco.grid_columnconfigure(0, weight=1)
        tabla = ttk.Treeview(
            marco, columns=[clave for clave, _t, _a, _e in columnas],
            show="headings", style="Estudio.Treeview", selectmode="browse",
            height=4
        )
        for clave, titulo, ancho, estirar in columnas:
            tabla.heading(clave, text=titulo, anchor="w")
            tabla.column(
                clave, width=ancho, minwidth=40, stretch=estirar, anchor="w"
            )
        barra_y = ttk.Scrollbar(marco, orient="vertical", command=tabla.yview)
        barra_x = ttk.Scrollbar(
            marco, orient="horizontal", command=tabla.xview
        )
        tabla.configure(
            yscrollcommand=barra_y.set, xscrollcommand=barra_x.set
        )
        tabla.grid(row=0, column=0, sticky="nsew")
        barra_y.grid(row=0, column=1, sticky="ns")
        barra_x.grid(row=1, column=0, sticky="ew")
        self._configurar_marcas_tabla(tabla)
        return marco, tabla

    def _configurar_marcas_tabla(self, tabla):
        c = self.c
        tabla.tag_configure("par", background=c["panel"])
        for clave in CATEGORIAS:
            tabla.tag_configure(clave, foreground=c[clave])
        tabla.tag_configure("error", foreground=c["rojo"])
        for fase, datos in FASES.items():
            tabla.tag_configure(fase, foreground=c[datos["color"]])
            tabla.tag_configure(
                f"presente_{fase}", background=c[datos["tinte"]],
                foreground=c[datos["color"]]
            )

    def _vista_flujo(self, padre):
        c = self.c
        marco = tk.Frame(padre, bg=c["hoja"])
        marco.grid_rowconfigure(0, weight=1)
        marco.grid_columnconfigure(0, weight=1)
        barra = ttk.Scrollbar(marco, orient="vertical")
        self.flujo = tk.Text(
            marco, wrap="word", bg=c["hoja"], fg=c["tinta"], bd=0,
            highlightthickness=0, font=(self.mono, 11), padx=14, pady=12,
            spacing1=5, spacing3=5, cursor="arrow", height=4, width=30,
            yscrollcommand=barra.set
        )
        barra.configure(command=self.flujo.yview)
        self.flujo.grid(row=0, column=0, sticky="nsew")
        barra.grid(row=0, column=1, sticky="ns")

        self.flujo.tag_configure("num", font=(self.mono, 9))
        self.flujo.tag_configure("vacio", font=(self.ui, 10))
        for clave in CATEGORIAS:
            self.flujo.tag_configure(f"ficha_{clave}")
        self.flujo.tag_configure(
            "ficha_error", font=(self.mono, 11, "bold")
        )
        self.flujo.tag_configure("ficha_eof", font=(self.mono, 9))
        # Token donde el parser detectó un error (tiene prioridad sobre
        # el color de su categoría porque se crea después)
        self.flujo.tag_configure("ficha_sint", underline=True)
        # Símbolo que falta: ficha "fantasma" que no existe en el código
        self.flujo.tag_configure(
            "ficha_falta", font=(self.mono, 10, "bold italic")
        )
        self.flujo.tag_configure("encima", relief="solid", borderwidth=1)
        self._configurar_marcas_flujo()
        self.flujo.configure(state="disabled")
        return marco

    def _configurar_marcas_flujo(self):
        c = self.c
        self.flujo.tag_configure("num", foreground=c["tinta_tenue"])
        self.flujo.tag_configure("vacio", foreground=c["tinta_tenue"])
        for clave in CATEGORIAS:
            self.flujo.tag_configure(
                f"ficha_{clave}", foreground=c[clave],
                background=c[f"{clave}_ficha"]
            )
        self.flujo.tag_configure(
            "ficha_error", foreground=c["rojo"], background=c["rojo_tinte"]
        )
        self.flujo.tag_configure("ficha_eof", foreground=c["tinta_tenue"])
        self.flujo.tag_configure(
            "ficha_sint", foreground=c["sintactico"],
            background=c["sintactico_tinte"]
        )
        self.flujo.tag_configure(
            "ficha_falta", foreground=c["hoja"], background=c["sintactico"]
        )

    def _vista_tokens(self, padre):
        marco, self.tabla_tokens = self._tabla(padre, [
            ("pos", "Ln:Col", 70, False),
            ("tipo", "Tipo", 170, False),
            ("lexema", "Lexema", 150, False),
            ("valor", "Valor", 220, True),
        ])
        self.tabla_tokens.bind("<<TreeviewSelect>>", self._token_elegido)
        return marco

    def _vista_simbolos(self, padre):
        contenedor = tk.Frame(padre, bg=self.c["hoja"])
        marco, self.tabla_simbolos = self._tabla(contenedor, [
            ("lexema", "Símbolo", 150, False),
            ("categoria", "Categoría", 130, False),
            ("pos", "1.ª aparición", 105, False),
            ("usos", "Usos", 60, False),
            ("valor", "Valor léxico", 200, True),
        ])
        tk.Label(
            contenedor,
            text="Tabla preliminar: identificadores, literales y cadenas; "
                 "sin tipos ni relaciones semánticas.",
            bg=self.c["hoja"], fg=self.c["tinta_tenue"], font=(self.ui, 9),
            anchor="w", padx=12, pady=6
        ).pack(side="bottom", fill="x")
        marco.pack(fill="both", expand=True)
        self.tabla_simbolos.bind("<<TreeviewSelect>>", self._simbolo_elegido)
        return contenedor

    def _vista_ast(self, padre):
        c = self.c
        contenedor = tk.Frame(padre, bg=c["hoja"])

        herramientas = tk.Frame(contenedor, bg=c["hoja"], padx=8, pady=6)
        herramientas.pack(fill="x")
        self.botones_ast = {}
        for clave, texto, accion in [
            ("expandir", "Expandir", lambda: self._abrir_ramas_ast(True)),
            ("contraer", "Contraer", lambda: self._abrir_ramas_ast(False)),
            ("dot", "Exportar DOT", lambda: self._exportar_ast("dot")),
            ("json", "Exportar JSON", lambda: self._exportar_ast("json")),
        ]:
            boton = self._boton(herramientas, texto, accion)
            boton.configure(
                font=(self.ui, 9), padx=8, pady=3,
                disabledforeground=c["tinta_tenue"]
            )
            boton.pack(side="left" if clave in ("expandir", "contraer")
                       else "right", padx=(0, 4))
            self.botones_ast[clave] = boton
        self._linea(contenedor).pack(fill="x")

        self.detalle_ast = tk.Label(
            contenedor, bg=c["panel"], fg=c["tinta_suave"],
            font=(self.mono, 9), anchor="w", justify="left", padx=12,
            pady=6
        )
        self.detalle_ast.pack(side="bottom", fill="x")
        self._linea(contenedor).pack(side="bottom", fill="x")

        zona = tk.Frame(contenedor, bg=c["hoja"])
        zona.pack(fill="both", expand=True)
        marco, self.tabla_ast = self._tabla(zona, [
            ("pos", "Ln:Col", 70, False),
        ])
        self.tabla_ast.configure(show="tree headings")
        self.tabla_ast.heading("#0", text="Estructura", anchor="w")
        self.tabla_ast.column("#0", width=340, minwidth=200, stretch=True)
        marco.pack(fill="both", expand=True)
        self.tabla_ast.bind("<<TreeviewSelect>>", self._nodo_elegido)

        # Mensaje encima del árbol cuando no hay AST
        self.ast_vacio = tk.Label(
            zona, bg=c["hoja"], fg=c["tinta_tenue"], font=(self.ui, 10),
            justify="center"
        )
        return contenedor

    def _vista_catalogo(self, padre):
        marco, self.tabla_catalogo = self._tabla(padre, [
            ("codigo", "Código", 70, False),
            ("fase", "Fase", 120, False),
            ("descripcion", "Descripción", 440, True),
        ])
        return marco

    def mostrar_vista(self, nombre):
        self._vista_actual = nombre
        self.vistas[nombre].tkraise()
        for clave, (texto, subrayado) in self.pestanas.items():
            activo = clave == nombre
            texto.configure(
                fg=self.c["tinta"] if activo else self.c["tinta_suave"],
                font=(self.ui, 10, "bold" if activo else "normal")
            )
            subrayado.configure(
                bg=self.c["cobre"] if activo else self.c["panel"]
            )

    # ==================================================================
    # Atajos y ventana
    # ==================================================================
    def _atajos(self):
        atajos = {
            "<Control-n>": self.nuevo, "<Control-N>": self.nuevo,
            "<Control-o>": self.abrir, "<Control-O>": self.abrir,
            "<Control-s>": self.guardar, "<Control-S>": self.guardar,
            "<Control-Shift-S>": self.guardar_como,
            "<Control-t>": self.cambiar_tema, "<Control-T>": self.cambiar_tema,
            "<F5>": self.analizar_ahora,
        }
        for secuencia, accion in atajos.items():
            manejador = lambda e, a=accion: (a(), "break")[1]
            self.ventana.bind_all(secuencia, manejador)
            # En el editor también, para evitar el comportamiento por
            # defecto del widget Text (Ctrl+O inserta un salto de línea,
            # Ctrl+T intercambia letras).
            self.editor.bind(secuencia, manejador)

    def _ajustar_a_pantalla(self, ancho=1360, alto=820):
        pantalla_ancho = self.ventana.winfo_screenwidth()
        pantalla_alto = self.ventana.winfo_screenheight()
        disponible_ancho = pantalla_ancho - 40
        disponible_alto = pantalla_alto - 100
        self.ventana.minsize(
            min(980, disponible_ancho), min(600, disponible_alto)
        )
        if ancho <= disponible_ancho and alto <= disponible_alto:
            x = (pantalla_ancho - ancho) // 2
            y = max(0, (pantalla_alto - alto) // 2 - 20)
            self.ventana.geometry(f"{ancho}x{alto}+{x}+{y}")
            return
        self.ventana.geometry(f"{disponible_ancho}x{disponible_alto}+0+0")
        for maximizar in (
            lambda: self.ventana.state("zoomed"),
            lambda: self.ventana.attributes("-zoomed", 1),
        ):
            try:
                maximizar()
                return
            except tk.TclError:
                continue

    # ==================================================================
    # Archivos
    # ==================================================================
    def _actualizar_titulo(self):
        nombre = self.archivo_actual.name if self.archivo_actual else "sin título"
        marca = " ●" if self.hay_cambios else ""
        self.ventana.title(f"Ohmex Estudio — {nombre}{marca}")
        self.var_archivo.set(f"{nombre}{marca}")

    def _confirmar_cambios(self):
        if not self.hay_cambios:
            return True
        respuesta = messagebox.askyesnocancel(
            "Cambios sin guardar",
            "¿Deseas guardar los cambios antes de continuar?"
        )
        if respuesta is None:
            return False
        if respuesta:
            return self.guardar()
        return True

    def _poner_texto(self, contenido, ruta=None):
        self.editor.delete("1.0", "end")
        self.editor.insert("1.0", contenido)
        self.editor.edit_reset()
        self.editor.edit_modified(False)
        self.editor.mark_set("insert", "1.0")
        self.editor.see("1.0")
        self.archivo_actual = ruta
        self.hay_cambios = False
        self._actualizar_titulo()
        self.analizar_ahora(cambiar_vista=False)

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
        self._actualizar_titulo()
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

    def cerrar(self):
        if self._confirmar_cambios():
            self.ventana.destroy()

    # ==================================================================
    # Análisis en vivo
    # ==================================================================
    def _editor_modificado(self, _evento=None):
        if not self.editor.edit_modified():
            return
        self.editor.edit_modified(False)
        if not self.hay_cambios:
            self.hay_cambios = True
            self._actualizar_titulo()
        self._programar_redibujo()
        if self._analisis_pendiente is not None:
            self.ventana.after_cancel(self._analisis_pendiente)
        self._analisis_pendiente = self.ventana.after(
            300, lambda: self.analizar_ahora(cambiar_vista=False)
        )

    def analizar_ahora(self, cambiar_vista=True):
        if self._analisis_pendiente is not None:
            self.ventana.after_cancel(self._analisis_pendiente)
            self._analisis_pendiente = None

        codigo = self.editor.get("1.0", "end-1c")
        try:
            crudos = analizar(codigo)
        except Exception as exc:
            self.estado.configure(
                text=f"●  El analizador falló: {exc}", fg=self.c["rojo"]
            )
            return

        inicios = [0]
        for linea in codigo.split("\n"):
            inicios.append(inicios[-1] + len(linea) + 1)

        def desplazamiento(linea, columna):
            if linea - 1 >= len(inicios):
                return len(codigo)
            return inicios[linea - 1] + columna - 1

        # Segunda fase. Si el parser falla por un error interno se
        # conservan los resultados léxicos.
        self.fallo_parser = None
        ast, errores_parser = None, []
        try:
            ast, errores_parser = analizar_con_ast(crudos)
        except Exception as exc:  # noqa: BLE001 - se informa en la UI
            self.fallo_parser = exc

        self.tokens = []
        for token in crudos:
            if token.tipo in ("EOF", "ERROR_LEXICO"):
                continue
            inicio = desplazamiento(token.linea, token.columna)
            self.tokens.append({
                "tipo": token.tipo, "lexema": token.lexema,
                "linea": token.linea, "columna": token.columna,
                "valor": token.valor, "cat": categoria_token(token.tipo),
                "inicio": inicio, "fin": inicio + max(1, len(token.lexema)),
            })

        self.errores, self.errores_sint = [], []
        for dato in reunir_diagnosticos(crudos, errores_parser):
            inicio = desplazamiento(dato.linea, dato.columna)
            error = {
                "codigo": dato.codigo, "lexema": dato.lexema,
                "mensaje": dato.mensaje, "linea": dato.linea,
                "columna": dato.columna, "inicio": inicio,
            }
            if dato.tipo == "Léxico":
                error.update(fase="lexico", fin=inicio + max(1, len(dato.lexema)))
                self.errores.append(error)
                continue
            error.update(
                fase="sintactico", encontrado=dato.encontrado,
                esperados=dato.esperados, insercion=dato.es_insercion,
                linea_det=dato.linea_encontrado,
                columna_det=dato.columna_encontrado,
            )
            if dato.es_insercion:
                # El símbolo falta: se marca el carácter anterior (o el
                # siguiente si el punto de inserción abre la línea)
                if dato.columna > 1:
                    error["inicio"], error["fin"] = inicio - 1, inicio
                else:
                    error["fin"] = inicio + 1
                error["punto"] = inicio
            elif dato.encontrado == "EOF":
                # EOF no tiene lexema: se marca el último carácter visible
                ultimo = len(codigo.rstrip())
                error["inicio"], error["fin"] = max(0, ultimo - 1), ultimo
            else:
                error["fin"] = inicio + max(1, len(dato.lexema))
            self.errores_sint.append(error)

        sin_errores = not self.errores and not self.errores_sint
        if ast is not None and sin_errores and self.fallo_parser is None:
            self.ast_actual, self.codigo_ast = ast, codigo
        else:
            self.ast_actual, self.codigo_ast = None, None

        self._marcar_editor(codigo)
        self._llenar_problemas()
        self._llenar_resumen()
        self._llenar_flujo()
        self._llenar_tokens()
        self._llenar_simbolos()
        self._llenar_ast()
        self._llenar_catalogo()
        self._actualizar_estado()
        self._cursor_movido()
        self._programar_redibujo()

        if self.fallo_parser is not None and cambiar_vista:
            messagebox.showerror(
                "Error de ejecución",
                f"El parser no pudo completar el análisis:\n{self.fallo_parser}"
            )
        if cambiar_vista and not sin_errores:
            self.tabla_problemas.focus_set()

    def _marcar_editor(self, codigo):
        for marca in [f"sx_{c}" for c in CATEGORIAS] + [
            "sx_comentario", "error", "error_sint"
        ]:
            self.editor.tag_remove(marca, "1.0", "end")

        for token in self.tokens:
            self.editor.tag_add(
                f"sx_{token['cat']}",
                f"1.0+{token['inicio']}c", f"1.0+{token['fin']}c"
            )
        for error in self.errores:
            self.editor.tag_add(
                "error", f"1.0+{error['inicio']}c", f"1.0+{error['fin']}c"
            )
        for error in self.errores_sint:
            self.editor.tag_add(
                "error_sint",
                f"1.0+{error['inicio']}c", f"1.0+{error['fin']}c"
            )

        # Los comentarios no son tokens: están en los huecos entre ellos
        tramos = sorted(
            [(t["inicio"], t["fin"]) for t in self.tokens]
            + [(e["inicio"], e["fin"]) for e in self.errores]
        )
        anterior = 0
        for inicio, fin in tramos + [(len(codigo), len(codigo))]:
            if inicio > anterior:
                for hallado in COMENTARIO.finditer(codigo, anterior, inicio):
                    self.editor.tag_add(
                        "sx_comentario",
                        f"1.0+{hallado.start()}c", f"1.0+{hallado.end()}c"
                    )
            anterior = max(anterior, fin)

        self.lineas_con_error = set()
        for error in self.errores:
            for desfase in range(error["lexema"].count("\n") + 1):
                self.lineas_con_error.add(error["linea"] + desfase)
        self.lineas_con_error_sint = {
            int(self.editor.index(f"1.0+{e['inicio']}c").split(".")[0])
            for e in self.errores_sint
        }

        self._todos = sorted(
            self.tokens + self.errores, key=lambda t: t["inicio"]
        )
        self.inicios_tokens = [t["inicio"] for t in self._todos]

    # ------------------------------------------------------------------
    # Rellenar paneles
    # ------------------------------------------------------------------
    def _llenar_problemas(self):
        tabla = self.tabla_problemas
        tabla.delete(*tabla.get_children())
        self._problemas = {}
        todos = sorted(
            self.errores + self.errores_sint,
            key=lambda e: (e["linea"], e["columna"])
        )
        for error in todos:
            if self._filtro not in ("todos", error["fase"]):
                continue
            fase = FASES[error["fase"]]
            if error["fase"] == "lexico":
                hallado = visible(error["lexema"])
            elif error["insercion"]:
                hallado = f"falta {simbolo_faltante(error['codigo'])}"
            elif error["encontrado"] == "EOF":
                hallado = "fin del archivo"
            else:
                hallado = f"encontró {visible(error['lexema'])}"
            fila = tabla.insert("", "end", tags=(error["fase"],), values=(
                f"{fase['simbolo']} {fase['nombre']}", error["codigo"],
                f"{error['mensaje']}  ·  {recortar(hallado)}",
                f"Ln {error['linea']}, Col {error['columna']}",
            ))
            self._problemas[fila] = error

        self._pintar_filtros()
        if todos:
            self.sin_problemas.pack_forget()
            tabla.pack(fill="both", expand=True)
        else:
            tabla.pack_forget()
            self.sin_problemas.pack(fill="x", pady=10)
        self._mostrar_detalle_problema(None)

    def _mostrar_detalle_problema(self, error):
        c = self.c
        if error is None:
            if self.fallo_parser is not None:
                texto = ("El parser no pudo terminar: solo se muestran "
                         "resultados léxicos.")
                color = c["rojo"]
            elif self.errores and self.errores_sint:
                texto = ("Selecciona un problema para ver el detalle. Con "
                         "errores léxicos el parser se recupera y puede "
                         "omitir zonas dañadas.")
                color = c["tinta_tenue"]
            elif self.errores or self.errores_sint:
                texto = "Selecciona un problema para ver el detalle."
                color = c["tinta_tenue"]
            else:
                texto = "Análisis léxico y sintáctico correcto · AST listo."
                color = c["verde"]
            self.detalle_problema.configure(text=texto, fg=color)
            return

        fase = FASES[error["fase"]]
        partes = [f"{fase['simbolo']} {error['codigo']} ({fase['nombre']})"]
        if error["fase"] == "sintactico":
            if error["encontrado"] == "EOF":
                encontrado = "EOF"
            else:
                encontrado = (f"{error['encontrado']} "
                              f"{visible(error['lexema'])!r}")
            partes.append(f"Encontrado: {recortar(encontrado, 50)}")
            if error["esperados"]:
                partes.append(f"Esperados: {', '.join(error['esperados'])}")
            if error["insercion"]:
                partes.append(
                    f"Insertar {simbolo_faltante(error['codigo'])!r} en "
                    f"Ln {error['linea']}, Col {error['columna']} "
                    f"(detectado en Ln {error['linea_det']}, "
                    f"Col {error['columna_det']})"
                )
        else:
            partes.append(f"Lexema: {recortar(visible(error['lexema']), 50)!r}")
        texto = "   ·   ".join(partes) + f"\n→ {sugerencia(error['codigo'])}"
        self.detalle_problema.configure(text=texto, fg=c[fase["color"]])

    def _llenar_resumen(self):
        simbolos = {
            (t["tipo"], t["lexema"]) for t in self.tokens
            if t["tipo"] in CATEGORIAS_SIMBOLO
        }
        self.cifras["tokens"].configure(text=str(len(self.tokens)))
        self.cifras["simbolos"].configure(text=str(len(simbolos)))
        c = self.c
        for clave, lista in (("lexico", self.errores),
                             ("sintactico", self.errores_sint)):
            color = c[FASES[clave]["color"]] if lista else c["tinta"]
            texto = str(len(lista))
            if clave == "sintactico" and self.fallo_parser is not None:
                texto, color = "—", c["rojo"]
            self.cifras[clave].configure(text=texto, fg=color)

        # Recorrido de fases
        def poner(chip, texto, fondo, color):
            self.fases[chip].configure(text=texto, bg=c[fondo], fg=c[color])

        if self.errores:
            poner("lexico", f"● Léxico · {len(self.errores)}",
                  "rojo_tinte", "rojo")
        else:
            poner("lexico", "✓ Léxico", "verde_tinte", "verde")
        if self.fallo_parser is not None:
            poner("sintactico", "✕ Sintáctico · fallo", "rojo_tinte", "rojo")
        elif self.errores_sint:
            poner("sintactico", f"▲ Sintáctico · {len(self.errores_sint)}",
                  "sintactico_tinte", "sintactico")
        else:
            poner("sintactico", "✓ Sintáctico", "verde_tinte", "verde")
        if self.ast_actual is not None:
            poner("ast", "✓ AST", "verde_tinte", "verde")
        else:
            poner("ast", "AST no disponible", "margen", "tinta_tenue")
        self.conteo = Counter(t["cat"] for t in self.tokens)
        for clave, (etiqueta, nombre) in self.leyenda.items():
            etiqueta.configure(text=f"{nombre}  {self.conteo.get(clave, 0)}")
        self._dibujar_distribucion()

    def _dibujar_distribucion(self):
        lienzo = self.distribucion
        lienzo.delete("all")
        ancho = lienzo.winfo_width()
        total = sum(self.conteo.values())
        if ancho <= 1 or not total:
            return
        x = 0.0
        for clave in CATEGORIAS:
            parte = self.conteo.get(clave, 0) / total * ancho
            if parte:
                lienzo.create_rectangle(
                    x, 0, x + parte, 8, fill=self.c[clave], outline=""
                )
                # Pequeña separación entre segmentos
                lienzo.create_line(
                    x + parte, 0, x + parte, 8, fill=self.c["panel"]
                )
            x += parte

    def _llenar_flujo(self):
        flujo = self.flujo
        flujo.configure(state="normal")
        flujo.delete("1.0", "end")
        for etiqueta in flujo.tag_names():
            if etiqueta.startswith("t#"):
                flujo.tag_delete(etiqueta)

        # Errores sintácticos: el token donde se detectó se marca, y el
        # símbolo que falta se muestra como ficha aparte.
        sint_en_token = {}
        sint_en_eof = None
        faltantes = []
        for error in self.errores_sint:
            if error["insercion"]:
                faltantes.append(("falta", error))
            elif error["encontrado"] == "EOF":
                sint_en_eof = sint_en_eof or error
            else:
                sint_en_token.setdefault(error["inicio"], error)

        def orden(par):
            clase, datos = par
            if clase == "falta":
                return (datos["punto"], 0)
            return (datos["inicio"], 1)

        elementos = sorted(
            [("token", t) for t in self.tokens]
            + [("error", e) for e in self.errores] + faltantes,
            key=orden
        )
        if not elementos:
            flujo.insert(
                "end", "Escribe código para ver aquí sus tokens.", "vacio"
            )
            flujo.configure(state="disabled")
            return

        linea_actual = None
        for numero, (clase, elemento) in enumerate(elementos):
            if elemento["linea"] != linea_actual:
                if linea_actual is not None:
                    flujo.insert("end", "\n")
                linea_actual = elemento["linea"]
                flujo.insert("end", f"{linea_actual:>3}  ", "num")

            etiqueta = f"t#{numero}"
            if clase == "falta":
                estilos = ("ficha_falta",)
                texto = f"▲ falta {simbolo_faltante(elemento['codigo'])}"
            elif clase == "error":
                estilos = ("ficha_error",)
                texto = f"● {visible(elemento['lexema'])}"
            else:
                estilos = (f"ficha_{elemento['cat']}",)
                texto = visible(elemento["lexema"])
                fallo = sint_en_token.get(elemento["inicio"])
                if fallo is not None:
                    # Al pasar por encima se describe el error, no el token
                    estilos += ("ficha_sint",)
                    clase, elemento = "sintactico", fallo
                    texto = f"▲ {texto}"
            flujo.insert("end", f" {texto} ", estilos + (etiqueta,))
            flujo.insert("end", " ")
            self._enlazar_ficha(etiqueta, clase, elemento)
        flujo.insert("end", "\n")
        flujo.insert("end", f"{'':>3}  ", "num")
        if sint_en_eof is not None:
            flujo.insert("end", " ▲ EOF ", ("ficha_sint", "t#eof"))
            self._enlazar_ficha("t#eof", "sintactico", sint_en_eof)
        else:
            flujo.insert("end", "EOF", "ficha_eof")
        flujo.configure(state="disabled")

    def _enlazar_ficha(self, etiqueta, clase, datos):
        flujo = self.flujo
        flujo.tag_bind(
            etiqueta, "<Enter>",
            lambda e: self._ficha_encima(etiqueta, clase, datos)
        )
        flujo.tag_bind(
            etiqueta, "<Leave>", lambda e: self._ficha_fuera(etiqueta)
        )
        flujo.tag_bind(etiqueta, "<Button-1>", lambda e: self._ir_a(datos))

    def _ficha_encima(self, etiqueta, clase, datos):
        rango = self.flujo.tag_ranges(etiqueta)
        if rango:
            self.flujo.tag_add("encima", *rango)
        self.flujo.configure(cursor="hand2")
        self.var_token.set(self._describir(clase, datos))

    def _ficha_fuera(self, _etiqueta):
        self.flujo.tag_remove("encima", "1.0", "end")
        self.flujo.configure(cursor="arrow")
        self._cursor_movido()

    def _llenar_tokens(self):
        tabla = self.tabla_tokens
        tabla.delete(*tabla.get_children())
        self._filas_tokens = {}
        for numero, token in enumerate(self.tokens):
            etiquetas = [token["cat"]] + (["par"] if numero % 2 else [])
            fila = tabla.insert("", "end", tags=etiquetas, values=(
                f"{token['linea']}:{token['columna']}", token["tipo"],
                visible(token["lexema"]), repr(token["valor"]),
            ))
            self._filas_tokens[fila] = token

    def _llenar_simbolos(self):
        tabla = self.tabla_simbolos
        tabla.delete(*tabla.get_children())
        self._filas_simbolos = {}
        simbolos = OrderedDict()
        for token in self.tokens:
            if token["tipo"] not in CATEGORIAS_SIMBOLO:
                continue
            clave = (token["tipo"], token["lexema"])
            if clave not in simbolos:
                simbolos[clave] = [token, 0]
            simbolos[clave][1] += 1
        for numero, ((tipo, lexema), (primero, usos)) in enumerate(
            simbolos.items()
        ):
            etiquetas = [primero["cat"]] + (["par"] if numero % 2 else [])
            fila = tabla.insert("", "end", tags=etiquetas, values=(
                visible(lexema), tipo,
                f"{primero['linea']}:{primero['columna']}", usos,
                repr(primero["valor"]),
            ))
            self._filas_simbolos[fila] = primero

    def _llenar_catalogo(self):
        tabla = self.tabla_catalogo
        tabla.delete(*tabla.get_children())
        presentes = {e["codigo"] for e in self.errores + self.errores_sint}
        catalogo = [("lexico", c, d) for c, d in sorted(ERRORES_LEXICOS.items())]
        catalogo += [
            ("sintactico", c, d) for c, d in sorted(ERRORES_SINTACTICOS.items())
        ]
        for numero, (fase, codigo, descripcion) in enumerate(catalogo):
            datos = FASES[fase]
            if codigo in presentes:
                etiquetas = [f"presente_{fase}"]
                descripcion = f"{descripcion}   ← en este archivo"
            else:
                etiquetas = ["par"] if numero % 2 else []
            tabla.insert("", "end", tags=etiquetas, values=(
                codigo, f"{datos['simbolo']} {datos['nombre']}", descripcion
            ))

    def _actualizar_estado(self):
        c = self.c
        lexicos, sintacticos = len(self.errores), len(self.errores_sint)
        if lexicos:
            plural = "error léxico" if lexicos == 1 else "errores léxicos"
            self.estado.configure(text=f"●  {lexicos} {plural}", fg=c["rojo"])
        elif not sintacticos and self.fallo_parser is None:
            self.estado.configure(
                text="✓  Sin errores · AST listo", fg=c["verde"]
            )
        else:
            self.estado.configure(text="")

        if self.fallo_parser is not None:
            self.estado_sint.configure(
                text="✕  Fallo del parser", fg=c["rojo"]
            )
        elif sintacticos:
            plural = ("error sintáctico" if sintacticos == 1
                      else "errores sintácticos")
            self.estado_sint.configure(
                text=f"▲  {sintacticos} {plural}", fg=c["sintactico"]
            )
        else:
            self.estado_sint.configure(text="")

    # ==================================================================
    # Navegación y cursor
    # ==================================================================
    @staticmethod
    def _describir(clase, datos):
        posicion = f"Ln {datos['linea']}, Col {datos['columna']}"
        if clase in ("sintactico", "falta"):
            return f"▲ {datos['codigo']} · {datos['mensaje']}  ({posicion})"
        if clase == "error":
            return (f"● {datos['codigo']} · {visible(datos['lexema'])} · "
                    f"{datos['mensaje']}  ({posicion})")
        valor = "" if datos["valor"] is None else f" = {datos['valor']!r}"
        return f"{datos['tipo']} · {visible(datos['lexema'])}{valor}  ({posicion})"

    def _cursor_movido(self):
        linea, columna = self.editor.index("insert").split(".")
        self.var_posicion.set(f"Ln {linea}, Col {int(columna) + 1}")

        self.editor.tag_remove("linea_actual", "1.0", "end")
        self.editor.tag_add(
            "linea_actual", "insert linestart", "insert lineend+1c"
        )
        self._programar_redibujo()

        # Token bajo el cursor (o el que termina justo antes)
        desplazamiento = len(self.editor.get("1.0", "insert"))
        # Los errores sintácticos tienen prioridad sobre el token
        for error in self.errores_sint:
            if error["inicio"] <= desplazamiento <= error["fin"]:
                self.var_token.set(self._describir("sintactico", error))
                return
        indice = bisect.bisect_right(self.inicios_tokens, desplazamiento) - 1
        if 0 <= indice < len(self._todos):
            elemento = self._todos[indice]
            if elemento["inicio"] <= desplazamiento <= elemento["fin"]:
                clase = "error" if "codigo" in elemento else "token"
                self.var_token.set(self._describir(clase, elemento))
                return
        self.var_token.set("")

    def _ir_a(self, datos, enfocar=True):
        inicio = f"1.0+{datos['inicio']}c"
        fin = f"1.0+{datos['fin']}c"
        # En una inserción, el cursor va donde hay que escribir el símbolo
        cursor = f"1.0+{datos.get('punto', datos['inicio'])}c"
        self.editor.tag_remove("destello", "1.0", "end")
        self.editor.tag_add("destello", inicio, fin)
        self.editor.mark_set("insert", cursor)
        self.editor.see(cursor)
        if enfocar:
            self.editor.focus_set()
        self._cursor_movido()
        self.ventana.after(
            1200, lambda: self.editor.tag_remove("destello", "1.0", "end")
        )

    def _problema_elegido(self, _evento=None):
        seleccion = self.tabla_problemas.selection()
        if seleccion and seleccion[0] in self._problemas:
            error = self._problemas[seleccion[0]]
            self._mostrar_detalle_problema(error)
            # Sin quitar el foco, para recorrer la lista con las flechas
            self._ir_a(error, enfocar=False)

    def _token_elegido(self, _evento=None):
        seleccion = self.tabla_tokens.selection()
        if seleccion and seleccion[0] in self._filas_tokens:
            self._ir_a(self._filas_tokens[seleccion[0]])

    def _simbolo_elegido(self, _evento=None):
        seleccion = self.tabla_simbolos.selection()
        if seleccion and seleccion[0] in self._filas_simbolos:
            self._ir_a(self._filas_simbolos[seleccion[0]])

    # ==================================================================
    # AST
    # ==================================================================
    def _llenar_ast(self):
        tabla = self.tabla_ast
        tabla.delete(*tabla.get_children())
        self._filas_ast = {}
        ast = self.ast_actual
        estado = "normal" if ast is not None else "disabled"
        for boton in self.botones_ast.values():
            boton.configure(state=estado)

        if ast is None:
            if self.fallo_parser is not None:
                mensaje = "AST no disponible\nel parser no pudo terminar"
            else:
                partes = []
                if self.errores:
                    partes.append(f"● {len(self.errores)} léxicos")
                if self.errores_sint:
                    partes.append(f"▲ {len(self.errores_sint)} sintácticos")
                mensaje = ("AST no disponible\ncorrige los errores: "
                           + "  ".join(partes))
            self.ast_vacio.configure(text=mensaje)
            self.ast_vacio.place(relx=0, rely=0, relwidth=1, relheight=1)
            self.detalle_ast.configure(text="")
            return

        self.ast_vacio.place_forget()
        # Recorrido en preorden; los campos del nodo definen sus hijos
        pendientes = [("", "", ast)]
        while pendientes:
            padre, relacion, nodo = pendientes.pop()
            titulo = etiqueta_nodo(nodo).rsplit("\n", 1)[0]
            texto = f"{relacion}  ·  {titulo}" if relacion else titulo
            fila = tabla.insert(
                padre, "end", text=texto, open=True,
                values=(f"{nodo.linea}:{nodo.columna}",),
                tags=(CATEGORIA_NODO.get(nodo.tipo, "puntuacion"),)
            )
            self._filas_ast[fila] = nodo
            hijos = []
            for campo in fields(nodo):
                valor = getattr(nodo, campo.name)
                if isinstance(valor, Nodo):
                    hijos.append((fila, campo.name, valor))
                elif isinstance(valor, tuple):
                    nombre = ("sentencia" if campo.name == "sentencias"
                              else campo.name)
                    hijos.extend(
                        (fila, f"{nombre} {i}", hijo)
                        for i, hijo in enumerate(valor, 1)
                        if isinstance(hijo, Nodo)
                    )
            pendientes.extend(reversed(hijos))
        self.detalle_ast.configure(
            text=f"{len(self._filas_ast)} nodos · {len(ast.sentencias)} "
                 "sentencias principales · selecciona un nodo"
        )

    def _abrir_ramas_ast(self, abrir):
        for fila in self._filas_ast:
            if self.tabla_ast.get_children(fila):
                self.tabla_ast.item(fila, open=abrir)

    def _nodo_elegido(self, _evento=None):
        seleccion = self.tabla_ast.selection()
        if not seleccion or seleccion[0] not in self._filas_ast:
            return
        nodo = self._filas_ast[seleccion[0]]
        partes = [nodo.tipo, f"Ln {nodo.linea}, Col {nodo.columna}"]
        for campo in fields(nodo):
            if campo.name in ("linea", "columna"):
                continue
            valor = getattr(nodo, campo.name)
            if isinstance(valor, Nodo):
                valor = etiqueta_nodo(valor).rsplit("\n", 1)[0]
            elif isinstance(valor, tuple):
                valor = f"{len(valor)} elementos"
            partes.append(f"{campo.name}: {valor}")
        self.detalle_ast.configure(text="   ·   ".join(partes))

        # Resaltar en el editor (solo si el texto no cambió desde el análisis)
        if self.codigo_ast != self.editor.get("1.0", "end-1c"):
            return
        inicio = self.editor.index(f"{nodo.linea}.{max(0, nodo.columna - 1)}")
        fin = self.editor.index(f"{inicio} wordend")
        if self.editor.compare(fin, "<=", inicio):
            fin = self.editor.index(f"{inicio}+1c")
        desde = len(self.editor.get("1.0", inicio))
        hasta = desde + len(self.editor.get(inicio, fin))
        self._ir_a({"inicio": desde, "fin": hasta}, enfocar=False)

    def _exportar_ast(self, formato):
        if formato not in ("json", "dot"):
            raise ValueError("Formato AST no admitido")
        vigente = (self.ast_actual is not None
                   and self.codigo_ast == self.editor.get("1.0", "end-1c"))
        if not vigente:
            return False
        extension = "." + formato
        nombre = self.archivo_actual.stem if self.archivo_actual else "ast"
        ruta = filedialog.asksaveasfilename(
            title=f"Exportar AST a {formato.upper()}",
            initialfile=nombre + extension, defaultextension=extension,
            filetypes=[(formato.upper(), "*" + extension)]
        )
        if not ruta:
            return False
        destino = Path(ruta)
        if destino.suffix.lower() != extension:
            messagebox.showerror(
                "Extensión incorrecta", f"El archivo debe terminar en {extension}."
            )
            return False
        try:
            fuente = self.archivo_actual
            if fuente is not None and (
                destino.resolve() == fuente.resolve()
                or (destino.exists() and fuente.exists()
                    and destino.samefile(fuente))
            ):
                messagebox.showerror(
                    "Destino incorrecto",
                    "No se puede sobrescribir el código fuente."
                )
                return False
            exportador = exportar_json if formato == "json" else exportar_dot
            exportador(self.ast_actual, destino)
        except (OSError, UnicodeError, ValueError, RecursionError) as exc:
            messagebox.showerror("No se pudo exportar el AST", str(exc))
            return False
        self.detalle_ast.configure(
            text=f"✓ AST exportado a {formato.upper()}: {destino.name}"
        )
        return True

    # ==================================================================
    # Números de línea
    # ==================================================================
    def _programar_redibujo(self):
        if not self._redibujo_pendiente:
            self._redibujo_pendiente = True
            self.ventana.after_idle(self._redibujar_margen)

    def _redibujar_margen(self):
        self._redibujo_pendiente = False
        c = self.c
        lienzo = self.margen
        lienzo.delete("all")

        total = int(self.editor.index("end-1c").split(".")[0])
        ancho = 34 + max(2, len(str(total))) * 9
        if int(lienzo.cget("width")) != ancho:
            lienzo.configure(width=ancho)
        linea_cursor = int(self.editor.index("insert").split(".")[0])
        fuente_normal = (self.mono, 11)
        fuente_activa = (self.mono, 11, "bold")

        indice = self.editor.index("@0,0")
        while True:
            info = self.editor.dlineinfo(indice)
            if info is None:
                break
            y, alto, base = info[1], info[3], info[4]
            numero = int(indice.split(".")[0])
            centro = y + alto / 2
            lexico = numero in self.lineas_con_error
            sintactico = numero in self.lineas_con_error_sint
            if lexico:
                lienzo.create_oval(
                    5, centro - 3.5, 12, centro + 3.5,
                    fill=c["rojo"], outline=""
                )
            if sintactico:
                lienzo.create_polygon(
                    18, centro - 4, 22.5, centro + 3.5, 13.5, centro + 3.5,
                    fill=c["sintactico"], outline=""
                )
            if lexico:
                color = c["rojo"]
            elif sintactico:
                color = c["sintactico"]
            elif numero == linea_cursor:
                color = c["tinta"]
            else:
                color = c["tinta_tenue"]
            lienzo.create_text(
                ancho - 10, y + base, anchor="se", text=str(numero),
                fill=color,
                font=fuente_activa if numero == linea_cursor else fuente_normal
            )
            siguiente = self.editor.index(f"{indice}+1line")
            if siguiente == indice:
                break
            indice = siguiente


def main():
    ventana = tk.Tk()
    EstudioOhmex(ventana)
    ventana.mainloop()


if __name__ == "__main__":
    main()
