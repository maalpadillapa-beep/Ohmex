
# Criterios de reconocimiento léxico de Ohmex

## 1. Objetivo

Este documento explica algunas decisiones que tomamos durante
la implementación del analizador léxico de Ohmex.

Su propósito es mantener un criterio consistente al reconocer
tokens válidos y clasificar las secuencias incorrectas.

## 2. Reconocimiento de identificadores

Los identificadores de Ohmex deben comenzar con una letra.

Después pueden contener letras, números y guiones bajos.

Ejemplos válidos:

- R1
- V1
- Rcarga
- resistencia_2
- área1

Ejemplos incorrectos:

- _R1
- _sensor
- 2resistencia

Las secuencias que comienzan con guion bajo generan E02.

Las que comienzan con un número se examinan primero como
candidatas a literales numéricos.

## 3. Reconocimiento de literales numéricos

Los literales numéricos deben incluir un valor y una unidad.

Pueden incorporar un prefijo del Sistema Internacional.

Prefijos permitidos:

p, n, u, µ, m, k, M, G

Unidades permitidas:

ohm, F, H, V, A, Hz

Ejemplos válidos:

- 9V
- 4.7kohm
- 100nF
- 2.5mA
- 10Hz

## 4. Prioridad de clasificación de errores

Durante la implementación encontramos secuencias que pueden
interpretarse de diferentes maneras.

Para mantener un comportamiento consistente, establecimos
las siguientes reglas:

1. Si la secuencia comienza con guion bajo y tiene la forma
   de un identificador, se registra E02.

2. Si comienza con un número, se examina como candidato
   a literal numérico.

3. Si el número no contiene una unidad, se registra E03.

4. Si el decimal está incompleto, se registra E04.

5. Si el número contiene varios puntos decimales, se
   registra E05.

6. Si contiene una unidad o un sufijo no reconocido,
   se registra E06.

7. Si contiene un prefijo no permitido seguido de una
   unidad válida, se registra E07.

8. Si utiliza coma como separador decimal, se registra E13.

## 5. Ejemplos de clasificación

| Entrada | Resultado |
|---|---|
| R1 | IDENTIFICADOR |
| _R1 | E02 |
| 2resistencia | E06 |
| 2sensor | E06 |
| 2R1 | E06 |
| 12W | E06 |
| 12Watts | E06 |
| 10V2 | E06 |
| 10xF | E07 |
| 10V | LITERAL |
| 2ohm | LITERAL |

## 6. Coincidencia más larga

El analizador debe evitar dividir una secuencia incorrecta
cuando sus caracteres pertenecen al mismo candidato léxico.

Por ejemplo:

10Vx

No debe convertirse en el literal 10V y el identificador x.

Debe registrarse como una secuencia incorrecta completa.

Lo mismo sucede con:

5.5.2V

Debe producir un único error E05.

## 7. Recuperación de errores

Ohmex utiliza el token ERROR_LEXICO para registrar los
errores encontrados.

Cuando es posible, continúa reconociendo los siguientes
elementos del programa.

En las cadenas sin cerrar, la recuperación continúa
desde el siguiente salto de línea.

En los comentarios de bloque sin cerrar, se considera
el contenido restante hasta llegar al final del archivo.

## 8. Limitaciones

La clasificación de algunas secuencias puede ser ambigua.

Por ejemplo, 2sensor podría representar un identificador
incorrecto o un literal con unidad desconocida.

El analizador no puede determinar siempre la intención
original del programador.

Por eso, esta implementación aplica una política fija
basada en el carácter inicial y la estructura del candidato.

Esta política es una decisión de implementación adicional
a las reglas establecidas en la propuesta original.

La clasificación y la recuperación deberán seguir
evaluándose con nuevos casos de prueba.

## Palabras reservadas mal escritas (E14)

Si un identificador aparece al inicio del texto o después de `{`, `;` o `}`
y se parece a una palabra reservada, se compara con las nueve palabras
del lenguaje. Se admiten errores de una o dos letras (según la longitud),
intercambios de letras contiguas y abreviaturas claras como `fue` y `resiste`.
Se emite un token `ERROR_LEXICO` con el código E14 y la sugerencia de escritura.
Si hay empate entre candidatos, no se emite E14.

Ejemplo: `resiste R1 = 100ohm;` dentro de un circuito genera E14 y ES05.
El mismo texto `resiste` como nombre de componente o terminal es válido.
El parser conserva ES01 en la cabecera y ES05 al inicio de una instrucción
con E14, y recupera el análisis mediante modo pánico.
La regla es contextual y aproximada; no pretende detectar todas las erratas
ni cambia las expresiones regulares de identificadores.
