"""Constantes compartidas del juego: ventana y tamaño de celda.

OJO: el número de COLUMNAS y FILAS ya NO vive aquí, porque ahora **cada nivel
tiene su propio tamaño de mapa** (el 1 es pequeño, el 2 mediano, el 3 más grande
con un obstáculo). Esas medidas las define cada nivel en `cocina.py` y la cocina
las guarda en `cocina.columnas` / `cocina.filas`. La capa de dibujo centra la
grilla en la ventana según ese tamaño.
"""

# --- Ventana ---
ANCHO = 1024                       # ancho de la ventana, en píxeles
ALTO = 768                         # alto de la ventana, en píxeles
TITULO = "Crazy Snack Rush TEC"    # texto de la barra de título
FPS = 60                           # cuadros por segundo del game loop

# --- Celda y HUD ---
TAMANO_CELDA = 64   # lado de cada celda cuadrada, en píxeles
HUD_ALTO = 100      # altura de la franja superior (marcador, pedidos, controles)
