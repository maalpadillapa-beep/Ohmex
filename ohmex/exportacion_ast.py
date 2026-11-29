"""Exportar el AST de Ohmex a JSON y Graphviz DOT."""

import argparse
import json
from dataclasses import fields
from pathlib import Path

from ohmex.analisis import analizar_programa
from ohmex.nodos_ast import (
    Nodo, NodoPrograma, NodoSubcircuito, NodoDeclaracion, NodoRed,
    NodoConexion, NodoMedicion, NodoTerminal, NodoLiteral,
    NodoIdentificador, NodoOperacionBinaria,
)


# Convertir los nodos recursivamente sin perder su tipo ni su ubicacion.
def ast_a_diccionario(ast: Nodo) -> dict:
    if not isinstance(ast, Nodo):
        raise ValueError("Se requiere un nodo AST valido.")

    datos = {"tipo": ast.tipo}
    for campo in fields(ast):
        valor = getattr(ast, campo.name)
        if isinstance(valor, Nodo):
            valor = ast_a_diccionario(valor)
        elif isinstance(valor, tuple):
            valor = [ast_a_diccionario(nodo) for nodo in valor]
        datos[campo.name] = valor
    return datos


def ast_a_json(ast: Nodo) -> str:
    return json.dumps(ast_a_diccionario(ast), ensure_ascii=False, indent=4) + "\n"


# Etiquetas breves y legibles para cada tipo de nodo.
def etiqueta_nodo(nodo: Nodo) -> str:
    if isinstance(nodo, (NodoPrograma, NodoSubcircuito, NodoRed, NodoIdentificador)):
        detalle = nodo.nombre
    elif isinstance(nodo, NodoDeclaracion):
        detalle = f"{nodo.tipo_componente} {nodo.nombre}"
    elif isinstance(nodo, NodoTerminal):
        detalle = f"{nodo.componente}.{nodo.nombre}"
    elif isinstance(nodo, NodoLiteral):
        detalle = nodo.lexema
    elif isinstance(nodo, NodoOperacionBinaria):
        detalle = nodo.operador
    else:
        detalle = ""
    titulo = f"{nodo.tipo}: {detalle}" if detalle else nodo.tipo
    return f"{titulo}\nL{nodo.linea}:C{nodo.columna}"


# Escapar cadenas para etiquetas DOT entre comillas.
def _cadena_dot(texto: str) -> str:
    texto = (texto.replace("\\", "\\\\")
             .replace('"', '\\"')
             .replace("\r\n", "\n")
             .replace("\r", "\n")
             .replace("\n", "\\n")
             .replace("\t", "    "))
    return '"' + texto + '"'


def ast_a_dot(ast: Nodo) -> str:
    if not isinstance(ast, Nodo):
        raise ValueError("Se requiere un nodo AST valido.")

    lineas = [
        "digraph AST_Ohmex {",
        '    graph [charset="UTF-8", rankdir=TB, ordering=out];',
        '    node [shape=box, style="rounded,filled", fillcolor="#E8F0FE", fontname="Arial"];',
        '    edge [fontname="Arial", fontsize=10];',
    ]
    siguiente = 0

    def visitar(nodo: Nodo) -> str:
        nonlocal siguiente
        identificador = f"n{siguiente}"
        siguiente += 1
        lineas.append(f"    {identificador} [label={_cadena_dot(etiqueta_nodo(nodo))}];")
        for campo in fields(nodo):
            valor = getattr(nodo, campo.name)
            if isinstance(valor, Nodo):
                hijo = visitar(valor)
                lineas.append(f"    {identificador} -> {hijo} [label={_cadena_dot(campo.name)}];")
            elif isinstance(valor, tuple):
                for numero, elemento in enumerate(valor, 1):
                    hijo = visitar(elemento)
                    relacion = f"sentencia {numero}" if campo.name == "sentencias" else f"{campo.name} {numero}"
                    lineas.append(f"    {identificador} -> {hijo} [label={_cadena_dot(relacion)}];")
        return identificador

    visitar(ast)
    lineas.append("}")
    return "\n".join(lineas) + "\n"


def exportar_json(ast: Nodo, ruta: str | Path) -> Path:
    destino = Path(ruta)
    destino.write_text(ast_a_json(ast), encoding="utf-8")
    return destino


def exportar_dot(ast: Nodo, ruta: str | Path) -> Path:
    destino = Path(ruta)
    destino.write_text(ast_a_dot(ast), encoding="utf-8")
    return destino


# Herramienta de consola independiente: no modifica el analizador habitual.
def main(argv: list[str] | None = None) -> int:
    opciones = argparse.ArgumentParser(description="Exportar un AST valido de Ohmex.")
    opciones.add_argument("archivo", type=Path, help="Programa .ohmex")
    opciones.add_argument("--json", type=Path, metavar="RUTA", help="Archivo JSON de salida")
    opciones.add_argument("--dot", type=Path, metavar="RUTA", help="Archivo DOT de salida")
    args = opciones.parse_args(argv)

    destinos = [ruta for ruta in (args.json, args.dot) if ruta is not None]
    if not destinos:
        opciones.error("Indica --json, --dot o ambos.")
    if args.archivo.suffix.lower() != ".ohmex":
        opciones.error("El archivo de entrada debe tener extension .ohmex.")
    if args.json is not None and args.json.suffix.lower() != ".json":
        opciones.error("La salida JSON debe tener extension .json.")
    if args.dot is not None and args.dot.suffix.lower() != ".dot":
        opciones.error("La salida DOT debe tener extension .dot.")

    try:
        # Evitar sobrescribir el codigo fuente o reutilizar un mismo destino.
        rutas = [args.archivo, *destinos]
        for i, primera in enumerate(rutas):
            for segunda in rutas[i + 1:]:
                if (primera.resolve() == segunda.resolve()
                        or (primera.exists() and segunda.exists() and primera.samefile(segunda))):
                    opciones.error("La entrada y las salidas deben ser archivos distintos.")
        codigo = args.archivo.read_text(encoding="utf-8-sig")
        resultado = analizar_programa(codigo)
        if not resultado.valido:
            print("No se exporto el AST: el programa contiene errores.")
            print(f"Errores lexicos: {len(resultado.errores_lexicos)}")
            print(f"Errores sintacticos: {len(resultado.errores_sintacticos)}")
            for token in resultado.errores_lexicos:
                codigo_error, lexema, mensaje, linea, columna = token.valor
                print(f"{codigo_error} L{linea}:C{columna} {lexema!r}: {mensaje}")
            for error in resultado.errores_sintacticos:
                print(f"{error.codigo} L{error.linea}:C{error.columna}: {error.mensaje}")
            return 1

        if args.json is not None:
            print(f"JSON exportado: {exportar_json(resultado.ast, args.json)}")
        if args.dot is not None:
            print(f"DOT exportado: {exportar_dot(resultado.ast, args.dot)}")
    except (OSError, UnicodeError) as error:
        print(f"Error de archivo: {error}")
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
