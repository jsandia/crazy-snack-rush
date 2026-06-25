"""Carga de recursos visuales: la fuente del juego y la paleta por temática.

La fuente es Baloo 2 (licencia OFL, incluida en assets/). Si por alguna razón no
se puede cargar, se cae con elegancia a una fuente del sistema y, en último caso,
a la fuente por defecto de Pygame. Así el juego nunca se rompe por la tipografía.
"""

import os
import pygame

RUTA_FUENTE = os.path.join(os.path.dirname(__file__), "assets", "fuente.ttf")

# Guardamos las fuentes ya creadas por tamaño para no recrearlas en cada cuadro.
_cache_fuentes = {}


def obtener_fuente(tamano):
    """Devuelve una fuente del tamaño pedido (en píxeles), con respaldos."""
    if tamano in _cache_fuentes:
        return _cache_fuentes[tamano]
    fuente = None
    try:
        fuente = pygame.font.Font(RUTA_FUENTE, tamano)        # 1) la fuente incluida
    except Exception:
        try:
            ruta = pygame.font.match_font("baloo2,avenirnext,arialrounded,verdana")
            fuente = pygame.font.Font(ruta, tamano) if ruta else None  # 2) una del sistema
        except Exception:
            fuente = None
    if fuente is None:
        fuente = pygame.font.SysFont(None, tamano)            # 3) la de Pygame
    _cache_fuentes[tamano] = fuente
    return fuente


# Paleta de colores por temática. Cada nivel cambia el FONDO y los acentos, así
# cada restaurante se siente distinto. 'piso' y 'linea' son la cuadrícula.
PALETAS = {
    "Don D Pollo":       {"fondo": (44, 30, 26),  "piso": (60, 42, 36),  "linea": (86, 60, 50),  "acento": (245, 180, 80)},
    "Desayunos Ricos":   {"fondo": (24, 34, 46),  "piso": (34, 48, 62),  "linea": (52, 70, 88),  "acento": (250, 210, 110)},
    "Restaurante AK7":   {"fondo": (34, 26, 44),  "piso": (48, 38, 60),  "linea": (70, 56, 88),  "acento": (200, 140, 240)},
}
PALETA_DEFECTO = {"fondo": (30, 30, 40), "piso": (45, 45, 60), "linea": (70, 70, 90), "acento": (255, 220, 60)}


def paleta(tematica):
    """Devuelve la paleta de la temática (o una por defecto si no se reconoce)."""
    return PALETAS.get(tematica, PALETA_DEFECTO)
