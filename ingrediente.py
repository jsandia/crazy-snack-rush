# Traduce el "paso" que hace una estación al "estado" visible del ingrediente.
# Ejemplo: si lo picas, su estado pasa a "picado"; si lo fríes, a "frito".
PASO_A_ESTADO = {
    "picar": "picado",       # en la tabla de picar
    "freír": "frito",        # en la freidora
    "plancha": "a la plancha",  # en el sartén (carne, huevo)
}


class Ingrediente:
    """Ingrediente base. Los pasos de preparación son un DATO (lista), no clases.

    Esta clase y sus hijas (VegetalesYFrutas, PanesYBases, Proteina) cumplen el
    requisito de herencia del proyecto. Los pasos requeridos los pasa la Despensa
    al crear el ingrediente.
    """

    def __init__(self, nombre, pasos_requeridos=None):
        self.nombre = nombre
        # Copiamos la lista para que cada ingrediente tenga la suya propia.
        self.pasos_requeridos = list(pasos_requeridos) if pasos_requeridos else []
        self.paso_actual = 0   # cuántos pasos lleva completados
        # Si necesita pasos, empieza "crudo"; si no (ej. el pan), su estado es "".
        self.estado = "crudo" if self.pasos_requeridos else ""

    def avanzar_paso(self, paso):
        """Avanza si el paso recibido coincide con el siguiente paso requerido.

        Devuelve True si avanzó, False si no era el correcto o si ya estaba listo.
        Un ingrediente quemado ya no avanza.
        """
        if self.esta_quemado():
            return False
        if self.paso_actual >= len(self.pasos_requeridos):
            return False   # ya no le faltan pasos
        if self.pasos_requeridos[self.paso_actual] != paso:
            return False   # le tocaba otro paso
        self.paso_actual += 1
        self.estado = PASO_A_ESTADO.get(paso, self.estado)
        return True

    def esta_listo(self):
        """True cuando ya completó todos sus pasos requeridos."""
        return self.paso_actual >= len(self.pasos_requeridos)

    def quemar(self):
        """Arruina el ingrediente: se dejó demasiado tiempo cocinándose.

        Un ingrediente quemado tiene estado 'quemado' y ya no sirve para ninguna
        receta (hay que botarlo en el basurero). Es parte del requerimiento extra
        de cocción con tiempo.
        """
        self.estado = "quemado"

    def esta_quemado(self):
        """True si el ingrediente se quemó."""
        return self.estado == "quemado"

    def descripcion(self):
        """Texto corto para el HUD: 'tomate (picado)' o 'pan' si no tiene estado."""
        if not self.estado:
            return self.nombre
        return f"{self.nombre} ({self.estado})"


class VegetalesYFrutas(Ingrediente):
    # Hija sin cambios: hereda todo el comportamiento de Ingrediente.
    pass


class PanesYBases(Ingrediente):
    # Hija sin cambios: normalmente se entrega sin pasos (estado "").
    pass


class Proteina(Ingrediente):
    """Proteína (pollo, carne). Guarda además si ya fue cocinada."""

    def __init__(self, nombre, pasos_requeridos=None):
        super().__init__(nombre, pasos_requeridos)
        # Bandera específica de las proteínas (aparece en el UML). Queda en True
        # cuando se completa un paso de cocción (freír o a la plancha).
        self.cocinada = False

    def avanzar_paso(self, paso):
        # Primero dejamos que la clase madre haga el avance normal...
        avanzo = super().avanzar_paso(paso)
        # ...y si el paso fue de cocción, marcamos la proteína como cocinada.
        if avanzo and paso in ("freír", "plancha"):
            self.cocinada = True
        return avanzo
