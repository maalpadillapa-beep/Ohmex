
import sys
from pathlib import Path

from ohmex.lexer import analizar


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


# Funcion principal
def main():

    if len(sys.argv) != 2:
        print("Uso: python -m ohmex archivo.ohmex")
        return 2

    ruta = Path(sys.argv[1])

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
    print("ANALIZADOR LEXICO OHMEX")
    print("=" * 85)

    print(f"\nArchivo analizado: {ruta.name}")

    # Ejecutar el analizador
    tokens = analizar(codigo)

    # Mostrar los resultados
    mostrar_tokens(tokens)
    total_errores = mostrar_errores(tokens)

    print("\n" + "=" * 85)
    print("RESUMEN DEL ANALISIS")
    print("=" * 85)

    print(f"Archivo: {ruta.name}")
    print(f"Errores lexicos encontrados: {total_errores}")

    if total_errores == 0:
        print("Estado: Analisis lexico correcto.")
    else:
        print("Estado: Analisis finalizado con errores lexicos.")

    print("=" * 85)

    return 1 if total_errores else 0


if __name__ == "__main__":
    sys.exit(main())
