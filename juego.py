from cocina import Cocina
from almacenamiento import cargar_record, guardar_record

# Factores de dificultad (requerimiento extra): (factor_tiempo, factor_minimo).
# Fácil da más tiempo y pide menos puntaje; Difícil al revés.
DIFICULTADES = {
    "facil":   (1.3, 0.7),
    "normal":  (1.0, 1.0),
    "dificil": (0.8, 1.2),
}
ORDEN_DIFICULTAD = ["facil", "normal", "dificil"]


class Juego:
    """Controla el progreso a través de los niveles (la "máquina de estados").

    Estados posibles:
      - "menu":              pantalla inicial; espera ESPACIO para empezar.
      - "jugando":           hay una cocina activa que corre normalmente.
      - "nivel_completado":  el nivel terminó y se alcanzó el mínimo; ESPACIO sigue.
      - "nivel_fallido":     el nivel terminó sin alcanzar el mínimo; R repite.
      - "ganaste":           se completaron todos los niveles.
    """

    def __init__(self, niveles_config):
        self.niveles_config = niveles_config   # lista de dicts (uno por nivel)
        self.nivel_actual = 0                  # índice del nivel en curso
        self.estado = "menu"                   # estado inicial
        self.cocina = None                     # se crea al iniciar un nivel
        self.puntaje_total = 0                 # suma de puntajes de niveles superados
        self.dificultad = "normal"             # fácil / normal / difícil (extra)
        self.record = cargar_record()          # récord histórico leído del archivo (extra)

    def _config_nivel(self, indice):
        """Devuelve la config de un nivel con los factores de dificultad aplicados."""
        base = dict(self.niveles_config[indice])   # copia, para no alterar el original
        factor_tiempo, factor_minimo = DIFICULTADES[self.dificultad]
        base["tiempo"] = round(base["tiempo"] * factor_tiempo)
        base["puntaje_minimo"] = max(1, round(base["puntaje_minimo"] * factor_minimo))
        return base

    def cambiar_dificultad(self):
        """Rota fácil → normal → difícil → fácil (se usa en el menú)."""
        i = ORDEN_DIFICULTAD.index(self.dificultad)
        self.dificultad = ORDEN_DIFICULTAD[(i + 1) % len(ORDEN_DIFICULTAD)]

    def iniciar(self):
        """Empieza una partida nueva desde el primer nivel (desde el menú)."""
        self.nivel_actual = 0
        self.puntaje_total = 0
        self.cocina = Cocina(**self._config_nivel(0))
        self.estado = "jugando"

    def terminar_nivel(self):
        """Llamar cuando cocina.verificar_fin_nivel() devuelve True.

        Decide si el jugador pasa, gana o falla, y actualiza el récord en disco.
        """
        if self.cocina.puntaje >= self.cocina.puntaje_minimo:
            self.puntaje_total += self.cocina.puntaje
            if self.nivel_actual >= len(self.niveles_config) - 1:
                self.estado = "ganaste"          # era el último nivel
            else:
                self.estado = "nivel_completado"  # quedan niveles
        else:
            self.estado = "nivel_fallido"
        self._actualizar_record()

    def _actualizar_record(self):
        """Guarda el récord si el puntaje total supera al guardado (manejo de archivos)."""
        if guardar_record(self.puntaje_total):
            self.record = self.puntaje_total

    def siguiente_nivel(self):
        """Avanza al siguiente nivel (solo si el actual se completó)."""
        if self.estado != "nivel_completado":
            return
        self.nivel_actual += 1
        self.cocina = Cocina(**self._config_nivel(self.nivel_actual))
        self.estado = "jugando"

    def repetir_nivel(self):
        """Vuelve a empezar el nivel actual (solo si se falló)."""
        if self.estado != "nivel_fallido":
            return
        self.cocina = Cocina(**self._config_nivel(self.nivel_actual))
        self.estado = "jugando"

    def volver_a_menu(self):
        """Regresa al menú principal y reinicia el progreso (no el récord)."""
        self.estado = "menu"
        self.cocina = None
        self.nivel_actual = 0
        self.puntaje_total = 0

    def verificar_fin_juego(self):
        """True si el jugador ya ganó (completó los niveles)."""
        return self.estado == "ganaste"
