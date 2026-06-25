"""Guardar y leer el puntaje máximo (récord) en un archivo de texto.

Este módulo es uno de los REQUERIMIENTOS EXTRA: demuestra manejo de archivos.
El récord se guarda en 'record.txt', en la misma carpeta que los demás archivos
del juego. Si el archivo no existe todavía (primera vez que se juega) o está
dañado, simplemente se considera que el récord es 0.
"""

import os

# Ruta del archivo del récord, junto a este .py (independiente de desde dónde
# se ejecute el juego).
RUTA_RECORD = os.path.join(os.path.dirname(__file__), "record.txt")


def cargar_record():
    """Devuelve el récord guardado en disco. Si no hay (o hay un error), devuelve 0."""
    try:
        with open(RUTA_RECORD, "r", encoding="utf-8") as archivo:
            return int(archivo.read().strip())
    except (FileNotFoundError, ValueError):
        # No existe el archivo o su contenido no es un número entero válido.
        return 0


def guardar_record(valor):
    """Guarda 'valor' como nuevo récord SOLO si supera al récord actual.

    Devuelve True si se guardó un récord nuevo, False si no hizo falta o falló.
    """
    if valor <= cargar_record():
        return False
    try:
        with open(RUTA_RECORD, "w", encoding="utf-8") as archivo:
            archivo.write(str(int(valor)))
        return True
    except OSError:
        # Si por alguna razón no se puede escribir, no rompemos el juego.
        return False
