import random

from chef import Chef
from estacion import (
    Despensa, EstacionTrabajo, TablaDePicar, Sarten, Freidora,
    EstacionEntrega, Basurero, Mesa,
)
from ingrediente import VegetalesYFrutas, PanesYBases, Proteina
from receta import Receta

COLOR_CHEF_1 = (220, 100, 80)
COLOR_CHEF_2 = (80, 160, 220)

# --- Sistema de combos (requerimiento extra) ---
COMBO_VENTANA = 8.0   # segundos para encadenar la próxima entrega
COMBO_MAX = 4         # multiplicador máximo de puntos (x4)

# Catálogo de ingredientes: nombre -> (clase, pasos requeridos en orden).
# La papa lleva DOS pasos (cortar y luego freír); el huevo y la carne se hacen
# "a la plancha" (en el sartén).
INGREDIENTES = {
    "tomate":  (VegetalesYFrutas, ["picar"]),
    "lechuga": (VegetalesYFrutas, ["picar"]),
    "pan":     (PanesYBases, []),
    "pollo":   (Proteina, ["freír"]),
    "carne":   (Proteina, ["plancha"]),
    "papa":    (VegetalesYFrutas, ["picar", "freír"]),
    "huevo":   (Proteina, ["plancha"]),
}


def puntos_por_ingredientes(n):
    """Puntos de una receta según su cantidad de ingredientes."""
    return n * 4


def tiempo_por_ingredientes(n):
    """Tiempo de vida de una receta según su cantidad de ingredientes (+30%)."""
    return round((20 + n * 8) * 1.3)


def crear_estacion(spec):
    """Construye una estación a partir de una tupla de la configuración del nivel.

    Formatos: ("despensa", col, fila, nombre_ingrediente) o
    ("freidora"/"sarten"/"tabla"/"entrega"/"basurero", col, fila).
    """
    tipo = spec[0]
    if tipo == "despensa":
        _, col, fila, nombre = spec
        clase, pasos = INGREDIENTES[nombre]
        return Despensa(col, fila, nombre, clase, pasos)
    fabricas = {"freidora": Freidora, "sarten": Sarten, "tabla": TablaDePicar,
                "entrega": EstacionEntrega, "basurero": Basurero}
    return fabricas[tipo](spec[1], spec[2])


