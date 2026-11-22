
# Ohmex

## Analizador léxico para circuitos electrónicos

Ohmex es una propuesta de lenguaje de programación de dominio específico (DSL), diseñada para describir circuitos electrónicos mediante instrucciones escritas en español.

Este proyecto corresponde al desarrollo de su primera etapa: el analizador léxico.

El programa permite leer archivos con extensión `.ohmex`, reconocer sus tokens, detectar errores léxicos y mostrar los resultados en tablas.

## Tecnologías utilizadas

- Python 3.14
- Visual Studio Code
- Git y GitHub
- Expresiones regulares de Python
- unittest para pruebas automáticas

## Funcionalidades implementadas

El analizador puede:

- Reconocer las nueve palabras reservadas de Ohmex.
- Identificar nombres de variables y componentes.
- Reconocer literales numéricos con unidades eléctricas.
- Reconocer cadenas de texto.
- Reconocer operadores y delimitadores.
- Ignorar espacios y comentarios.
- Registrar líneas y columnas.
- Detectar los errores léxicos E01 a E13.
- Continuar el análisis después de errores recuperables.
- Generar el token EOF.
- Mostrar tablas de tokens y errores.

## Estructura del proyecto

```text
Ohmex/
├── ohmex/
│   ├── __init__.py
│   ├── __main__.py
│   ├── tokens.py
│   ├── reservadas.py
│   ├── identificadores.py
│   ├── literales.py
│   ├── cadenas.py
│   ├── simbolos.py
│   ├── comentarios.py
│   ├── errores.py
│   ├── errores_numericos.py
│   └── lexer.py
├── ejemplos/
│   ├── filtro_rc.ohmex
│   └── prueba_errores.ohmex
├── tests/
│   ├── __init__.py
│   ├── test_errores_lexicos.py
│   ├── test_casos_limite.py
│   └── test_identificadores_numericos.py
├── docs/
├── .gitignore
└── README.md
```

## Requisitos

Se recomienda utilizar Python 3.14 y Git.

Para verificar la instalación:

```powershell
py -3.14 --version
git --version
```

## Instalación

### 1. Clonar el repositorio

El repositorio es privado, por lo que necesitas una invitación aceptada para acceder.

```powershell
git clone https://github.com/maalpadillapa-beep/Ohmex.git
```

### 2. Entrar al proyecto

```powershell
cd Ohmex
```

### 3. Crear el entorno virtual

```powershell
py -3.14 -m venv .venv
```

### 4. Activar el entorno virtual

En PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

No es necesario instalar librerías externas para ejecutar la versión actual del analizador.

## Ejecutar Ohmex

Para analizar el ejemplo válido:

```powershell
python -m ohmex ejemplos/filtro_rc.ohmex
```

Para analizar el archivo que contiene errores:

```powershell
python -m ohmex ejemplos/prueba_errores.ohmex
```

El programa muestra una tabla de tokens reconocidos, una tabla de errores léxicos y un resumen del análisis.

También puedes crear tus propios archivos `.ohmex` y proporcionar su ruta.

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

Los errores se registran mediante el token especial `ERROR_LEXICO`.

La recuperación permite continuar el análisis cuando es posible. En comentarios de bloque sin cerrar, el contenido restante se considera parte del comentario hasta EOF.

## Pruebas automáticas

Para ejecutar las pruebas:

```powershell
python -m unittest discover -s tests -v
```

La versión actual cuenta con 12 pruebas automatizadas, que incluyen casos individuales y subpruebas.

Estas pruebas comprueban los ejemplos principales del lenguaje, pero no garantizan que se hayan cubierto todas las entradas posibles.

## Colaboración con GitHub

Cada integrante debe trabajar en una rama independiente.

Primero, actualizar la rama principal:

```powershell
git switch main
git pull --ff-only origin main
```

Crear una rama para la nueva funcionalidad:

```powershell
git switch -c feature/nombre-funcionalidad
```

Después de modificar y probar el código:

```powershell
git add .
git commit -m "feat: descripcion del cambio"
git push -u origin feature/nombre-funcionalidad
```

Finalmente, crear un Pull Request en GitHub para revisar e integrar los cambios a `main`.

Se recomienda no modificar directamente la rama principal.

## Estado del proyecto

Actualmente se encuentra implementada una primera versión funcional del analizador léxico.

Todavía quedan pendientes algunas pruebas de casos ambiguos y mejoras de validación.

El proyecto no incluye por ahora análisis sintáctico, análisis semántico, simulación de circuitos ni generación de código.

Estas funcionalidades corresponden a posibles etapas posteriores del compilador.
