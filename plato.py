class Plato:
    """Recipiente donde el chef va depositando ingredientes hasta formar una receta."""

    def __init__(self):
        self.ingredientes = []   # lista de objetos Ingrediente

    def agregar(self, ingrediente):
        """Añade un ingrediente al plato."""
        self.ingredientes.append(ingrediente)

    def vaciar(self):
        """Quita todos los ingredientes (al entregar o al usar el basurero)."""
        self.ingredientes = []

    def esta_vacio(self):
        """True si el plato no tiene ningún ingrediente."""
        return len(self.ingredientes) == 0
