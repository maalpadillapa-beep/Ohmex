import sys
from pathlib import Path

from ohmex.lexer import analizar
from ohmex.parser import analizar_sintaxis


# Mostrar la tabla de tokens
def mostrar_tokens(tokens):

    print("\n" + "=" * 85)
    print("TABLA DE TOKENS")
    print("=" * 85)

    print(
        f"{'LINEA':<8}"
        f"{'COLUMNA':<10}"
        f"{'TOKEN':<23}"
        f"LEXEMA"
    )

    print("-" * 85)

    total = 0

    for token in tokens:

        if token.tipo == "ERROR_LEXICO":
            continue

        print(
            f"{token.linea:<8}"
            f"{token.columna:<10}"
            f"{token.tipo:<23}"
            f"{repr(token.lexema)}"
        )

        if token.tipo != "EOF":
            total += 1

    print("-" * 85)
    print(f"Total de tokens validos: {total}")


# Mostrar la tabla de errores
def mostrar_errores(tokens):

    errores = [
        token for token in tokens
        if token.tipo == "ERROR_LEXICO"
    ]

    print("\n" + "=" * 85)
    print("TABLA DE ERRORES LEXICOS")
    print("=" * 85)

    if not errores:
        print("No se encontraron errores lexicos.")
        return 0

    print(
        f"{'CODIGO':<10}"
        f"{'LINEA':<8}"
        f"{'COLUMNA':<10}"
        f"{'LEXEMA':<25}"
        f"DESCRIPCION"
    )

    print("-" * 85)

    for error in errores:

        codigo, lexema, mensaje, linea, columna = error.valor

        # Acortar lexemas largos solo para la tabla
        lexema_visible = repr(lexema)

        if len(lexema_visible) > 23:
            lexema_visible = lexema_visible[:20] + "..."

        print(
            f"{codigo:<10}"
            f"{linea:<8}"
            f"{columna:<10}"
            f"{lexema_visible:<25}"
            f"{mensaje}"
        )

    print("-" * 85)
    print(f"Total de errores lexicos: {len(errores)}")

    return len(errores)


# Mostrar los errores sintacticos
def mostrar_errores_sintacticos(errores):

    print("\n" + "=" * 85)
    print("TABLA DE ERRORES SINTACTICOS")
    print("=" * 85)

    if not errores:
        print("No se encontraron errores sintacticos.")
        return 0

    print(
        f"{'CODIGO':<10}"
        f"{'LINEA':<8}"
        f"{'COLUMNA':<10}"
        f"TOKEN ENCONTRADO"
    )
    print("-" * 85)

    for error in errores:
        print(
            f"{error.codigo:<10}"
            f"{error.linea:<8}"
            f"{error.columna:<10}"
            f"{error.encontrado}"
        )
        print(f"  Lexema encontrado: {error.lexema!r}")
        if error.es_insercion:
            print(f"  Deteccion: linea {error.linea_encontrado}, columna {error.columna_encontrado}")
            print("  La ubicacion de la tabla indica donde insertar el delimitador.")
        print(f"  Esperados: {', '.join(error.esperados)}")
        print(f"  Descripcion: {error.mensaje}")
        print("-" * 85)

    print(f"Total de errores sintacticos: {len(errores)}")

    return len(errores)


# Funcion principal
def main():

    argumentos = sys.argv[1:]
    solo_lexico = "--solo-lexico" in argumentos

    if solo_lexico:
        argumentos.remove("--solo-lexico")

    if len(argumentos) != 1 or argumentos[0].startswith("--"):
        print("Uso: python -m ohmex archivo.ohmex [--solo-lexico]")
        return 2

    ruta = Path(argumentos[0])

    if not ruta.is_file():
        print(f"Error: no existe el archivo {ruta}")
        return 2

    if ruta.suffix.lower() != ".ohmex":
        print("Error: el archivo debe tener extension .ohmex")
        return 2

    try:
        codigo = ruta.read_text(encoding="utf-8-sig")

    except (OSError, UnicodeError) as error:
        print(f"Error al leer el archivo: {error}")
        return 2

    print("=" * 85)
    if solo_lexico:
        print("ANALIZADOR LEXICO OHMEX")
    else:
        print("ANALIZADOR LEXICO Y SINTACTICO OHMEX")
    print("=" * 85)

    print(f"\nArchivo analizado: {ruta.name}")

    # Primera fase: analisis lexico
    tokens = analizar(codigo)
    mostrar_tokens(tokens)
    total_lexicos = mostrar_errores(tokens)

    # Segunda fase: analisis sintactico
    # None indica que el parser no se ejecuto.
    total_sintacticos = None

    if not solo_lexico:
        errores_sintacticos = analizar_sintaxis(tokens)
        total_sintacticos = mostrar_errores_sintacticos(errores_sintacticos)

    print("\n" + "=" * 85)
    print("RESUMEN DEL ANALISIS")
    print("=" * 85)

    print(f"Archivo: {ruta.name}")
    print(f"Errores lexicos encontrados: {total_lexicos}")

    if total_sintacticos is None:
        print("Analisis sintactico: no ejecutado (modo solo lexico).")
    else:
        print(f"Errores sintacticos encontrados: {total_sintacticos}")
        if total_lexicos:
            print("Nota: analisis sintactico con recuperacion; las zonas con errores lexicos pueden quedar sin analizar.")

    if total_lexicos and total_sintacticos:
        print("Estado: Analisis finalizado con errores lexicos y sintacticos.")
    elif total_lexicos:
        print("Estado: Analisis finalizado con errores lexicos.")
    elif total_sintacticos:
        print("Estado: Analisis finalizado con errores sintacticos.")
    elif solo_lexico:
        print("Estado: Analisis lexico correcto.")
    else:
        print("Estado: Analisis lexico y sintactico correcto.")

    print("=" * 85)

    return 1 if total_lexicos or total_sintacticos else 0


if __name__ == "__main__":
    sys.exit(main())
