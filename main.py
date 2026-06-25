import sys
import pygame

from config import ANCHO, ALTO, TITULO, FPS
from juego import Juego
from cocina import NIVELES
from render import Render
import audio

# Traduce cada tipo de evento del modelo al nombre de su efecto de sonido.
SFX = {
    "recoger": "recoger",
    "soltar": "soltar",
    "listo": "listo",
    "quemado": "quemado",
    "entrega": "entrega",
    "vencida": "vencida",
}


def main():
    pygame.init()
    pantalla = pygame.display.set_mode((ANCHO, ALTO))
    pygame.display.set_caption(TITULO)
    clock = pygame.time.Clock()

    audio.init()
    render = Render()
    juego = Juego(NIVELES)

    dt = 0.0
    mensaje_flash = ""
    mensaje_flash_tiempo = 0.0
    pausado = False

    # Movimiento mantenido: revisa WASD cada cuadro, con un cooldown entre celdas.
    # Más bajo = chefs más rápidos.
    INTERVALO_MOVIMIENTO = 0.12
    cooldown_movimiento = 0.0

    corriendo = True
    while corriendo:
        # ---------- 1) Eventos (teclas) ----------
        for evento in pygame.event.get():
            if evento.type == pygame.QUIT:
                corriendo = False
                continue
            if evento.type != pygame.KEYDOWN:
                continue
            if evento.key == pygame.K_ESCAPE:
                corriendo = False
                continue
            if evento.key == pygame.K_m:          # silenciar/activar sonido en cualquier estado
                audio.alternar_silencio()
                continue

            if juego.estado == "menu":
                if evento.key == pygame.K_SPACE:
                    juego.iniciar()
                    pausado = False
                elif evento.key == pygame.K_d:
                    juego.cambiar_dificultad()
            elif juego.estado == "jugando":
                if evento.key == pygame.K_p:
                    pausado = not pausado
                elif not pausado:
                    if evento.key == pygame.K_TAB:
                        juego.cocina.cambiar_chef_activo()
                    elif evento.key == pygame.K_SPACE:
                        juego.cocina.interactuar_chef_activo()   # los eventos manejan sonido/efectos
            elif juego.estado == "nivel_completado":
                if evento.key == pygame.K_SPACE:
                    juego.siguiente_nivel()
                    mensaje_flash, mensaje_flash_tiempo = "", 0.0
            elif juego.estado == "nivel_fallido":
                if evento.key == pygame.K_r:
                    juego.repetir_nivel()
                    mensaje_flash, mensaje_flash_tiempo = "", 0.0
            elif juego.estado == "ganaste":
                if evento.key == pygame.K_SPACE:
                    juego.volver_a_menu()

        # ---------- 2) Actualizar ----------
        if juego.estado == "jugando" and not pausado:
            render.sincronizar(juego.cocina)

            cooldown_movimiento -= dt
            if cooldown_movimiento <= 0:
                teclas = pygame.key.get_pressed()
                direccion = None
                if teclas[pygame.K_w]:
                    direccion = "arriba"
                elif teclas[pygame.K_s]:
                    direccion = "abajo"
                elif teclas[pygame.K_a]:
                    direccion = "izquierda"
                elif teclas[pygame.K_d]:
                    direccion = "derecha"
                if direccion is not None:
                    cocina = juego.cocina
                    cocina.chef_activo().mover(direccion, cocina.columnas, cocina.filas, cocina.es_celda_libre)
                    cooldown_movimiento = INTERVALO_MOVIMIENTO

            juego.cocina.actualizar(dt)

            # Drenar los eventos del modelo: sonido + efectos visuales.
            for ev in juego.cocina.eventos:
                audio.reproducir(SFX.get(ev[0]))
                if ev[0] == "entrega":
                    mensaje_flash, mensaje_flash_tiempo = f"¡Entregado! +{ev[1]}", 2.0
                    if ev[2] >= 2:
                        audio.reproducir("combo")
                render.evento(juego.cocina, ev)
            juego.cocina.eventos.clear()

            if juego.cocina.verificar_fin_nivel():
                juego.terminar_nivel()
                audio.reproducir("nivel" if juego.estado != "nivel_fallido" else "fallo")

        if juego.estado != "jugando":
            pausado = False
        if mensaje_flash_tiempo > 0:
            mensaje_flash_tiempo -= dt
            if mensaje_flash_tiempo <= 0:
                mensaje_flash = ""

        render.actualizar(dt, juego)

        # ---------- 3) Dibujar ----------
        render.dibujar(pantalla, juego, mensaje_flash, pausado, audio.esta_silenciado())
        pygame.display.flip()

        # ---------- 4) Esperar el siguiente cuadro y medir dt ----------
        dt = clock.tick(FPS) / 1000.0

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()
