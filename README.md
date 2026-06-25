# Crazy Snack Rush TEC

Proyecto 2 — Introducción a la Programación, TEC.
Juego de cocina estilo Overcooked en Python con Pygame.

## Cómo ejecutar

Requiere Python 3.9+ y Pygame.

```bash
# Instalar Pygame (si no lo tienes)
python3 -m pip install pygame

# Ejecutar el juego
cd "ruta/a/PROYECTO_02"
python3 main.py
```

Al arrancar aparece la pantalla de menú. Presiona **ESPACIO** para empezar.

## Controles

| Tecla   | Acción                                             |
|---------|----------------------------------------------------|
| `W A S D` | Mover al chef activo (una celda por pulsación) |
| `TAB`   | Cambiar entre Chef 1 (rojo) y Chef 2 (azul)        |
| `SPACE` | Acción: recoger / dejar a procesar / entregar / botar |
| `P`     | Pausar / continuar (durante el juego)              |
| `M`     | Silenciar / activar el sonido                      |
| `D`     | Cambiar dificultad (en el menú)                    |
| `R`     | Repetir el nivel (solo cuando lo fallas)           |
| `ESC`   | Salir del juego                                    |

El chef activo se distingue por el marco amarillo a su alrededor.

## Cómo se juega

1. Mira el panel **Pedidos** arriba a la derecha: te muestra hasta 3 órdenes activas con su lista de ingredientes, los puntos que da y una barra de tiempo (verde → amarilla → roja).
2. Recoge un ingrediente acercándote a una **Despensa**, mirando hacia ella y presionando SPACE. Tu mano tiene que estar vacía.
3. Si el ingrediente necesita procesarse (ej. tomate → picar), llévalo a la **estación de trabajo** correcta (Tabla / Sartén / Freidora), presiona SPACE para **dejarlo** ahí y espera a que la **barra de progreso** se llene. Cada estación solo acepta sus ingredientes. ¡En la Sartén y la Freidora, si lo dejas de más se **quema** (barra roja → negro) y hay que botarlo!
4. Cuando el ingrediente esté listo, vuelve a presionar SPACE para **recogerlo** y llévalo a la **EstacionEntrega** (verde, abajo a la derecha); presiona SPACE para agregarlo al plato.
5. Cuando el plato contiene **exactamente** los ingredientes de una receta activa, se entrega automáticamente, suma sus puntos actuales y aparece una nueva orden.
6. **Combo:** si entregas pedidos seguidos sin que se venza ninguno, sube un multiplicador (x2, x3, x4) que aumenta los puntos. Se reinicia si dejas vencer una orden o pasa mucho tiempo sin entregar.
7. El borde de la cocina está lleno de **Mesas** (mostradores de madera): puedes **dejar** un ingrediente en una mesa para liberar la mano o pasárselo al otro chef, y luego cualquiera lo **recoge**.
8. Si te equivocas, usa el **Basurero** (gris, junto a la entrega) para descartar el ingrediente en mano **y** vaciar el plato.
9. ¡Ojo con el tiempo de cada pedido! Cuando se cumple, sus puntos se **parten a la mitad** repetidamente hasta 0; ahí la orden se elimina y se te **resta su puntaje original** (el puntaje del jugador nunca baja de 0).
10. Cada nivel termina cuando se acaba su tiempo. Si alcanzaste el puntaje mínimo, pasas al siguiente nivel. Si no, puedes repetir.

## Niveles

Cada nivel tiene su **propio mapa** (más pequeño que antes; crece con la
dificultad) y su propio set de estaciones. El nivel 3 tiene un **obstáculo
central** que hay que rodear.

| Nivel | Restaurante        | Mapa  | Estaciones de trabajo      | Recetas |
|-------|--------------------|-------|----------------------------|---------|
| 1     | Don D Pollo        | 9×6   | 2 freidoras + tabla        | Pollo frito · Papas fritas |
| 2     | Desayunos Ricos    | 12×7  | freidora + sartén + tabla  | Papas · Huevo a la plancha · Ensalada |
| 3     | Restaurante AK7    | 13×9 + obstáculo | freidora + sartén + tabla | Sándwich de carne · Sándwich de pollo · Sándwich de huevo · Carne con papas · Pollo con papas |

Los tiempos/mínimos mostrados dependen de la dificultad elegida en el menú
(**Fácil / Normal / Difícil**). Los **puntos y el tiempo de cada receta se
calculan según su número de ingredientes**: `puntos = n × 4` y
`tiempo = round((20 + n × 8) × 1.3)`.

## Ingredientes