class Cocina:
    """Estado de un nivel: chefs, estaciones, recetas activas, puntaje, tiempo.

    Cada nivel define su propio tamaño de mapa (columnas, filas), su lista de
    estaciones, las posiciones iniciales de los chefs y, opcionalmente, celdas
    con obstáculos que bloquean el paso.
    """

    def __init__(self, tematica, tiempo, puntaje_minimo, catalogo_recetas,
                 columnas, filas, estaciones, chefs_inicio, obstaculos=None,
                 max_recetas_activas=3, intervalo_nueva_receta=4.0):
        self.tematica = tematica
        self.columnas = columnas
        self.filas = filas
        self.obstaculos = set(tuple(o) for o in (obstaculos or []))
        self.tiempo = float(tiempo)
        self.tiempo_restante = float(tiempo)
        self.puntaje_minimo = puntaje_minimo
        self.puntaje = 0
        self.catalogo_recetas = catalogo_recetas
        self.max_recetas_activas = max_recetas_activas
        self.intervalo_nueva_receta = intervalo_nueva_receta

        # --- Combos (requerimiento extra) ---
        self.combo = 0
        self.combo_timer = 0.0
        self.ultima_ganancia = 0

        # --- Bus de eventos (lo lee la capa de dibujo/sonido) ---
        self.eventos = []
        self._prev_est = {}

        # Chefs en las posiciones iniciales que indica el nivel.
        (c1, f1), (c2, f2) = chefs_inicio
        self.chefs = [
            Chef(nombre="Chef 1", columna=c1, fila=f1, color=COLOR_CHEF_1),
            Chef(nombre="Chef 2", columna=c2, fila=f2, color=COLOR_CHEF_2),
        ]
        self.chef_activo_idx = 0

        # Estaciones construidas desde la configuración del nivel.
        self.estaciones = [crear_estacion(s) for s in estaciones]
        # Rodea el borde del mapa con mesas (mostradores) en las celdas libres.
        self._rellenar_bordes_con_mesas()

        self.recetas_activas = [self.generar_receta(), self.generar_receta()]
        self.cooldown_nueva_receta = self.intervalo_nueva_receta

    # ----- Chefs -----

    def chef_activo(self):
        return self.chefs[self.chef_activo_idx]

    def cambiar_chef_activo(self):
        self.chef_activo_idx = (self.chef_activo_idx + 1) % len(self.chefs)

    # ----- Estaciones y celdas -----

    def estacion_en(self, col, fila):
        for est in self.estaciones:
            if est.columna == col and est.fila == fila:
                return est
        return None

    def primera_estacion(self, tipo):
        for est in self.estaciones:
            if isinstance(est, tipo):
                return est
        return None

    def _rellenar_bordes_con_mesas(self):
        """Pone una Mesa en cada celda del borde que esté libre.

        El borde son la primera/última fila y la primera/última columna. No se
        pone mesa donde ya hay una estación (despensa, freidora, etc.) ni sobre
        un obstáculo. Así el perímetro queda como un anillo de mostradores y los
        chefs se mueven por el interior.
        """
        for col in range(self.columnas):
            for fila in range(self.filas):
                es_borde = (col == 0 or col == self.columnas - 1
                            or fila == 0 or fila == self.filas - 1)
                if not es_borde:
                    continue
                if (col, fila) in self.obstaculos:
                    continue
                if self.estacion_en(col, fila) is not None:
                    continue
                self.estaciones.append(Mesa(col, fila))

    def es_celda_libre(self, col, fila):
        """True si en esa celda no hay estación, obstáculo ni otro chef."""
        if (col, fila) in self.obstaculos:
            return False
        if self.estacion_en(col, fila) is not None:
            return False
        for c in self.chefs:
            if c.columna == col and c.fila == fila:
                return False
        return True

    # ----- Interacción del jugador -----

    def interactuar_chef_activo(self):
        """El chef activo interactúa con la estación que tiene justo al frente."""
        chef = self.chef_activo()
        col, fila = chef.celda_al_frente()
        estacion = self.estacion_en(col, fila)
        if estacion is None:
            return None

        tenia_algo = not chef.mano_libre()
        estacion.interactuar(chef)
        if tenia_algo and chef.mano_libre():
            self.eventos.append(("soltar",))
        elif not tenia_algo and not chef.mano_libre():
            self.eventos.append(("recoger",))

        if isinstance(estacion, EstacionEntrega):
            return self.intentar_entregar()
        if isinstance(estacion, Basurero):
            self.vaciar_plato_entrega()
        return None

    # ----- Recetas (pedidos) -----

    def generar_receta(self):
        """Crea un pedido al azar; sus puntos y tiempo dependen del nº de ingredientes."""
        ingredientes = random.choice(self.catalogo_recetas)
        n = len(ingredientes)
        return Receta(ingredientes, puntos_por_ingredientes(n), tiempo_por_ingredientes(n))

    def actualizar(self, dt):
        self.tiempo_restante = max(0.0, self.tiempo_restante - dt)

        # Estaciones de trabajo: avanzan la cocción y avisan cuando algo queda
        # listo o se quema.
        for est in self.estaciones:
            est.actualizar(dt)
            if isinstance(est, EstacionTrabajo):
                antes = self._prev_est.get(id(est), (False, False))
                listo = est.terminado
                quemado = est.ingrediente is not None and est.ingrediente.esta_quemado()
                if listo and not antes[0]:
                    self.eventos.append(("listo", est.columna, est.fila))
                if quemado and not antes[1]:
                    self.eventos.append(("quemado", est.columna, est.fila))
                self._prev_est[id(est)] = (listo, quemado)

        for r in self.recetas_activas:
            r.actualizar(dt)

        # Penalización por vencimiento (resta el valor original, rompe el combo).
        vencidas = [r for r in self.recetas_activas if r.esta_vencida()]
        for r in vencidas:
            self.puntaje = max(0, self.puntaje - r.puntos_receta)
        if vencidas:
            self.combo = 0
            self.combo_timer = 0.0
            self.eventos.append(("vencida",))
            self.recetas_activas = [r for r in self.recetas_activas if not r.esta_vencida()]

        # Ventana del combo.
        if self.combo_timer > 0:
            self.combo_timer = max(0.0, self.combo_timer - dt)
            if self.combo_timer == 0:
                self.combo = 0

        # Aparición de nuevos pedidos.
        self.cooldown_nueva_receta -= dt
        if len(self.recetas_activas) < self.max_recetas_activas and self.cooldown_nueva_receta <= 0:
            self.recetas_activas.append(self.generar_receta())
            self.cooldown_nueva_receta = self.intervalo_nueva_receta

        # Siempre al menos un pedido mientras quede tiempo.
        if not self.recetas_activas and self.tiempo_restante > 0:
            self.recetas_activas.append(self.generar_receta())
            self.cooldown_nueva_receta = self.intervalo_nueva_receta

    def verificar_fin_nivel(self):
        return self.tiempo_restante <= 0

    def multiplicador_combo(self):
        return min(max(self.combo, 1), COMBO_MAX)

    def intentar_entregar(self):
        entrega = self.primera_estacion(EstacionEntrega)
        if entrega is None:
            return None
        plato = entrega.platos[0]
        recetas_match = [r for r in self.recetas_activas if r.comparar_receta(plato)]
        if not recetas_match:
            return None
        mejor = max(recetas_match, key=lambda r: r.puntos_actuales)

        self.combo += 1
        self.combo_timer = COMBO_VENTANA
        self.ultima_ganancia = mejor.puntos_actuales * self.multiplicador_combo()
        self.puntaje += self.ultima_ganancia
        self.eventos.append(("entrega", self.ultima_ganancia, self.combo))

        plato.vaciar()
        self.recetas_activas.remove(mejor)
        self.cooldown_nueva_receta = min(self.cooldown_nueva_receta, 2.0)
        return mejor

    def vaciar_plato_entrega(self):
        entrega = self.primera_estacion(EstacionEntrega)
        if entrega is None:
            return
        for plato in entrega.platos:
            plato.vaciar()


