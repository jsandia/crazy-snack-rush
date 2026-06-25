from collections import Counter


class Receta:
    """Una orden (pedido) a preparar.

    lista_ingredientes es una lista de tuplas (nombre, estado) que describe lo
    que el plato debe contener para considerarse correcto. El orden NO importa.

    Modelo de puntos (según el enunciado):
      - Mientras queda tiempo (fase "fresca"), la receta vale sus puntos
        COMPLETOS.
      - Cuando se cumple el tiempo máximo, los puntos se REDUCEN A LA MITAD cada
        cierto intervalo (intervalo_mitad), repetidamente, hasta llegar a 0.
      - Al llegar a 0, la receta se elimina y se descuenta al jugador su valor
        ORIGINAL (eso lo hace Cocina). El puntaje mínimo del jugador es 0.
    """

    def __init__(self, lista_ingredientes, puntos_receta=10, max_time_receta=45,
                 intervalo_mitad=2.0):
        self.lista_ingredientes = list(lista_ingredientes)
        self.puntos_receta = puntos_receta            # valor ORIGINAL (fijo)
        self.puntos_actuales = puntos_receta          # valor actual (baja por mitades)
        self.max_time_receta = float(max_time_receta) # tiempo "fresco" de la receta
        self.tiempo_restante = float(max_time_receta)
        self.intervalo_mitad = float(intervalo_mitad) # cada cuánto se parte a la mitad
        self.cooldown_mitad = float(intervalo_mitad)  # temporizador para la próxima mitad

    def actualizar(self, dt):
        """Avanza la receta dt segundos."""
        if self.tiempo_restante > 0:
            # Fase fresca: solo corre el cronómetro; los puntos siguen completos.
            self.tiempo_restante = max(0.0, self.tiempo_restante - dt)
        elif self.puntos_actuales > 0:
            # Fase de descuento: el tiempo se cumplió, los puntos caen a la mitad
            # cada intervalo_mitad segundos (ej. 12 -> 6 -> 3 -> 1 -> 0).
            self.cooldown_mitad -= dt
            if self.cooldown_mitad <= 0:
                self.puntos_actuales //= 2
                self.cooldown_mitad = self.intervalo_mitad

    def comparar_receta(self, plato):
        """True si el plato contiene EXACTAMENTE los ingredientes de la receta.

        Usa Counter (un conteo) sobre tuplas (nombre, estado): el orden no
        importa, pero las cantidades sí. Un ingrediente "quemado" nunca
        coincidirá, porque su estado deja de ser el que pide la receta.
        """
        contador_plato = Counter((ing.nombre, ing.estado) for ing in plato.ingredientes)
        contador_receta = Counter(self.lista_ingredientes)
        return contador_plato == contador_receta

    def esta_vencida(self):
        """True cuando la receta ya no vale puntos: debe eliminarse y penalizar."""
        return self.tiempo_restante <= 0 and self.puntos_actuales <= 0

    def en_descuento(self):
        """True si ya se cumplió el tiempo y está perdiendo puntos por mitades.

        Lo usa el HUD para pintar los puntos en rojo y avisar al jugador.
        """
        return self.tiempo_restante <= 0 and self.puntos_actuales > 0

    def ratio_tiempo(self):
        """Fracción de tiempo fresco restante (0.0 a 1.0). Para la barra del HUD."""
        if self.max_time_receta <= 0:
            return 0.0
        return max(0.0, min(1.0, self.tiempo_restante / self.max_time_receta))

    def descripcion_items(self):
        """Lista de textos legibles, p. ej. ['pan', 'tomate (picado)']. Para el HUD."""
        items = []
        for nombre, estado in self.lista_ingredientes:
            if estado:
                items.append(f"{nombre} ({estado})")
            else:
                items.append(nombre)
        return items
