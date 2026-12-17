# Ohmex

## Analizador léxico y sintáctico para circuitos electrónicos

Ohmex es un lenguaje de dominio específico (DSL) para describir circuitos electrónicos mediante instrucciones escritas en español. Esta versión reconoce tokens, comprueba la estructura de los programas y genera un árbol de sintaxis abstracta (AST).

## Alcance y funcionalidades

- Análisis léxico: nueve palabras reservadas, identificadores, cadenas, literales numéricos con unidades, operadores y delimitadores; comentarios de línea y de bloque; ubicación de tokens y errores E01–E14.
- Análisis sintáctico descendente recursivo basado en una gramática LL(1): declaraciones, redes, conexiones, mediciones y subcircuitos anidados; errores ES01–ES18.
- Recuperación mediante modo pánico y reporte conjunto de errores léxicos y sintácticos. Las zonas dañadas pueden quedar sin analizar; no se garantiza detectar todos los errores de una misma sentencia.
- Construcción del AST con precedencia de `||` sobre `+`, asociatividad por la izquierda y agrupación mediante paréntesis.
- Interfaz gráfica con editor, tablas, diagnósticos y explorador del AST. Exportación a JSON y Graphviz DOT.

El proyecto no realiza análisis semántico, comprobación de referencias, cálculos eléctricos, simulación ni generación de código. La vista Tabla de símbolos de la interfaz muestra la lista de tokens válidos del análisis léxico, sin información semántica.

## Requisitos

Se recomienda Python 3.14, Git y una instalación de Python con Tkinter. No se requieren paquetes adicionales de Python. Graphviz es opcional y solamente se necesita para convertir DOT a una imagen.

## Instalación

El repositorio es privado; necesitas acceso autorizado.

```powershell
git clone https://github.com/maalpadillapa-beep/Ohmex.git
cd Ohmex
py -3.14 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

## Uso desde consola

```powershell
python -m ohmex ejemplos/filtro_rc.ohmex
python -m ohmex ejemplos/prueba_errores.ohmex
python -m ohmex ejemplos/prueba_errores_sintacticos.ohmex
python -m ohmex ejemplos/prueba_errores_mixtos.ohmex
```

Por defecto se ejecutan las dos fases. Para ejecutar únicamente el lexer:

```powershell
python -m ohmex ejemplos/filtro_rc.ohmex --solo-lexico
```

Códigos de salida: `0` análisis correcto, `1` errores del programa, `2` problemas de argumentos o archivos.

## Interfaz gráfica

### Ohmex Estudio (interfaz principal)

```powershell
python -m ohmex.interfaz_nueva
```

Es el diseño principal del proyecto; las nuevas funciones de la interfaz deben agregarse en `ohmex/interfaz_nueva.py`. Tiene tema claro y oscuro (Ctrl+T) y analiza en vivo (léxico y sintáctico) al dejar de escribir, o con F5. Incluye:

- Editor con números de línea, coloreado de sintaxis y errores marcados en el código y en el margen.
- Errores diferenciados por fase en todos los paneles: léxicos con ● en rojo, sintácticos con ▲ en azul. Cuando falta un `;` o un `)`, el Flujo muestra una ficha «falta ;» en el lugar donde debe insertarse.
- Panel de Problemas con filtros por fase y detalle del error seleccionado: token encontrado, tokens esperados y sugerencia.
- Inspector con el recorrido de fases Léxico → Sintáctico → AST, un resumen y las vistas Flujo, Tabla de símbolos, AST (con exportación a JSON y DOT) y Catálogo de errores.

Debe ejecutarse con `-m` desde la raíz del repositorio; `python ohmex/interfaz_nueva.py` falla porque no encuentra el paquete `ohmex`.

### Interfaz clásica

```powershell
python -m ohmex.interfaz
```

Es la primera interfaz; se conserva porque las pruebas `test_interfaz.py` y `test_interfaz_ast.py` la utilizan, y porque Ohmex Estudio reutiliza sus sugerencias y la función `reunir_diagnosticos`. Permite crear, abrir y guardar archivos `.ohmex`, editar código con numeración de líneas y ejecutar el análisis con F5. Las pestañas Tabla de símbolos, Errores, Catálogo y AST muestran los resultados. Se puede navegar al código mediante doble clic sobre un error o un nodo del árbol. La tabla de errores distingue diagnósticos léxicos y sintácticos; para ES09 y ES16 muestra la posición de inserción del delimitador faltante, cuando corresponde.

El AST se muestra únicamente si no hay errores. Se puede expandir, contraer y exportar. Al editar el código se invalidan los resultados anteriores.

## Ejemplo de código Ohmex

```text
circuito "Filtro RC" {
    fuente V1 = 5V;
    resistencia R1 = 1kohm;
    capacitor C1 = 100nF;

    red Rc = R1 + C1;

    conectar V1.positivo -> Rc.a;
    conectar Rc.b -> V1.negativo;

    medir C1.a;
}
```

## Exportación del AST

```powershell
New-Item -ItemType Directory -Force salidas
python -m ohmex.exportacion_ast ejemplos/filtro_rc.ohmex --json salidas/filtro_rc.json --dot salidas/filtro_rc.dot
```

Se puede utilizar `--json`, `--dot` o ambos. Si el programa contiene errores, no se exporta el AST. Una exportación válida puede sobrescribir un archivo de destino existente. No se debe utilizar el archivo fuente como destino.

Si Graphviz está instalado y disponible en PATH:

```powershell
dot -Tpng salidas/filtro_rc.dot -o salidas/filtro_rc.png
```

## API de Python

```python
from ohmex.analisis import analizar_programa