# ============================================================================
# Configuración de los 3 niveles: nombre, tamaño de mapa, estaciones, recetas.
# Cada receta es una lista de (nombre, estado); los puntos/tiempo se calculan
# según la cantidad de ingredientes.
# ============================================================================
NIVELES = [
    {
        "tematica": "Don D Pollo",
        "columnas": 9, "filas": 6,
        "tiempo": 108,
        "puntaje_minimo": 20,
        "catalogo_recetas": [
            [("pollo", "frito")],
            [("papa", "frito")],
        ],
        "estaciones": [
            ("despensa", 1, 5, "pollo"),
            ("despensa", 3, 5, "papa"),
            ("basurero", 5, 5),
            ("entrega", 7, 5),
            ("freidora", 2, 0),
            ("freidora", 4, 0),
            ("tabla", 6, 0),
        ],
        "chefs_inicio": [(3, 2), (5, 2)],
        "obstaculos": [],
        "max_recetas_activas": 2,
        "intervalo_nueva_receta": 6.0,
    },
    {
        "tematica": "Desayunos Ricos",
        "columnas": 12, "filas": 7,
        "tiempo": 90,
        "puntaje_minimo": 40,
        "catalogo_recetas": [
            [("papa", "frito")],
            [("huevo", "a la plancha")],
            [("tomate", "picado"), ("lechuga", "picado")],
        ],
        "estaciones": [
            ("despensa", 1, 6, "papa"),
            ("despensa", 3, 6, "huevo"),
            ("despensa", 5, 6, "tomate"),
            ("despensa", 7, 6, "lechuga"),
            ("basurero", 9, 6),
            ("entrega", 10, 6),
            ("freidora", 2, 0),
            ("sarten", 5, 0),
            ("tabla", 8, 0),
        ],
        "chefs_inicio": [(4, 3), (7, 3)],
        "obstaculos": [],
        "max_recetas_activas": 3,
        "intervalo_nueva_receta": 4.5,
    },
    {
        "tematica": "Restaurante AK7",
        "columnas": 13, "filas": 9,
        "tiempo": 72,
        "puntaje_minimo": 55,
        "catalogo_recetas": [
            [("pan", ""), ("carne", "a la plancha"), ("lechuga", "picado"), ("tomate", "picado")],
            [("pan", ""), ("pollo", "frito"), ("lechuga", "picado"), ("tomate", "picado")],
            [("pan", ""), ("huevo", "a la plancha")],
            [("carne", "a la plancha"), ("papa", "frito")],
            [("pollo", "frito"), ("papa", "frito")],
        ],
        "estaciones": [
            ("despensa", 1, 8, "tomate"),
            ("despensa", 2, 8, "pan"),
            ("despensa", 4, 8, "carne"),
            ("despensa", 6, 8, "pollo"),
            ("despensa", 8, 8, "huevo"),
            ("despensa", 10, 8, "papa"),
            ("despensa", 11, 8, "lechuga"),
            ("freidora", 2, 0),
            ("sarten", 6, 0),
            ("tabla", 10, 0),
            ("entrega", 12, 4),
            ("basurero", 0, 4),
        ],
        "chefs_inicio": [(4, 6), (8, 6)],
        "obstaculos": [(5, 3), (6, 3), (5, 4), (6, 4)],
        "max_recetas_activas": 3,
        "intervalo_nueva_receta": 3.5,
    },
]
