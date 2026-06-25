class Chef:
    """Un cocinero controlable por el jugador.

    La posición se mide en coordenadas de la grilla (columna, fila),
    no en píxeles. El renderizado convierte celdas a píxeles.

    El ingrediente que sostiene se maneja a través de los métodos
    mano_libre()/tomar()/soltar(), NO tocando el atributo desde fuera. Así
    las estaciones no necesitan conocer cómo guarda el chef su ingrediente
    (mejor encapsulamiento y menor acoplamiento).
    """

    # Cada dirección se traduce a un desplazamiento (dx, dy) en la grilla.
    # Ejemplo: "arriba" resta 1 a la fila; "derecha" suma 1 a la columna.
    DIRECCIONES = {
        "arriba": (0, -1),
        "abajo": (0, 1),
        "izquierda": (-1, 0),
        "derecha": (1, 0),
    }

    def __init__(self, nombre, columna, fila, color):
        self.nombre = nombre
        self.columna = columna
        self.fila = fila
        self.direccion = "abajo"          # hacia dónde mira al inicio
        self.ingrediente_en_mano = None   # None = mano vacía
        self.color = color                # color del cuerpo al dibujarlo

    # ----- Manejo del ingrediente en mano (encapsulamiento) -----

    def mano_libre(self):
        """Devuelve True si el chef NO está sosteniendo ningún ingrediente."""
        return self.ingrediente_en_mano is None

    def tomar(self, ingrediente):
        """Pone un ingrediente en la mano del chef.

        Quien llama es responsable de comprobar antes que la mano esté libre
        (con mano_libre()); este método simplemente guarda el ingrediente.
        """
        self.ingrediente_en_mano = ingrediente

    def soltar(self):
        """Quita el ingrediente de la mano y lo devuelve.

        Devuelve el ingrediente que tenía (para entregarlo a un plato, por
        ejemplo) o None si la mano ya estaba vacía.
        """
        ingrediente = self.ingrediente_en_mano
        self.ingrediente_en_mano = None
        return ingrediente

    # ----- Movimiento e interacción -----

    def mover(self, direccion, columnas_max, filas_max, es_celda_libre):
        """Intenta mover una celda en la dirección dada.

        Siempre actualiza la dirección. Solo cambia la posición si la nueva
        celda está dentro de la grilla y es_celda_libre(col, fila) devuelve True.
        Devuelve True si se movió, False si no.

        Nota de diseño: recibimos 'es_celda_libre' como parámetro (una función)
        en vez de pedirle la cocina directamente. Así el Chef no depende de la
        clase Cocina: solo sabe "preguntar si una celda está libre".
        """
        if direccion not in Chef.DIRECCIONES:
            return False
        self.direccion = direccion
        dx, dy = Chef.DIRECCIONES[direccion]
        nueva_columna = self.columna + dx
        nueva_fila = self.fila + dy
        # ¿La celda destino está dentro de los límites de la grilla?
        if not (0 <= nueva_columna < columnas_max and 0 <= nueva_fila < filas_max):
            return False
        # ¿Está ocupada por una estación u otro chef?
        if not es_celda_libre(nueva_columna, nueva_fila):
            return False
        self.columna = nueva_columna
        self.fila = nueva_fila
        return True

    def celda_al_frente(self):
        """Devuelve la celda (col, fila) hacia donde mira el chef."""
        dx, dy = Chef.DIRECCIONES[self.direccion]
        return self.columna + dx, self.fila + dy

    def interactuar(self, estacion):
        """Delega en la estación. La lógica vive en la estación (polimorfismo).

        Devuelve lo que devuelva la estación (True/False) o None si no hay
        ninguna estación al frente.
        """
        if estacion is not None:
            return estacion.interactuar(self)
        return None