| Nombre  | Categoría         | Pasos requeridos        | Resultado        |
|---------|-------------------|-------------------------|------------------|
| tomate  | VegetalesYFrutas  | picar (tabla)           | picado           |
| lechuga | VegetalesYFrutas  | picar (tabla)           | picado           |
| pan     | PanesYBases       | ninguno                 | —                |
| pollo   | Proteina          | freír (freidora)        | frito            |
| carne   | Proteina          | plancha (sartén)        | a la plancha     |
| huevo   | Proteina          | plancha (sartén)        | a la plancha     |
| papa    | VegetalesYFrutas  | picar (tabla) → freír (freidora) | frito   |

La **papa** demuestra la preparación de **varios pasos**: primero se corta en la
tabla y luego se fríe en la freidora. Cada estación de trabajo solo acepta sus
ingredientes (`ingredientes_aceptados`): Tabla → tomate/lechuga/papa, Sartén →
carne/huevo, Freidora → pollo/papa. En las estaciones de cocción (Sartén y
Freidora) el ingrediente se **quema** si se deja demasiado tiempo. Las proteínas
marcan `cocinada=True` al completar su paso de cocción.

## Estructura del código

```
PROYECTO_02/
├── main.py              # Entrada del programa: I/O + dibujo (sin lógica de juego)
├── config.py           # Constantes compartidas (ventana y grilla)
├── juego.py             # Clase Juego: estados y niveles
├── cocina.py            # Clase Cocina + configs de los 3 niveles
├── chef.py              # Clase Chef
├── estacion.py          # Estacion (base), Despensa, EstacionTrabajo, TablaDePicar,
#                        # Sarten, Freidora, EstacionEntrega, Basurero, Mesa
├── ingrediente.py       # Ingrediente (base), VegetalesYFrutas, PanesYBases, Proteina
├── plato.py             # Clase Plato
├── receta.py            # Clase Receta
├── almacenamiento.py    # Récord guardado en archivo (extra: manejo de archivos)
├── render.py            # Capa visual: dibujo + animación + partículas + HUD
├── audio.py             # Sonido sintetizado en código (sin archivos)
├── recursos.py          # Carga de la fuente y paleta de colores por temática
├── pruebas.py           # Pruebas de la lógica (no abre la ventana)
├── assets/              # fuente.ttf (Baloo 2, OFL) + su licencia
├── record.txt           # (se crea solo) puntaje máximo guardado
├── stuff/               # Diagrama UML, enunciado PDF y notas (CLAUDE.md)
└── docs/superpowers/    # Specs de diseño (registro del proceso)
```

El **modelo** (juego/cocina/chef/estación/ingrediente/receta/plato) está separado
de la **vista** (`render.py`) y del **sonido** (`audio.py`). La cocina solo expone
un pequeño "bus de eventos" (`Cocina.eventos`) que la vista lee cada cuadro para
animar; así se puede mejorar la presentación sin tocar las reglas.

Para correr las pruebas de la lógica (recomendado antes de entregar):

```bash
python3 pruebas.py    # imprime "TODO OK" si las 10 pruebas pasan
```

## Diagrama de clases

El diseño orientado a objetos sigue el diagrama UML en
[`diagrama_clases_crazy_snack_rush.mermaid`](./diagrama_clases_crazy_snack_rush.mermaid).
Resumen de las jerarquías clave:

- **Juego** ⟶ controla 1..3 **Cocina**.
- **Cocina** ⟶ contiene 2 **Chef**, varias **Estacion**, lista de **Receta** activas.
- **Ingrediente** (madre) ⟵ `VegetalesYFrutas`, `PanesYBases`, `Proteina`.
- **Estacion** (madre) ⟵ `Despensa`, `EstacionEntrega`, `EstacionTrabajo`, `Basurero`.
  - **EstacionTrabajo** ⟵ `TablaDePicar`, `Sarten`, `Freidora`.
- **Plato** acumula **Ingrediente**.
- **Receta** lleva una lista de pares `(nombre, estado)` y compara contra el plato.

## Responsabilidades por archivo

