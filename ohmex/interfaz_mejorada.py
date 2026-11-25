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

Ejecutar con:
    python -m ohmex.interfaz_mejorada
"""

import ast
import tkinter as tk

from ohmex.interfaz import InterfazOhmex, ROJO, SECUNDARIO


# Colores propios de las mejoras
MARGEN = "#0c1424"
FONDO_ERROR = "#3f1d2b"
FONDO_SELECCION = "#1e3a8a"


class InterfazOhmexMejorada(InterfazOhmex):

    def __init__(self, ventana: tk.Tk):
        self.lineas_con_error = set()
        self._redibujo_pendiente = False
        super().__init__(ventana)

    # ------------------------------------------------------------------
    # Construcción
    # ------------------------------------------------------------------
    def _crear_interfaz(self):
        super()._crear_interfaz()
        self._crear_margen_lineas()
        self._configurar_marcas_editor()

        # Saltar al código desde la tabla de tokens
        self.tabla_tokens.bind(
            "<<TreeviewSelect>>", self._ir_a_token, add="+"
        )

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
