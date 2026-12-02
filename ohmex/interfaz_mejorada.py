"""Mejoras visuales para la interfaz de Ohmex.

Este archivo NO modifica ``interfaz.py``: hereda de ``InterfazOhmex`` y
agrega encima las mejoras de diseño.

Mejoras incluidas:
1. Números de línea en el editor.
2. Los errores léxicos se subrayan directamente en el código y su
   línea se marca en rojo en el margen.
3. Al seleccionar una fila en la tabla de tokens o de errores, el
   editor salta a esa línea y resalta el lexema.
4. Corrección de atajos: en el editor, Ctrl+O ya no inserta un salto
   de línea antes de abrir el archivo (comportamiento por defecto del
   widget Text de Tkinter).
5. Rediseño visual: fuentes disponibles en cada sistema, barras de
   desplazamiento oscuras, sin bordes blancos, botones con efecto al
   pasar el mouse, tarjetas de conteo con color, coloreado de sintaxis
   en el editor, resaltado de la línea actual y tablas con filas
   alternadas y color por tipo de token.

Ejecutar con:
    python -m ohmex.interfaz_mejorada
"""

import ast
import re
import tkinter as tk
from tkinter import font as tkfont
from tkinter import ttk

from ohmex.interfaz import (
    InterfazOhmex, AZUL, EDITOR, ENCABEZADO, FONDO, PANEL, ROJO,
    SECUNDARIO, TEXTO, VERDE,
)
from ohmex.lexer import analizar


# Colores propios de las mejoras
MARGEN = "#0c1424"
FONDO_ERROR = "#3f1d2b"
FONDO_SELECCION = "#1e3a8a"
BORDE = "#1f2a3d"
HOVER = "#334155"
AZUL_HOVER = "#3b82f6"
FILA_ALTERNA = "#131d31"
LINEA_ACTUAL = "#152037"
APAGADO = "#64748b"

# Colores de sintaxis (se usan igual en el editor y en la tabla de tokens)
COLORES_TOKEN = {
    "reservada": "#c084fc",
    "identificador": "#7dd3fc",
    "literal": "#fbbf24",
    "cadena": "#86efac",
    "operador": "#f472b6",
    "puntuacion": SECUNDARIO,
    "comentario": APAGADO,
    "eof": APAGADO,
}

# Fuentes preferidas; se usa la primera que exista en el sistema.
FUENTES_UI = ["Segoe UI", "Inter", "Noto Sans", "Cantarell", "DejaVu Sans"]
FUENTES_CODIGO = [
    "Consolas", "JetBrains Mono", "JetBrainsMono Nerd Font Mono",
    "Cascadia Code", "Fira Code", "Source Code Pro", "Hack",
    "Noto Sans Mono", "DejaVu Sans Mono",
]

COMENTARIO = re.compile(r"//[^\n]*|/\*.*?(?:\*/|\Z)", re.S)


def categoria_token(tipo):
    """Agrupa los tipos del lexer en categorías de color."""
    if tipo.startswith("KW_"):
        return "reservada"
    if tipo.startswith("OP_"):
        return "operador"
    return {
        "IDENTIFICADOR": "identificador",
        "LITERAL": "literal",
        "CADENA": "cadena",
        "EOF": "eof",
    }.get(tipo, "puntuacion")


