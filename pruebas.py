"""Pruebas rápidas de la lógica del juego (NO abre la ventana de Pygame).

Cómo ejecutarlas:
    python3 pruebas.py

No usamos ningún framework: cada prueba es una función con 'assert'. Si una
condición es falsa, Python detiene el programa e indica la línea. Si todas
pasan, al final se imprime "TODO OK".

Cubren las reglas del enunciado (pasos, comparación, penalización por mitades,
piso de 0) y los requerimientos extra (combos, cocción con tiempo/quemado y
récord en archivo).
"""

import os

from ingrediente import VegetalesYFrutas, PanesYBases, Proteina
from plato import Plato
from receta import Receta
from chef import Chef
from estacion import Despensa, Basurero, EstacionEntrega, TablaDePicar, Sarten, Freidora
from cocina import Cocina, NIVELES
import almacenamiento


def prueba_pasos_de_preparacion():
    """Un ingrediente solo avanza con el paso correcto y en orden."""
    tomate = VegetalesYFrutas("tomate", ["picar"])
    assert tomate.estado == "crudo"
    assert tomate.avanzar_paso("freír") is False    # paso equivocado: no avanza
    assert tomate.estado == "crudo"
    assert tomate.avanzar_paso("picar") is True      # paso correcto: avanza
    assert tomate.estado == "picado"
    assert tomate.esta_listo() is True


def prueba_comparar_receta_sin_importar_orden():
    """El plato coincide con la receta aunque los ingredientes vayan en otro orden."""
    receta = Receta([("pan", ""), ("tomate", "picado")], puntos_receta=8)
    plato = Plato()
    tomate = VegetalesYFrutas("tomate", ["picar"])
    tomate.avanzar_paso("picar")          # lo dejamos "picado"
    pan = PanesYBases("pan", [])
    plato.agregar(tomate)
    plato.agregar(pan)
    assert receta.comparar_receta(plato) is True
    # Si falta un ingrediente, ya no coincide.
    plato.vaciar()
    plato.agregar(pan)
    assert receta.comparar_receta(plato) is False


def prueba_penalizacion_por_receta_vencida():
    """Al vencerse (puntos a 0 por mitades), se resta el valor ORIGINAL al jugador."""
    cocina = Cocina(**NIVELES[0])
    cocina.puntaje = 10
    # Pedido con poco tiempo y mitades rápidas para que llegue a 0 en la prueba.
    cocina.recetas_activas = [Receta([("pan", "")], puntos_receta=8, max_time_receta=1, intervalo_mitad=1.0)]
    for _ in range(40):                   # 20 s simulados: vence y baja 8->4->2->1->0
        cocina.actualizar(0.5)
    assert cocina.puntaje == 2, f"esperaba 2, obtuve {cocina.puntaje}"  # 10 - 8


def prueba_el_puntaje_nunca_baja_de_cero():
    """La penalización no puede dejar el puntaje en negativo (mínimo del jugador = 0)."""
    cocina = Cocina(**NIVELES[0])
    cocina.puntaje = 5
    cocina.recetas_activas = [Receta([("pan", "")], puntos_receta=8, max_time_receta=1, intervalo_mitad=1.0)]
    for _ in range(40):
        cocina.actualizar(0.5)
    assert cocina.puntaje == 0, f"esperaba 0, obtuve {cocina.puntaje}"


def prueba_entrega_suma_puntos_y_libera_pedido():
    """Entregar un plato correcto suma puntos (combo x1) y elimina ese pedido."""
    cocina = Cocina(**NIVELES[0])
    cocina.puntaje = 0
    pedido = Receta([("pan", "")], puntos_receta=8, max_time_receta=45)
    cocina.recetas_activas = [pedido]
    entrega = cocina.primera_estacion(EstacionEntrega)
    entrega.platos[0].agregar(PanesYBases("pan", []))
    entregada = cocina.intentar_entregar()
    assert entregada is pedido
    assert cocina.combo == 1
    assert cocina.puntaje == 8            # 8 x1
    assert pedido not in cocina.recetas_activas


