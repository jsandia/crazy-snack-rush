"""Sonido del juego SINTETIZADO en código (sin archivos de audio).

Como no usamos archivos .wav/.mp3, cada efecto se genera matemáticamente: se
calculan las muestras de una onda (seno o cuadrada), se les aplica una pequeña
envolvente para que no "chasqueen", y se arman en un buffer de bytes que Pygame
convierte en un Sound. Es un requerimiento extra (audio) hecho 100% con código.

No hay música de fondo (por decisión de diseño): solo efectos. Todo está
protegido: si el sistema no tiene tarjeta de sonido, las funciones no hacen nada.
"""

import math
import struct
import pygame

FRECUENCIA = 22050        # muestras por segundo
_disponible = False       # ¿se pudo iniciar el audio?
_silenciado = False       # mute (tecla M)
_sonidos = {}             # nombre -> Sound


def _muestras_a_sound(muestras):
    """Convierte una lista de números (-1.0 a 1.0) en un Sound de 16 bits."""
    buf = bytearray()
    for v in muestras:
        entero = int(max(-1.0, min(1.0, v)) * 32767)
        buf += struct.pack("<h", entero)
    return pygame.mixer.Sound(buffer=bytes(buf))


def _envolvente(i, n, ataque=0.008, caida=0.06):
    """Factor 0..1 que sube al inicio y baja al final (evita los 'clics')."""
    t = i / FRECUENCIA
    total = n / FRECUENCIA
    subida = t / ataque if ataque > 0 else 1.0
    bajada = (total - t) / caida if caida > 0 else 1.0
    return max(0.0, min(1.0, subida, bajada))


def _secuencia(notas, volumen=0.4, forma="seno"):
    """Crea un Sound a partir de una lista de (frecuencia, duración_seg)."""
    muestras = []
    for freq, dur in notas:
        n = int(FRECUENCIA * dur)
        for i in range(n):
            t = i / FRECUENCIA
            onda = math.sin(2 * math.pi * freq * t)
            if forma == "cuadrada":
                onda = 1.0 if onda >= 0 else -1.0
            muestras.append(volumen * onda * _envolvente(i, n))
    return _muestras_a_sound(muestras)


def _crear_sonidos():
    """Genera todos los efectos una sola vez al iniciar."""
    _sonidos["recoger"] = _secuencia([(440, 0.05), (660, 0.05)], 0.35)
    _sonidos["soltar"] = _secuencia([(520, 0.05), (330, 0.05)], 0.30)
    _sonidos["listo"] = _secuencia([(523, 0.07), (659, 0.10)], 0.35)
    _sonidos["quemado"] = _secuencia([(120, 0.18), (90, 0.12)], 0.35, forma="cuadrada")
    _sonidos["entrega"] = _secuencia([(523, 0.06), (659, 0.06), (784, 0.10)], 0.40)
    _sonidos["combo"] = _secuencia([(659, 0.05), (880, 0.05), (1175, 0.08)], 0.40)
    _sonidos["vencida"] = _secuencia([(400, 0.10), (250, 0.16)], 0.35)
    _sonidos["fallo"] = _secuencia([(300, 0.14), (200, 0.14), (120, 0.20)], 0.35, forma="cuadrada")
    _sonidos["nivel"] = _secuencia([(523, 0.09), (659, 0.09), (784, 0.09), (1047, 0.16)], 0.40)


def init():
    """Intenta iniciar el audio. Si falla, queda 'no disponible' (silencioso)."""
    global _disponible
    try:
        pygame.mixer.init(FRECUENCIA, -16, 1)
        _crear_sonidos()
        _disponible = True
    except Exception:
        _disponible = False


def reproducir(nombre):
    """Reproduce un efecto por su nombre (no hace nada si está mute o no hay audio)."""
    if not _disponible or _silenciado or nombre is None:
        return
    sonido = _sonidos.get(nombre)
    if sonido is not None:
        sonido.play()


def alternar_silencio():
    """Activa/desactiva el mute (tecla M). Devuelve el nuevo estado."""
    global _silenciado
    _silenciado = not _silenciado
    return _silenciado


def esta_silenciado():
    return _silenciado