- **`main.py`**: game loop principal (eventos → actualizar → dibujar → tick) y traducción de teclas. **No** contiene lógica de juego ni dibujo: delega la acción en `Cocina.interactuar_chef_activo()`, el dibujo en `render.py` y el sonido en `audio.py`. Drena `Cocina.eventos` para disparar efectos. Arranque dentro de `main()` (con `if __name__ == "__main__":`).
- **`render.py`**: toda la capa visual. Dibuja cocina, HUD, tickets de pedido (con iconos y anillo de tiempo), menú y overlays. Maneja la **animación** (chefs que se deslizan), **partículas** (humo/fuego/chispas), **texto flotante** y **screen shake**. El fondo y los acentos cambian por temática.
- **`audio.py`**: efectos de sonido **sintetizados en código** (sin archivos de audio), con mute (M). Tolera que no haya audio disponible.
- **`recursos.py`**: carga la fuente (Baloo 2, con respaldos) y la paleta de colores por temática.
- **`config.py`**: constantes compartidas (tamaño de ventana y de la grilla). Una sola fuente de verdad para `COLUMNAS`/`FILAS`, que antes estaban duplicadas en `main.py` y `cocina.py`.
- **`juego.py`**: máquina de estados del juego (`menu`, `jugando`, `nivel_completado`, `nivel_fallido`, `ganaste`). Crea una nueva `Cocina` al pasar o repetir un nivel.
- **`cocina.py`**: el nivel en sí. Tiene chefs, estaciones, pedidos activos, puntaje, tiempo restante y catálogo de recetas. Centraliza la acción del jugador en `interactuar_chef_activo()` y aplica la **penalización** cuando un pedido se vence (resta su valor original, con piso 0). También define las **configuraciones de los 3 niveles** al final del archivo.
- **`chef.py`**: posición en la grilla, dirección, ingrediente en mano. El método `mover` recibe una función `es_celda_libre` para no depender directamente del resto del mundo.
- **`estacion.py`**: jerarquía de estaciones. Cada subclase sobrescribe `interactuar(chef)`; las de trabajo además sobrescriben `actualizar(dt)` para procesar el ingrediente **con el tiempo** (y quemarlo si se deja de más). `Cocina` llama `actualizar(dt)` a todas por igual (polimorfismo).
- **`ingrediente.py`**: jerarquía de ingredientes. `avanzar_paso(paso)` solo avanza si el paso recibido coincide con el siguiente paso requerido (orden estricto). `quemar()` arruina el ingrediente.
- **`plato.py`**: contenedor simple con `agregar`, `vaciar`, `esta_vacio`.
- **`receta.py`**: pedido con lista de `(nombre, estado)`. Mantiene sus puntos completos hasta que se cumple su tiempo; luego los **parte a la mitad** hasta 0. `comparar_receta(plato)` valida por multiset (orden no importa).
- **`almacenamiento.py`**: lee/guarda el récord en `record.txt` (manejo de archivos, requerimiento extra).

## Notas técnicas

- **Game loop a 60 FPS** controlado con `pygame.time.Clock().tick(60)`. El `dt` (delta time en segundos) se usa para descontar tiempo de recetas y del nivel.
- **Movimiento por celdas** (no continuo): cada presión de WASD avanza una celda. Más simple de razonar para colisiones e interacciones que el movimiento por píxeles.
- **Comparación de recetas** vía `collections.Counter` sobre tuplas `(nombre, estado)`, así que el orden de los ingredientes en el plato no importa.
- **Despensas crean ingredientes nuevos** cada vez que se interactúa, así que el juego nunca se queda sin materia prima. Esto sigue la regla del PDF de que las despensas son ilimitadas.
- **Las estaciones de trabajo procesan con tiempo**: el chef deja el ingrediente, se cocina durante unos segundos (barra de progreso) y luego lo recoge. En Sartén y Freidora, si se deja de más, se quema.
- **Penalización por vencimiento**: el pedido vale sus puntos completos hasta que se cumple su tiempo; entonces sus puntos se **parten a la mitad** cada 2 s hasta 0. Al llegar a 0 se elimina y se **resta al jugador su puntaje original**; el puntaje nunca baja de 0. Siempre hay al menos un pedido activo mientras quede tiempo.
- **El catálogo de recetas vive en `cocina.py`** dentro de la lista `NIVELES`. Para agregar un nivel basta con añadir un dict al final con su temática y sus recetas (solo listas de ingredientes; los puntos/tiempo se calculan solos).

## Requerimientos extra implementados

1. **Cocción con tiempo + quemado** — las estaciones procesan con una barra de progreso; las de cocción queman el ingrediente si se deja demasiado.
2. **Sistema de combos** — entregar pedidos seguidos multiplica los puntos (hasta x4).
3. **Récord persistente** — el mejor puntaje se guarda en `record.txt` y se muestra en el menú (manejo de archivos).
4. **Pausa + selección de dificultad** — tecla `P` para pausar y Fácil/Normal/Difícil en el menú.

## Créditos

Autor: José Sandí — TEC, 2026.