def prueba_combo_multiplica_puntos():
    """Entregas seguidas suben el multiplicador (la 2ª vale x2)."""
    cocina = Cocina(**NIVELES[0])
    cocina.puntaje = 0
    cocina.recetas_activas = [Receta([("pan", "")], 8, 45), Receta([("pan", "")], 8, 45)]
    entrega = cocina.primera_estacion(EstacionEntrega)
    entrega.platos[0].agregar(PanesYBases("pan", []))
    cocina.intentar_entregar()            # combo 1 -> x1 -> +8
    assert cocina.combo == 1 and cocina.puntaje == 8
    entrega.platos[0].agregar(PanesYBases("pan", []))
    cocina.intentar_entregar()            # combo 2 -> x2 -> +16
    assert cocina.combo == 2, cocina.combo
    assert cocina.puntaje == 8 + 16, cocina.puntaje


def prueba_cocina_con_tiempo_y_aceptados():
    """La estación valida el ingrediente y lo procesa con el tiempo."""
    chef = Chef("Chef 1", 4, 4, (0, 0, 0))
    tabla = TablaDePicar(4, 0)
    sarten = Sarten(8, 0)
    carne = Proteina("carne", ["plancha"])
    chef.tomar(carne)
    # La tabla NO acepta carne: la rechaza y el chef la conserva.
    assert tabla.interactuar(chef) is False
    assert chef.ingrediente_en_mano is carne
    # El sartén SÍ acepta carne: el chef la deja y su mano queda libre.
    assert sarten.interactuar(chef) is True
    assert chef.mano_libre() is True
    assert sarten.ingrediente is carne
    # Avanzamos el tiempo de cocción (2.5 s de proceso).
    for _ in range(10):
        sarten.actualizar(0.5)
    assert sarten.terminado is True
    assert carne.estado == "a la plancha"
    # El chef la recoge.
    assert sarten.interactuar(chef) is True
    assert chef.ingrediente_en_mano is carne
    assert sarten.ingrediente is None


def prueba_se_quema_si_se_deja_de_mas():
    """En una estación de cocción, el ingrediente se quema si se deja demasiado."""
    chef = Chef("Chef 1", 4, 4, (0, 0, 0))
    freidora = Freidora(12, 0)
    pollo = Proteina("pollo", ["freír"])
    chef.tomar(pollo)
    freidora.interactuar(chef)            # deja el pollo a freír
    for _ in range(40):                   # 20 s: cocina y luego se quema
        freidora.actualizar(0.5)
    assert pollo.esta_quemado() is True
    assert pollo.estado == "quemado"


def prueba_chef_toma_y_bota_ingrediente():
    """La despensa entrega un ingrediente y el basurero lo descarta."""
    chef = Chef("Chef 1", 4, 4, (0, 0, 0))
    despensa = Despensa(2, 9, "tomate", VegetalesYFrutas, ["picar"])
    assert chef.mano_libre() is True
    despensa.interactuar(chef)            # recoge un tomate
    assert chef.mano_libre() is False
    despensa.interactuar(chef)            # con la mano ocupada no recoge otro
    assert chef.ingrediente_en_mano.nombre == "tomate"
    Basurero(12, 9).interactuar(chef)     # bota lo que tenía
    assert chef.mano_libre() is True


def prueba_record_persistente():
    """El récord se guarda y se lee de un archivo (manejo de archivos)."""
    # Limpiamos cualquier récord previo para que la prueba sea reproducible.
    if os.path.exists(almacenamiento.RUTA_RECORD):
        os.remove(almacenamiento.RUTA_RECORD)
    assert almacenamiento.cargar_record() == 0          # sin archivo -> 0
    assert almacenamiento.guardar_record(50) is True    # nuevo récord
    assert almacenamiento.cargar_record() == 50
    assert almacenamiento.guardar_record(30) is False   # 30 no supera a 50
    assert almacenamiento.cargar_record() == 50
    os.remove(almacenamiento.RUTA_RECORD)               # dejamos todo limpio


def main():
    prueba_pasos_de_preparacion()
    prueba_comparar_receta_sin_importar_orden()
    prueba_penalizacion_por_receta_vencida()
    prueba_el_puntaje_nunca_baja_de_cero()
    prueba_entrega_suma_puntos_y_libera_pedido()
    prueba_combo_multiplica_puntos()
    prueba_cocina_con_tiempo_y_aceptados()
    prueba_se_quema_si_se_deja_de_mas()
    prueba_chef_toma_y_bota_ingrediente()
    prueba_record_persistente()
    print("TODO OK: las 10 pruebas pasaron.")


if __name__ == "__main__":
    main()