resultado = analizar_programa('circuito "Prueba" { red Rc = R1 + R2 || R3; }')
print(resultado.valido)
print(resultado.total_errores)
if resultado.valido:
    print(resultado.ast.nombre)
```

`ResultadoAnalisis` contiene `tokens`, `errores_lexicos`, `errores_sintacticos` y `ast`. Se mantienen las interfaces `analizar()` del lexer, `analizar_sintaxis()` del parser y `analizar_con_ast()` para obtener el AST y los errores sintácticos.

## Organización del proyecto

```text
Ohmex/
├── ohmex/
│   ├── lexer.py
│   ├── parser.py
│   ├── errores_sintacticos.py
│   ├── nodos_ast.py
│   ├── analisis.py
│   ├── exportacion_ast.py
│   ├── interfaz_nueva.py   (Ohmex Estudio, interfaz principal)
│   ├── interfaz.py         (interfaz clásica)
│   ├── __main__.py
│   └── ... (módulos de reconocimiento léxico)
├── ejemplos/
├── tests/
├── docs/
├── .github/workflows/pruebas.yml
├── .gitignore
└── README.md
```

Consulta también los [criterios léxicos](docs/criterios_lexicos.md).

## Errores léxicos

El analizador contempla 13 códigos:

| Código | Descripción |
|---|---|
| E01 | Símbolo no reconocido |
| E02 | Identificador con inicio incorrecto |
| E03 | Literal numérico sin unidad |
| E04 | Decimal incompleto |
| E05 | Número mal formado |
| E06 | Unidad no reconocida |
| E07 | Prefijo no permitido |
| E08 | Cadena de texto sin cerrar |
| E09 | Comentario de bloque sin cerrar |
| E10 | Operador de paralelo incompleto |
| E11 | Operador de conexión incompleto |
| E12 | Delimitador no definido |
| E13 | Separador decimal incorrecto |
| E14 | Palabra reservada mal escrita |

Los errores se registran mediante el token especial `ERROR_LEXICO`. E14 compara identificadores parecidos a las palabras reservadas al inicio del programa o de una instrucción y sugiere una corrección. En esas posiciones se conserva también ES01 o ES05, respectivamente. Los identificadores en sus posiciones válidas no se reclasifican por semejanza.

La recuperación permite continuar el análisis cuando es posible. En comentarios de bloque sin cerrar, el contenido restante se considera parte del comentario hasta EOF.

## Errores sintácticos

| Código | Descripción breve |
|---|---|
| ES01 | Se esperaba circuito al inicio |
| ES02 | Nombre del circuito entre comillas |
| ES03 | Llave de apertura esperada |
| ES04 | Llave de cierre esperada |
| ES05 | Instrucción válida o cierre de bloque esperado |
| ES06 | Identificador esperado |
| ES07 | Operador de asignación esperado |
| ES08 | Literal numérico con unidad esperado |
| ES09 | Punto y coma esperado |
| ES10 | Contenido después del circuito principal |
| ES11 | Identificador de componente esperado |
| ES12 | Punto esperado |
| ES13 | Nombre de terminal esperado |
| ES14 | Operador de conexión esperado |
| ES15 | Identificador o expresión agrupada esperados |
| ES16 | Paréntesis de cierre esperado |
| ES17 | Operador o fin de expresión esperado |
| ES18 | Token inesperado durante el análisis |

Los mensajes completos se encuentran en `ohmex/errores_sintacticos.py`.

## Pruebas automáticas

```powershell
python -m unittest discover -s tests -v
```

La versión de cierre de la fase 11 cuenta con 192 pruebas aprobadas en la copia local de desarrollo. Las pruebas abarcan reconocimiento léxico, sintaxis, recuperación, consola, AST, exportación e interfaz gráfica. No constituyen una demostración de cobertura exhaustiva.

Para ejecutar las pruebas gráficas se necesita una pantalla disponible. En Linux sin escritorio puede utilizarse Xvfb:

```bash
xvfb-run -a python -m unittest discover -s tests -v
```

GitHub Actions ejecuta la suite al abrir un Pull Request hacia `main` y al actualizar esa rama. El flujo utiliza una pantalla virtual para que Tkinter pueda ejecutar sus pruebas.

## Colaboración con GitHub

Cada integrante trabaja en una rama de funcionalidad. Antes de crear una nueva rama, actualizar `main` mediante `git pull --ff-only`. Revisar `git status`, incorporar únicamente los archivos correspondientes, ejecutar las pruebas, crear el commit y publicar la rama. Integrar los cambios a `main` mediante un Pull Request revisado por el equipo.

No incluir entornos virtuales, cachés de Python, credenciales ni exportaciones temporales en el repositorio.
