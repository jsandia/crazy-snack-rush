"""Capa visual del juego: dibujo + animación + efectos.

Esta capa NO conoce las reglas: solo lee el estado del modelo (Juego/Cocina) y lo
pinta bonito. Aquí viven la interpolación del movimiento de los chefs, las
partículas (humo, fuego, chispas), el texto flotante de puntos y el "screen
shake". Como cada nivel tiene su propio tamaño de mapa, la grilla se **centra**
en la ventana según las columnas/filas de la cocina actual.
"""

import math
import random
import pygame

from config import ANCHO, ALTO, TAMANO_CELDA, HUD_ALTO
import recursos
from estacion import Despensa, EstacionTrabajo, EstacionEntrega, Basurero, Mesa

COLOR_TEXTO = (245, 245, 250)
COLOR_TEXTO_OSCURO = (40, 30, 26)
COLOR_PERGAMINO = (243, 234, 214)
COLOR_VERDE = (120, 230, 140)
COLOR_ROJO = (235, 90, 80)
COLOR_PUNTOS = (255, 220, 110)

NOMBRE_DIFICULTAD = {"facil": "Fácil", "normal": "Normal", "dificil": "Difícil"}


def dibujar_icono_ingrediente(surf, nombre, estado, cx, cy, r):
    """Dibuja un mini-icono reconocible del ingrediente, centrado en (cx, cy)."""
    if estado == "quemado":
        pygame.draw.circle(surf, (44, 36, 32), (cx, cy), r)
        pygame.draw.circle(surf, (22, 16, 14), (cx, cy), r, 2)
        return
    if nombre == "tomate":
        pygame.draw.circle(surf, (224, 72, 60), (cx, cy), r)
        pygame.draw.circle(surf, (188, 52, 44), (cx, cy), r, 2)
        pygame.draw.polygon(surf, (96, 196, 96), [(cx, cy - r - 3), (cx - 5, cy - r + 2), (cx + 5, cy - r + 2)])
    elif nombre == "lechuga":
        pygame.draw.circle(surf, (92, 192, 78), (cx, cy), r)
        pygame.draw.circle(surf, (128, 214, 112), (cx, cy - 2), max(2, r - 4))
    elif nombre == "pan":
        rect = pygame.Rect(cx - r, cy - r + 2, 2 * r, 2 * r - 4)
        pygame.draw.rect(surf, (214, 168, 108), rect, border_radius=max(3, r // 2))
        pygame.draw.rect(surf, (178, 132, 78), rect, 2, border_radius=max(3, r // 2))
    elif nombre == "pollo":
        col = (236, 200, 150) if estado == "frito" else (240, 202, 202)
        pygame.draw.circle(surf, col, (cx, cy), r)
        pygame.draw.circle(surf, (182, 150, 120), (cx, cy), r, 2)
    elif nombre == "carne":
        col = (150, 84, 60) if estado else (172, 72, 60)
        pygame.draw.circle(surf, col, (cx, cy), r)
        pygame.draw.circle(surf, (110, 52, 42), (cx, cy), r, 2)
    elif nombre == "papa":
        col = (226, 196, 120) if estado == "frito" else (198, 168, 116)
        pygame.draw.ellipse(surf, col, (cx - r, cy - int(r * 0.72), 2 * r, int(r * 1.44)))
        pygame.draw.ellipse(surf, (150, 120, 80), (cx - r, cy - int(r * 0.72), 2 * r, int(r * 1.44)), 2)
    elif nombre == "huevo":
        pygame.draw.circle(surf, (246, 246, 240), (cx, cy), r)
        pygame.draw.circle(surf, (208, 208, 198), (cx, cy), r, 1)
        pygame.draw.circle(surf, (248, 192, 60), (cx, cy), max(2, r // 2))
    else:
        pygame.draw.circle(surf, (220, 220, 220), (cx, cy), r)


class Particula:
    """Una chispa/humo/fuego que se mueve, cae y se desvanece."""

    def __init__(self, x, y, vx, vy, vida, color, radio, gravedad):
        self.x, self.y = x, y
        self.vx, self.vy = vx, vy
        self.vida = self.vida_max = vida
        self.color = color
        self.radio = radio
        self.gravedad = gravedad

    def actualizar(self, dt):
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.vy += self.gravedad * dt
        self.vida -= dt
        return self.vida > 0

    def dibujar(self, surf):
        a = max(0, min(255, int(255 * self.vida / self.vida_max)))
        r = max(1, int(self.radio))
        s = pygame.Surface((r * 2, r * 2), pygame.SRCALPHA)
        pygame.draw.circle(s, (*self.color, a), (r, r), r)
        surf.blit(s, (int(self.x - r), int(self.y - r)))


class TextoFlotante:
    """Un texto que sube y se desvanece (ej. '+12' al entregar)."""

    def __init__(self, x, y, texto, color, fuente):
        self.x, self.y = x, y
        self.texto = texto
        self.color = color
        self.fuente = fuente
        self.vida = self.vida_max = 1.1

    def actualizar(self, dt):
        self.y -= 42 * dt
        self.vida -= dt
        return self.vida > 0

    def dibujar(self, surf):
        a = max(0, min(255, int(255 * self.vida / self.vida_max)))
        img = self.fuente.render(self.texto, True, self.color)
        img.set_alpha(a)
        surf.blit(img, (int(self.x - img.get_width() / 2), int(self.y)))


class Render:
    """Mantiene el estado visual (posiciones animadas, partículas, shake) y dibuja."""

    def __init__(self):
        self.titulo = recursos.obtener_fuente(58)
        self.grande = recursos.obtener_fuente(40)
        self.normal = recursos.obtener_fuente(26)
        self.pequena = recursos.obtener_fuente(20)
        self.mini = recursos.obtener_fuente(16)
        self.chef_vis = {}
        self.particulas = []
        self.textos = []
        self.shake = 0.0
        self.flash = 0.0
        self.t = 0.0
        self._cocina = None
        self._humo_acc = 0.0
        self.gx = 0     # origen de la grilla en píxeles (se centra por nivel)
        self.gy = HUD_ALTO

    # ---------- grilla centrada por nivel ----------

    def _set_origen(self, cocina):
        """Calcula dónde empieza la grilla para que quede centrada en la ventana."""
        if cocina is None:
            return
        ancho = cocina.columnas * TAMANO_CELDA
        alto = cocina.filas * TAMANO_CELDA
        self.gx = (ANCHO - ancho) // 2
        self.gy = HUD_ALTO + (ALTO - HUD_ALTO - alto) // 2

    def _cp(self, columna, fila):
        """Convierte (columna, fila) a píxeles usando el origen centrado actual."""
        return self.gx + columna * TAMANO_CELDA, self.gy + fila * TAMANO_CELDA

    # ---------- estado visual ----------

    def sincronizar(self, cocina):
        """Reinicia el estado visual cuando empieza una cocina nueva."""
        if cocina is self._cocina:
            return
        self._cocina = cocina
        self.chef_vis = {}
        self.particulas = []
        self.textos = []
        self.shake = 0.0
        self.flash = 0.0
        if cocina is not None:
            self._set_origen(cocina)
            for chef in cocina.chefs:
                self.chef_vis[id(chef)] = list(self._cp(chef.columna, chef.fila))

    def _estallido(self, cx, cy, color, n, vel=90, gravedad=120):
        for _ in range(n):
            ang = random.uniform(0, 2 * math.pi)
            v = random.uniform(0.4, 1.0) * vel
            self.particulas.append(Particula(
                cx, cy, math.cos(ang) * v, math.sin(ang) * v,
                random.uniform(0.4, 0.8), color, random.randint(2, 4), gravedad,
            ))

    def evento(self, cocina, ev):
        """Traduce un evento del modelo en efectos visuales."""
        tipo = ev[0]
        if tipo == "entrega":
            ganancia, combo = ev[1], ev[2]
            ent = cocina.primera_estacion(EstacionEntrega)
            if ent is not None:
                px, py = self._cp(ent.columna, ent.fila)
                cx, cy = px + TAMANO_CELDA // 2, py + 4
                self.textos.append(TextoFlotante(cx, cy, f"+{ganancia}", COLOR_VERDE, self.normal))
                self._estallido(cx, py + TAMANO_CELDA // 2, COLOR_VERDE, 16)
                if combo >= 2:
                    self.textos.append(TextoFlotante(cx, cy - 26, f"Combo x{min(combo, 4)}", COLOR_PUNTOS, self.pequena))
        elif tipo == "quemado":
            px, py = self._cp(ev[1], ev[2])
            cx, cy = px + TAMANO_CELDA // 2, py + TAMANO_CELDA // 2
            self._estallido(cx, cy, (240, 120, 40), 18, vel=120, gravedad=-30)
            self.shake = max(self.shake, 0.3)
        elif tipo == "listo":
            px, py = self._cp(ev[1], ev[2])
            self._estallido(px + TAMANO_CELDA // 2, py + TAMANO_CELDA // 2, (250, 230, 150), 8, vel=60)
        elif tipo == "vencida":
            self.shake = max(self.shake, 0.25)
            self.flash = 0.4

    def actualizar(self, dt, juego):
        self.t += dt
        self.shake = max(0.0, self.shake - dt)
        self.flash = max(0.0, self.flash - dt)
        cocina = juego.cocina
        if cocina is not None:
            self._set_origen(cocina)
            for chef in cocina.chefs:
                destino = self._cp(chef.columna, chef.fila)
                vis = self.chef_vis.setdefault(id(chef), list(destino))
                k = min(1.0, dt * 18)   # chefs rápidos: la animación los sigue de cerca
                vis[0] += (destino[0] - vis[0]) * k
                vis[1] += (destino[1] - vis[1]) * k
            self._humo_acc += dt
            if self._humo_acc >= 0.1:
                self._humo_acc = 0.0
                for est in cocina.estaciones:
                    if isinstance(est, EstacionTrabajo) and est.ingrediente is not None and not est.ingrediente.esta_quemado():
                        px, py = self._cp(est.columna, est.fila)
                        cx = px + TAMANO_CELDA // 2
                        if not est.terminado:
                            self.particulas.append(Particula(cx, py + 12, random.uniform(-8, 8), -22, 0.6, (205, 205, 215), 3, -8))
                        elif est.puede_quemar:
                            self.particulas.append(Particula(cx, py + 10, random.uniform(-10, 10), -26, 0.7, (120, 120, 130), 4, -6))
        self.particulas = [p for p in self.particulas if p.actualizar(dt)]
        self.textos = [tx for tx in self.textos if tx.actualizar(dt)]

    # ---------- dibujo principal ----------

    def dibujar(self, pantalla, juego, mensaje_flash, pausado, silenciado):
        cocina = juego.cocina
        pal = recursos.paleta(cocina.tematica) if cocina is not None else recursos.PALETA_DEFECTO
        escena = pygame.Surface((ANCHO, ALTO))
        escena.fill(pal["fondo"])

        if juego.estado == "menu":
            self._dibujar_menu(escena, juego, silenciado)
            pantalla.blit(escena, (0, 0))
            return

        self._set_origen(cocina)
        self._dibujar_cocina(escena, cocina, pal)
        for p in self.particulas:
            p.dibujar(escena)
        for tx in self.textos:
            tx.dibujar(escena)
        self._dibujar_hud(escena, juego, cocina, pal, mensaje_flash, silenciado)
        self._dibujar_panel(escena, cocina)

        sx = sy = 0
        if self.shake > 0:
            amp = self.shake * 10
            sx, sy = random.uniform(-amp, amp), random.uniform(-amp, amp)
        pantalla.fill(pal["fondo"])
        pantalla.blit(escena, (sx, sy))

        if self.flash > 0:
            velo = pygame.Surface((ANCHO, ALTO), pygame.SRCALPHA)
            velo.fill((200, 40, 40, int(120 * self.flash)))
            pantalla.blit(velo, (0, 0))

        if juego.estado in ("nivel_completado", "nivel_fallido", "ganaste"):
            self._dibujar_overlay_transicion(pantalla, juego)
        elif pausado:
            self._dibujar_overlay_pausa(pantalla)

    # ---------- helpers de dibujo ----------

    def _panel(self, surf, rect, color, alpha, borde=None, radio=12):
        x, y, w, h = rect
        s = pygame.Surface((w, h), pygame.SRCALPHA)
        pygame.draw.rect(s, (*color, alpha), (0, 0, w, h), border_radius=radio)
        surf.blit(s, (x, y))
        if borde:
            pygame.draw.rect(surf, borde, (x, y, w, h), 2, border_radius=radio)

    def _barra(self, surf, x, y, w, h, ratio, color):
        ratio = max(0.0, min(1.0, ratio))
        pygame.draw.rect(surf, (50, 50, 60), (x, y, w, h), border_radius=h // 2)
        if ratio > 0:
            pygame.draw.rect(surf, color, (x, y, int(w * ratio), h), border_radius=h // 2)

    def _anillo(self, surf, cx, cy, radio, ratio, color, grosor=4, fondo=(60, 60, 70)):
        pygame.draw.circle(surf, fondo, (cx, cy), radio, grosor)
        ratio = max(0.0, min(1.0, ratio))
        if ratio <= 0:
            return
        pasos = max(1, int(48 * ratio))
        pts = []
        for k in range(pasos + 1):
            ang = -math.pi / 2 + 2 * math.pi * (k / 48)
            pts.append((cx + radio * math.cos(ang), cy + radio * math.sin(ang)))
        if len(pts) >= 2:
            pygame.draw.lines(surf, color, False, pts, grosor)

    def _color_tiempo(self, ratio):
        if ratio > 0.5:
            return (110, 210, 120)
        if ratio > 0.25:
            return (225, 200, 90)
        return COLOR_ROJO

    # ---------- cocina ----------

    def _dibujar_cocina(self, surf, cocina, pal):
        # Piso y líneas de la grilla (centrada).
        gx, gy = self.gx, self.gy
        w, h = cocina.columnas * TAMANO_CELDA, cocina.filas * TAMANO_CELDA
        pygame.draw.rect(surf, pal["piso"], (gx, gy, w, h), border_radius=6)
        for c in range(cocina.columnas + 1):
            x = gx + c * TAMANO_CELDA
            pygame.draw.line(surf, pal["linea"], (x, gy), (x, gy + h))
        for f in range(cocina.filas + 1):
            y = gy + f * TAMANO_CELDA
            pygame.draw.line(surf, pal["linea"], (gx, y), (gx + w, y))

        # Obstáculos (bloques que hay que rodear).
        for (col, fila) in cocina.obstaculos:
            px, py = self._cp(col, fila)
            bloque = pygame.Rect(px + 2, py + 2, TAMANO_CELDA - 4, TAMANO_CELDA - 4)
            pygame.draw.rect(surf, (28, 24, 30), bloque, border_radius=6)
            pygame.draw.rect(surf, (90, 80, 96), bloque, 3, border_radius=6)
            pygame.draw.line(surf, (90, 80, 96), (px + 14, py + 14), (px + TAMANO_CELDA - 14, py + TAMANO_CELDA - 14), 3)
            pygame.draw.line(surf, (90, 80, 96), (px + TAMANO_CELDA - 14, py + 14), (px + 14, py + TAMANO_CELDA - 14), 3)

        chef_act = cocina.chef_activo()
        fcol, ffila = chef_act.celda_al_frente()
        for est in cocina.estaciones:
            self._dibujar_estacion(surf, est, pal, (est.columna == fcol and est.fila == ffila))
        for i, chef in enumerate(cocina.chefs):
            self._dibujar_chef(surf, chef, i == cocina.chef_activo_idx, pal)

    def _dibujar_estacion(self, surf, est, pal, resaltar):
        px, py = self._cp(est.columna, est.fila)
        cuerpo = pygame.Rect(px + 3, py + 3, TAMANO_CELDA - 6, TAMANO_CELDA - 6)

        if isinstance(est, Despensa):
            pygame.draw.rect(surf, (108, 108, 128), cuerpo, border_radius=8)
            pygame.draw.rect(surf, (158, 158, 180), cuerpo, 2, border_radius=8)
            dibujar_icono_ingrediente(surf, est.ingrediente_nombre, "", px + TAMANO_CELDA // 2, py + 26, 14)
            etq = self.mini.render(est.ingrediente_nombre, True, COLOR_TEXTO)
            surf.blit(etq, (px + (TAMANO_CELDA - etq.get_width()) // 2, py + TAMANO_CELDA - 20))
        elif isinstance(est, EstacionEntrega):
            pygame.draw.rect(surf, (58, 128, 80), cuerpo, border_radius=8)
            pygame.draw.rect(surf, (140, 220, 140), cuerpo, 2, border_radius=8)
            etq = self.mini.render("Entrega", True, COLOR_TEXTO)
            surf.blit(etq, (px + (TAMANO_CELDA - etq.get_width()) // 2, py + 6))
            pygame.draw.ellipse(surf, (235, 238, 238), (px + 12, py + 30, TAMANO_CELDA - 24, 22))
            for i, ing in enumerate(est.platos[0].ingredientes):
                ix = px + 22 + (i % 3) * 12
                iy = py + 40 + (i // 3) * 8
                dibujar_icono_ingrediente(surf, ing.nombre, ing.estado, ix, iy, 6)
        elif isinstance(est, Basurero):
            pygame.draw.rect(surf, (62, 62, 66), cuerpo, border_radius=8)
            pygame.draw.rect(surf, (128, 128, 134), cuerpo, 2, border_radius=8)
            etq = self.mini.render("Basura", True, COLOR_TEXTO)
            surf.blit(etq, (px + (TAMANO_CELDA - etq.get_width()) // 2, py + 6))
            pygame.draw.polygon(surf, (140, 140, 146), [
                (px + 20, py + 30), (px + TAMANO_CELDA - 20, py + 30),
                (px + TAMANO_CELDA - 24, py + TAMANO_CELDA - 14), (px + 24, py + TAMANO_CELDA - 14),
            ], 2)
        elif isinstance(est, Mesa):
            pygame.draw.rect(surf, (122, 96, 68), cuerpo, border_radius=6)
            pygame.draw.rect(surf, (162, 132, 96), cuerpo, 2, border_radius=6)
            if est.ingrediente is not None:
                dibujar_icono_ingrediente(surf, est.ingrediente.nombre, est.ingrediente.estado,
                                          px + TAMANO_CELDA // 2, py + TAMANO_CELDA // 2, 12)
        elif isinstance(est, EstacionTrabajo):
            base = (150, 118, 84) if est.paso == "picar" else (96, 100, 112)
            borde = (206, 168, 116) if est.paso == "picar" else (150, 156, 172)
            pygame.draw.rect(surf, base, cuerpo, border_radius=8)
            pygame.draw.rect(surf, borde, cuerpo, 2, border_radius=8)
            etq = self.mini.render(est.nombre.replace("Tabla de picar", "Tabla"), True, COLOR_TEXTO)
            surf.blit(etq, (px + (TAMANO_CELDA - etq.get_width()) // 2, py + 5))
            cx, cy = px + TAMANO_CELDA // 2, py + TAMANO_CELDA // 2 + 4
            if est.ingrediente is not None:
                dibujar_icono_ingrediente(surf, est.ingrediente.nombre, est.ingrediente.estado, cx, cy, 12)
                if est.ingrediente.esta_quemado():
                    self._anillo(surf, cx, cy, 19, 1.0, COLOR_ROJO)
                elif not est.terminado:
                    self._anillo(surf, cx, cy, 19, est.progreso, (110, 210, 120))
                elif est.puede_quemar:
                    ratio = 1.0 - min(1.0, est.cooldown_quemado / est.tiempo_quemado)
                    self._anillo(surf, cx, cy, 19, ratio, COLOR_ROJO)
                else:
                    self._anillo(surf, cx, cy, 19, 1.0, (110, 210, 120))
            else:
                etp = self.mini.render(f"[{est.paso}]", True, (235, 235, 240))
                surf.blit(etp, (px + (TAMANO_CELDA - etp.get_width()) // 2, py + TAMANO_CELDA - 20))

        if resaltar:
            halo = pygame.Rect(px + 1, py + 1, TAMANO_CELDA - 2, TAMANO_CELDA - 2)
            pygame.draw.rect(surf, pal["acento"], halo, 3, border_radius=10)

    def _dibujar_chef(self, surf, chef, activo, pal):
        vx, vy = self.chef_vis.get(id(chef), self._cp(chef.columna, chef.fila))
        px, py = int(vx), int(vy)
        m = 7
        cuerpo = pygame.Rect(px + m, py + m, TAMANO_CELDA - 2 * m, TAMANO_CELDA - 2 * m)
        if activo:
            pygame.draw.rect(surf, pal["acento"], (px + m - 3, py + m - 3, cuerpo.width + 6, cuerpo.height + 6), border_radius=12)
        pygame.draw.rect(surf, chef.color, cuerpo, border_radius=10)

        gx, gy = px + TAMANO_CELDA // 2, py + m + 4
        pygame.draw.ellipse(surf, (245, 245, 248), (gx - 13, gy - 8, 26, 14))
        pygame.draw.rect(surf, (235, 235, 240), (gx - 11, gy, 22, 7))

        cx, cy = px + TAMANO_CELDA // 2, py + TAMANO_CELDA // 2 + 6
        L = 11
        if chef.direccion == "arriba":
            pts = [(cx, cy - L), (cx - 7, cy), (cx + 7, cy)]
        elif chef.direccion == "abajo":
            pts = [(cx, cy + L), (cx - 7, cy), (cx + 7, cy)]
        elif chef.direccion == "izquierda":
            pts = [(cx - L, cy), (cx, cy - 7), (cx, cy + 7)]
        else:
            pts = [(cx + L, cy), (cx, cy - 7), (cx, cy + 7)]
        pygame.draw.polygon(surf, (250, 240, 210), pts)

        if chef.ingrediente_en_mano is not None:
            dibujar_icono_ingrediente(surf, chef.ingrediente_en_mano.nombre, chef.ingrediente_en_mano.estado, cx, py + 12, 9)

    # ---------- HUD ----------

    def _dibujar_hud(self, surf, juego, cocina, pal, mensaje_flash, silenciado):
        self._panel(surf, (8, 6, 548, HUD_ALTO - 12), (18, 16, 24), 170, radio=12)

        nivel_txt = self.pequena.render(f"Nivel {juego.nivel_actual + 1}/{len(juego.niveles_config)}  ·  {cocina.tematica}", True, pal["acento"])
        surf.blit(nivel_txt, (20, 10))

        score = self.grande.render(str(cocina.puntaje), True, COLOR_PUNTOS)
        surf.blit(score, (20, 30))
        minimo = self.mini.render(f"/ mín {cocina.puntaje_minimo}", True, (200, 200, 210))
        surf.blit(minimo, (24 + score.get_width(), 52))
        if cocina.combo >= 2:
            combo = self.normal.render(f"x{cocina.multiplicador_combo()}", True, COLOR_VERDE)
            surf.blit(combo, (24 + score.get_width() + minimo.get_width() + 12, 38))

        ratio = cocina.tiempo_restante / cocina.tiempo if cocina.tiempo > 0 else 0
        tlabel = self.mini.render(f"{cocina.tiempo_restante:.0f}s", True, COLOR_TEXTO)
        surf.blit(tlabel, (300, 12))
        self._barra(surf, 300, 32, 240, 12, ratio, self._color_tiempo(ratio))

        ctrl = self.mini.render("WASD mover · TAB cambiar · SPACE acción · P pausa · M sonido", True, (210, 210, 220))
        surf.blit(ctrl, (300, 54))
        if silenciado:
            surf.blit(self.mini.render("(silencio)", True, (200, 160, 160)), (300, 74))
        if mensaje_flash:
            fl = self.pequena.render(mensaje_flash, True, COLOR_VERDE)
            surf.blit(fl, (300 + (90 if silenciado else 0), 74))

    def _dibujar_panel(self, surf, cocina):
        x0 = ANCHO - 460
        ancho_t = 148
        for i, receta in enumerate(cocina.recetas_activas[:cocina.max_recetas_activas]):
            tx = x0 + i * 152
            self._dibujar_ticket(surf, tx, 6, ancho_t, HUD_ALTO - 12, receta)

    def _dibujar_ticket(self, surf, x, y, w, h, receta):
        pygame.draw.rect(surf, COLOR_PERGAMINO, (x, y, w, h), border_radius=10)
        en_desc = receta.en_descuento()
        color_strip = COLOR_ROJO if en_desc else (216, 102, 47)
        pygame.draw.rect(surf, color_strip, (x, y, w, 12), border_top_left_radius=10, border_top_right_radius=10)

        items = receta.lista_ingredientes
        sep = min(34, (w - 50) // max(1, len(items)))
        ix = x + 24
        for nombre, estado in items:
            dibujar_icono_ingrediente(surf, nombre, estado, ix, y + 42, 12)
            ix += sep

        ring_color = COLOR_ROJO if en_desc else (60, 150, 90)
        self._anillo(surf, x + w - 24, y + 36, 14, receta.ratio_tiempo(), ring_color, 4, fondo=(205, 191, 160))
        num = self.mini.render(f"{receta.puntos_actuales}", True, (90, 50, 16))
        surf.blit(num, (x + w - 24 - num.get_width() // 2, y + 28))

        pts = self.pequena.render(f"+{receta.puntos_actuales}", True, (59, 109, 17))
        surf.blit(pts, (x + w - pts.get_width() - 10, y + h - 26))

    # ---------- menú y overlays ----------

    def _dibujar_menu(self, surf, juego, silenciado):
        titulo = self.titulo.render("Crazy Snack Rush TEC", True, (245, 205, 95))
        surf.blit(titulo, ((ANCHO - titulo.get_width()) // 2, 70))
        sub = self.normal.render("Proyecto 2 — Intro a la Programación", True, COLOR_TEXTO)
        surf.blit(sub, ((ANCHO - sub.get_width()) // 2, 142))

        pw, ph = 460, 210
        px, py = (ANCHO - pw) // 2, 196
        self._panel(surf, (px, py, pw, ph), (24, 22, 32), 220, borde=(245, 205, 95), radio=14)
        tit = self.normal.render("Controles", True, (245, 205, 95))
        surf.blit(tit, (px + 22, py + 12))
        controles = [
            ("WASD", "mover al chef activo"),
            ("TAB", "cambiar de chef"),
            ("SPACE", "recoger / procesar / entregar"),
            ("P / M", "pausa / silenciar"),
            ("R / ESC", "repetir nivel / salir"),
        ]
        for i, (tecla, descr) in enumerate(controles):
            yy = py + 50 + i * 30
            surf.blit(self.pequena.render(tecla, True, COLOR_PUNTOS), (px + 30, yy))
            surf.blit(self.pequena.render(descr, True, COLOR_TEXTO), (px + 170, yy))

        dif = self.normal.render(f"Dificultad: {NOMBRE_DIFICULTAD[juego.dificultad]}   (D para cambiar)", True, (245, 205, 95))
        surf.blit(dif, ((ANCHO - dif.get_width()) // 2, 430))
        rec = self.normal.render(f"Récord: {juego.record}", True, COLOR_PUNTOS)
        surf.blit(rec, ((ANCHO - rec.get_width()) // 2, 466))

        if int(self.t * 2) % 2 == 0:
            prompt = self.normal.render("Presiona ESPACIO para empezar", True, COLOR_VERDE)
            surf.blit(prompt, ((ANCHO - prompt.get_width()) // 2, 560))
        pie = self.mini.render(("Sonido silenciado (M)" if silenciado else "M para silenciar  ·  ESC para salir"), True, (210, 210, 220))
        surf.blit(pie, ((ANCHO - pie.get_width()) // 2, 700))

    def _dibujar_overlay_transicion(self, pantalla, juego):
        velo = pygame.Surface((ANCHO, ALTO), pygame.SRCALPHA)
        velo.fill((0, 0, 0, 205))
        pantalla.blit(velo, (0, 0))
        if juego.estado == "nivel_completado":
            color, titulo = COLOR_VERDE, "¡Nivel completado!"
            info1 = f"Nivel {juego.nivel_actual + 1} de {len(juego.niveles_config)}"
            info2 = f"Puntaje: {juego.cocina.puntaje}  (mínimo: {juego.cocina.puntaje_minimo})"
            hint = "Presiona ESPACIO para continuar"
        elif juego.estado == "nivel_fallido":
            color, titulo = COLOR_ROJO, "No alcanzaste el mínimo"
            info1 = f"Nivel {juego.nivel_actual + 1}"
            info2 = f"Puntaje: {juego.cocina.puntaje}  (mínimo: {juego.cocina.puntaje_minimo})"
            hint = "Presiona R para repetir  /  ESC para salir"
        else:
            color, titulo = COLOR_VERDE, "¡Ganaste el juego!"
            info1 = f"Completaste los {len(juego.niveles_config)} niveles"
            info2 = f"Puntaje total: {juego.puntaje_total}   ·   Récord: {juego.record}"
            hint = "ESPACIO para volver al menú  /  ESC para salir"
        y = ALTO // 2 - 110
        for img, dy in (
            (self.titulo.render(titulo, True, color), 0),
            (self.normal.render(info1, True, COLOR_TEXTO), 80),
            (self.normal.render(info2, True, COLOR_TEXTO), 116),
            (self.pequena.render(hint, True, (245, 205, 95)), 176),
        ):
            pantalla.blit(img, ((ANCHO - img.get_width()) // 2, y + dy))

    def _dibujar_overlay_pausa(self, pantalla):
        velo = pygame.Surface((ANCHO, ALTO), pygame.SRCALPHA)
        velo.fill((0, 0, 0, 190))
        pantalla.blit(velo, (0, 0))
        t = self.titulo.render("Pausa", True, (245, 205, 95))
        pantalla.blit(t, ((ANCHO - t.get_width()) // 2, ALTO // 2 - 50))
        h = self.pequena.render("Presiona P para continuar", True, COLOR_TEXTO)
        pantalla.blit(h, ((ANCHO - h.get_width()) // 2, ALTO // 2 + 20))