class InterfazOhmexMejorada(InterfazOhmex):

    def __init__(self, ventana: tk.Tk):
        self.lineas_con_error = set()
        self._redibujo_pendiente = False
        self._coloreado_pendiente = None
        familias = set(tkfont.families(ventana))
        self.fuente_ui = self._primera_fuente(
            FUENTES_UI, familias, "TkDefaultFont"
        )
        self.fuente_codigo = self._primera_fuente(
            FUENTES_CODIGO, familias, "TkFixedFont"
        )
        super().__init__(ventana)
        self._ajustar_a_pantalla()

    def _ajustar_a_pantalla(self, ancho=1360, alto=820):
        """Centra la ventana o la maximiza si no cabe en la pantalla."""
        pantalla_ancho = self.ventana.winfo_screenwidth()
        pantalla_alto = self.ventana.winfo_screenheight()
        # Margen para la barra de título y los paneles del escritorio
        disponible_ancho = pantalla_ancho - 40
        disponible_alto = pantalla_alto - 100

        self.ventana.minsize(
            min(1000, disponible_ancho), min(620, disponible_alto)
        )
        if ancho <= disponible_ancho and alto <= disponible_alto:
            x = (pantalla_ancho - ancho) // 2
            y = max(0, (pantalla_alto - alto) // 2 - 20)
            self.ventana.geometry(f"{ancho}x{alto}+{x}+{y}")
            return

        # No cabe: maximizar respetando los paneles del sistema
        self.ventana.geometry(f"{disponible_ancho}x{disponible_alto}+0+0")
        for maximizar in (
            lambda: self.ventana.state("zoomed"),          # Windows
            lambda: self.ventana.attributes("-zoomed", 1),  # Linux (X11)
        ):
            try:
                maximizar()
                return
            except tk.TclError:
                continue

    @staticmethod
    def _primera_fuente(candidatas, familias, respaldo):
        for nombre in candidatas:
            if nombre in familias:
                return nombre
        return tkfont.nametofont(respaldo).actual("family")

    # ------------------------------------------------------------------
    # Construcción
    # ------------------------------------------------------------------
    def _configurar_estilos(self):
        super()._configurar_estilos()
        estilo = ttk.Style()
        ui, codigo = self.fuente_ui, self.fuente_codigo

        # Pestañas planas, sin bordes claros ni recuadro de foco
        estilo.configure(
            "Resultados.TNotebook", background=PANEL, bordercolor=PANEL,
            lightcolor=PANEL, darkcolor=PANEL, tabmargins=(0, 0, 0, 0)
        )
        estilo.configure(
            "Resultados.TNotebook.Tab", font=(ui, 10), padding=(14, 8),
            bordercolor=PANEL, lightcolor=ENCABEZADO, darkcolor=ENCABEZADO
        )
        estilo.map(
            "Resultados.TNotebook.Tab",
            background=[("selected", AZUL), ("active", HOVER)],
            foreground=[("selected", "#ffffff"), ("active", TEXTO)],
            lightcolor=[("selected", AZUL), ("active", HOVER)],
            darkcolor=[("selected", AZUL), ("active", HOVER)],
            expand=[("selected", (0, 0, 0, 0))],
        )
        estilo.layout("Resultados.TNotebook.Tab", [
            ("Notebook.tab", {"sticky": "nswe", "children": [
                ("Notebook.padding", {"side": "top", "sticky": "nswe",
                                      "children": [
                    ("Notebook.label", {"side": "top", "sticky": ""}),
                ]}),
            ]}),
        ])

        # Tablas sin marco claro
        estilo.configure(
            "Datos.Treeview", font=(codigo, 10), rowheight=28,
            bordercolor=EDITOR, lightcolor=EDITOR, darkcolor=EDITOR
        )
        estilo.layout("Datos.Treeview", [
            ("Treeview.treearea", {"sticky": "nswe"}),
        ])
        estilo.configure(
            "Datos.Treeview.Heading", font=(ui, 10, "bold"),
            background=ENCABEZADO, foreground=SECUNDARIO, padding=(8, 6),
            bordercolor=ENCABEZADO, lightcolor=ENCABEZADO,
            darkcolor=ENCABEZADO
        )
        estilo.map(
            "Datos.Treeview.Heading",
            background=[("active", HOVER)], foreground=[("active", TEXTO)]
        )

        # Barras de desplazamiento oscuras, delgadas y sin flechas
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
                nombre, troughcolor=EDITOR, background=HOVER,
                bordercolor=EDITOR, lightcolor=HOVER, darkcolor=HOVER,
                gripcount=0, arrowsize=10, relief="flat"
            )
            estilo.map(
                nombre,
                background=[("pressed", APAGADO), ("active", "#475569")],
                lightcolor=[("pressed", APAGADO), ("active", "#475569")],
                darkcolor=[("pressed", APAGADO), ("active", "#475569")],
            )

    def _crear_boton(self, padre, texto, accion, principal=False):
        boton = super()._crear_boton(padre, texto, accion, principal)
        normal = AZUL if principal else ENCABEZADO
        encima = AZUL_HOVER if principal else HOVER
        boton.configure(
            highlightthickness=0, relief="flat", padx=14, pady=8,
            activebackground=encima
        )
        boton.bind("<Enter>", lambda e: boton.configure(bg=encima))
        boton.bind("<Leave>", lambda e: boton.configure(bg=normal))
        return boton

    def _crear_interfaz(self):
        super()._crear_interfaz()
        self._crear_margen_lineas()
        self._configurar_marcas_editor()
        self._pulir_editor()
        self._separar_botones()
        self._pulir_tarjetas()
        self._enmarcar_tablas()
        self._cambiar_fuentes(self.ventana)
        self._fijar_barra_estado()

        # Saltar al código desde la tabla de tokens
        self.tabla_tokens.bind(
            "<<TreeviewSelect>>", self._ir_a_token, add="+"
        )

    # ------------------------------------------------------------------
    # Rediseño visual
    # ------------------------------------------------------------------
    def _cambiar_fuentes(self, widget):
        """Sustituye Segoe UI / Consolas por fuentes que sí existan."""
        reemplazos = {
            "Segoe UI": self.fuente_ui, "Consolas": self.fuente_codigo
        }
        for hijo in widget.winfo_children():
            try:
                actual = hijo.cget("font")
            except tk.TclError:
                actual = None
            if actual:
                partes = (
                    actual if isinstance(actual, tuple)
                    else self.ventana.tk.splitlist(str(actual))
                )
                if partes and partes[0] in reemplazos:
                    hijo.configure(
                        font=(reemplazos[partes[0]], *partes[1:])
                    )
            self._cambiar_fuentes(hijo)

    def _fijar_barra_estado(self):
        """Empaca la barra de estado primero para que nunca quede oculta.

        ``pack`` reparte el espacio en orden de empaquetado; al ser la
        última, en pantallas bajas se quedaba sin lugar.
        """
        pie = self.estado_label.master
        primero = self.ventana.pack_slaves()[0]
        pie.pack_forget()
        pie.pack(side="bottom", fill="x", before=primero)

    def _pulir_editor(self):
        caja = self.editor.master
        caja.configure(
            highlightthickness=1, highlightbackground=BORDE,
            highlightcolor=BORDE
        )
        self.editor.configure(
            highlightthickness=0, insertwidth=2, selectforeground="#ffffff",
            height=10,
            inactiveselectbackground=FONDO_SELECCION
        )
        # El marco se ilumina en azul cuando el editor tiene el foco
        self.editor.bind(
            "<FocusIn>",
            lambda e: caja.configure(highlightbackground=AZUL), add="+"
        )
        self.editor.bind(
            "<FocusOut>",
            lambda e: caja.configure(highlightbackground=BORDE), add="+"
        )

        for categoria, color in COLORES_TOKEN.items():
            self.editor.tag_configure(f"sintaxis_{categoria}", foreground=color)
        self.editor.tag_configure("linea_actual", background=LINEA_ACTUAL)
        self.editor.tag_lower("linea_actual")
        for marca in ("error_lexico", "token_seleccionado", "sel"):
            self.editor.tag_raise(marca)

        for evento in ("<KeyRelease>", "<ButtonRelease-1>", "<FocusIn>"):
            self.editor.bind(
                evento, lambda e: self._marcar_linea_actual(), add="+"
            )

    def _separar_botones(self):
        """Línea vertical entre los botones de archivo y los de ejemplo."""
        for boton in self.editor.winfo_toplevel().winfo_children():
            for hijo in boton.winfo_children():
                if (isinstance(hijo, tk.Button)
                        and hijo.cget("text") == "Guardar como"):
                    tk.Frame(hijo.master, bg=BORDE, width=1).pack(
                        side="left", fill="y", padx=(4, 11), pady=4,
                        after=hijo
                    )
                    return

    def _pulir_tarjetas(self):
        """Barra de color a la izquierda y número coloreado por tarjeta."""
        colores = {
            str(self.total_tokens): AZUL_HOVER,
            str(self.total_simbolos): VERDE,
            str(self.total_errores): ROJO,
        }
        self._tarjeta_errores = None
        for tarjeta in self._buscar_tarjetas():
            etiquetas = tarjeta.winfo_children()
            valor = etiquetas[1]
            color = colores.get(str(valor.cget("textvariable")), TEXTO)
            tarjeta.configure(
                padx=0, highlightthickness=1, highlightbackground=BORDE
            )
            barra = tk.Frame(tarjeta, bg=color, width=4)
            barra.pack(side="left", fill="y", before=etiquetas[0])
            for etiqueta in etiquetas:
                etiqueta.pack_configure(padx=(12, 12))
            valor.configure(fg=color)

            if color == ROJO:
                self._tarjeta_errores = (barra, valor)

        self.total_errores.trace_add(
            "write", lambda *_: self._actualizar_tarjeta_errores()
        )
        self._actualizar_tarjeta_errores()

    def _buscar_tarjetas(self):
        tarjetas = []
        pendientes = [self.ventana]
        while pendientes:
            widget = pendientes.pop()
            hijos = widget.winfo_children()
            if (isinstance(widget, tk.Frame) and len(hijos) == 2
                    and all(isinstance(h, tk.Label) for h in hijos)
                    and hijos[1].cget("textvariable")):
                tarjetas.append(widget)
            pendientes.extend(hijos)
        return tarjetas

    def _actualizar_tarjeta_errores(self):
        if not self._tarjeta_errores:
            return
        barra, valor = self._tarjeta_errores
        hay_errores = self.total_errores.get() not in ("", "0")
        color = ROJO if hay_errores else APAGADO
        barra.configure(bg=color)
        valor.configure(fg=color)

    def _enmarcar_tablas(self):
        tablas = (
            self.tabla_tokens, self.tabla_simbolos,
            self.tabla_errores, self.tabla_catalogo,
        )
        for tabla in tablas:
            # Altura mínima pequeña: se estira igual, pero deja sitio a
            # las etiquetas de abajo en pantallas bajas.
            tabla.configure(height=4)
            tabla.master.configure(
                bg=EDITOR, highlightthickness=1, highlightbackground=BORDE
            )
            tabla.tag_configure("impar", background=FILA_ALTERNA)
            for categoria, color in COLORES_TOKEN.items():
                tabla.tag_configure(categoria, foreground=color)
            tabla.tag_configure("error", foreground=ROJO)
            # Encabezados alineados igual que los datos
            for columna in tabla.cget("columns"):
                tabla.heading(columna, anchor="w")
        # Un poco de aire entre las pestañas y la tabla
        for tabla in tablas:
            tabla.master.pack_configure(pady=(8, 0))

    @staticmethod
    def _rayar(tabla, etiqueta_extra=None):
        """Alterna el fondo de las filas y aplica colores por fila."""
        for numero, fila in enumerate(tabla.get_children()):
            etiquetas = ["impar"] if numero % 2 else []
            if etiqueta_extra:
                extra = etiqueta_extra(tabla.item(fila, "values"))
                if extra:
                    etiquetas.append(extra)
            tabla.item(fila, tags=etiquetas)

    def _llenar_catalogo_errores(self):
        super()._llenar_catalogo_errores()
        self._rayar(self.tabla_catalogo)

    # ------------------------------------------------------------------
    # Coloreado de sintaxis y línea actual
    # ------------------------------------------------------------------
    def _marcar_linea_actual(self):
        self.editor.tag_remove("linea_actual", "1.0", "end")
        self.editor.tag_add(
            "linea_actual", "insert linestart", "insert lineend+1c"
        )

    def _programar_coloreado(self):
        if self._coloreado_pendiente is not None:
            self.ventana.after_cancel(self._coloreado_pendiente)
        self._coloreado_pendiente = self.ventana.after(
            120, self._colorear_sintaxis
        )

    def _colorear_sintaxis(self):
        self._coloreado_pendiente = None
        codigo = self.editor.get("1.0", "end-1c")
        for categoria in COLORES_TOKEN:
            self.editor.tag_remove(f"sintaxis_{categoria}", "1.0", "end")
        try:
            tokens = analizar(codigo)
        except Exception:
            return

        # Desplazamiento de cada línea para convertir línea/columna a índice
        inicios = [0]
        for linea in codigo.split("\n"):
            inicios.append(inicios[-1] + len(linea) + 1)

        tramos = []
        for token in tokens:
            if token.tipo == "EOF":
                continue
            if token.tipo == "ERROR_LEXICO":
                lexema = token.valor[1]
                linea, columna = token.valor[3], token.valor[4]
            else:
                lexema, linea, columna = token.lexema, token.linea, token.columna
            if linea - 1 >= len(inicios):
                continue
            inicio = inicios[linea - 1] + columna - 1
            fin = inicio + max(1, len(lexema))
            tramos.append((inicio, fin))
            if token.tipo != "ERROR_LEXICO":
                self.editor.tag_add(
                    f"sintaxis_{categoria_token(token.tipo)}",
                    f"1.0+{inicio}c", f"1.0+{fin}c"
                )

        # Los comentarios no son tokens: están en los huecos entre tokens
        tramos.sort()
        anterior = 0
        for inicio, fin in tramos + [(len(codigo), len(codigo))]:
            if inicio > anterior:
                for hallado in COMENTARIO.finditer(codigo, anterior, inicio):
                    self.editor.tag_add(
                        "sintaxis_comentario",
                        f"1.0+{hallado.start()}c", f"1.0+{hallado.end()}c"
                    )
            anterior = max(anterior, fin)

    def _crear_margen_lineas(self):
        """Columna con números de línea a la izquierda del editor."""
        self.margen = tk.Canvas(
            self.editor.master, width=44, bg=MARGEN,
            highlightthickness=0, bd=0
        )
        self.margen.pack(side="left", fill="y", before=self.editor)

        # La barra de desplazamiento es hermana del editor
        barras = [
            hijo for hijo in self.editor.master.winfo_children()
            if hijo.winfo_class() == "TScrollbar"
        ]
        barra = barras[0] if barras else None

        def al_desplazar(inicio, fin):
            if barra is not None:
                barra.set(inicio, fin)
            self._programar_redibujo()

        self.editor.configure(yscrollcommand=al_desplazar)

        for evento in ("<Configure>", "<KeyRelease>", "<ButtonRelease-1>"):
            self.editor.bind(
                evento, lambda e: self._programar_redibujo(), add="+"
            )

    def _configurar_marcas_editor(self):
        self.editor.tag_configure(
            "error_lexico", background=FONDO_ERROR, underline=True
        )
        try:
            # Disponible desde Tk 8.6.6
            self.editor.tag_configure("error_lexico", underlinefg=ROJO)
        except tk.TclError:
            pass

        self.editor.tag_configure(
            "token_seleccionado", background=FONDO_SELECCION
        )
        # La selección del usuario debe verse por encima de las marcas
        self.editor.tag_raise("sel")

    def _configurar_atajos(self):
        super()._configurar_atajos()

        atajos = {
            "<Control-n>": self.nuevo,
            "<Control-o>": self.abrir,
            "<Control-s>": self.guardar,
            "<F5>": self.analizar_codigo,
        }
        for secuencia, accion in atajos.items():
            # En el propio editor, para que Tkinter no ejecute antes su
            # comportamiento por defecto (Ctrl+O inserta un salto de línea).
            self.editor.bind(
                secuencia, lambda e, a=accion: self._atajo(a)
            )

        # Que también funcionen con Bloq Mayús activado
        for secuencia, accion in [
            ("<Control-N>", self.nuevo),
            ("<Control-O>", self.abrir),
            ("<Control-S>", self.guardar),
        ]:
            self.ventana.bind_all(
                secuencia, lambda e, a=accion: self._atajo(a)
            )
            self.editor.bind(
                secuencia, lambda e, a=accion: self._atajo(a)
            )

    # ------------------------------------------------------------------
    # Números de línea
    # ------------------------------------------------------------------
    def _programar_redibujo(self):
        if not self._redibujo_pendiente:
            self._redibujo_pendiente = True
            self.ventana.after_idle(self._redibujar_margen)

    def _redibujar_margen(self):
        self._redibujo_pendiente = False
        self.margen.delete("all")

        total_lineas = int(self.editor.index("end-1c").split(".")[0])
        digitos = max(2, len(str(total_lineas)))
        fuente = self.editor.cget("font")
        ancho = 18 + digitos * 10
        if int(self.margen.cget("width")) != ancho:
            self.margen.configure(width=ancho)

        indice = self.editor.index("@0,0")
        while True:
            info = self.editor.dlineinfo(indice)
            if info is None:
                break
            y = info[1]
            numero = int(indice.split(".")[0])
            con_error = numero in self.lineas_con_error

            if con_error:
                self.margen.create_rectangle(
                    0, y, 3, y + info[3], fill=ROJO, outline=""
                )
            self.margen.create_text(
                ancho - 8, y + info[4], anchor="se", text=str(numero),
                fill=ROJO if con_error else SECUNDARIO, font=fuente
            )

            siguiente = self.editor.index(f"{indice}+1line")
            if siguiente == indice:
                break
            indice = siguiente

    def _editor_modificado(self, _evento=None):
        super()._editor_modificado(_evento)
        self._programar_redibujo()
        self._programar_coloreado()

    # ------------------------------------------------------------------
    # Marcas de error y navegación
    # ------------------------------------------------------------------
    def _limpiar_resultados(self):
        super()._limpiar_resultados()
        for marca in ("error_lexico", "token_seleccionado"):
            self.editor.tag_remove(marca, "1.0", "end")
        self.lineas_con_error = set()
        self._programar_redibujo()

    def analizar_codigo(self):
        super().analizar_codigo()

        for datos in self.errores_por_fila.values():
            _codigo, lexema, _mensaje, linea, columna = datos
            inicio = f"{linea}.{columna - 1}"
            largo = max(1, len(lexema))
            self.editor.tag_add("error_lexico", inicio, f"{inicio}+{largo}c")

            # Un error puede abarcar varias líneas (p. ej. E09)
            for desfase in range(lexema.count("\n") + 1):
                self.lineas_con_error.add(linea + desfase)

        self._rayar(
            self.tabla_tokens, lambda valores: categoria_token(valores[2])
        )
        self._rayar(self.tabla_simbolos, lambda valores: {
            "IDENTIFICADOR": "identificador", "LITERAL": "literal",
            "CADENA": "cadena",
        }.get(valores[1]))
        self._rayar(self.tabla_errores, lambda valores: "error")
        self._programar_redibujo()

    def _mostrar_detalle_error(self, _evento=None):
        super()._mostrar_detalle_error(_evento)
        seleccion = self.tabla_errores.selection()
        if not seleccion:
            return
        datos = self.errores_por_fila.get(seleccion[0])
        if datos:
            _codigo, lexema, _mensaje, linea, columna = datos
            self._resaltar_en_editor(linea, columna, lexema)

    def _ir_a_token(self, _evento=None):
        seleccion = self.tabla_tokens.selection()
        if not seleccion:
            return
        linea, columna, _tipo, lexema_texto, _valor = self.tabla_tokens.item(
            seleccion[0], "values"
        )
        try:
            lexema = ast.literal_eval(str(lexema_texto))
        except (ValueError, SyntaxError):
            lexema = str(lexema_texto)
        self._resaltar_en_editor(int(linea), int(columna), lexema)

    def _resaltar_en_editor(self, linea, columna, lexema):
        """Mueve el editor a la posición indicada y resalta el lexema."""
        inicio = f"{linea}.{columna - 1}"
        fin = f"{inicio}+{max(1, len(lexema))}c"

        self.editor.tag_remove("token_seleccionado", "1.0", "end")
        self.editor.tag_add("token_seleccionado", inicio, fin)
        self.editor.mark_set("insert", inicio)
        self.editor.see(inicio)
        self._programar_redibujo()


def main():
    ventana = tk.Tk()
    InterfazOhmexMejorada(ventana)
    ventana.mainloop()


if __name__ == "__main__":
    main()
