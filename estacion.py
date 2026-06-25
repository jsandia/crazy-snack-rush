class Estacion:
    """Estación base. Las celdas con estación bloquean el paso del chef.

    Las subclases sobrescriben interactuar(chef) según su comportamiento:
      - Despensa: entrega un ingrediente.
      - EstacionTrabajo y sus hijas: procesan el ingrediente (con tiempo).
      - EstacionEntrega: acumula ingredientes en un plato.
      - Basurero: descarta el ingrediente en mano.

    actualizar(dt) por defecto no hace nada; solo las estaciones de trabajo lo
    sobrescriben (para avanzar la cocción). Cocina llama actualizar(dt) a TODAS
    las estaciones por igual: ese es un ejemplo de polimorfismo.
    """

    def __init__(self, nombre, columna, fila, ingredientes_aceptados=None):
        self.nombre = nombre
        self.columna = columna
        self.fila = fila
        # Lista de NOMBRES de ingredientes que esta estación puede procesar.
        # Vacía en las que no procesan (despensa, entrega, basurero).
        self.ingredientes_aceptados = ingredientes_aceptados or []

    def interactuar(self, chef):
        """Comportamiento por defecto: no hacer nada. Las hijas lo sobrescriben."""
        return False

    def actualizar(self, dt):
        """Por defecto las estaciones no cambian con el tiempo."""
        pass


class Despensa(Estacion):
    """Entrega ingredientes ilimitadamente. Solo si el chef tiene la mano vacía."""

    def __init__(self, columna, fila, ingrediente_nombre, ingrediente_clase, ingrediente_pasos=None):
        super().__init__(f"Despensa de {ingrediente_nombre}", columna, fila)
        self.ingrediente_nombre = ingrediente_nombre
        self.ingrediente_clase = ingrediente_clase        # clase a instanciar (VegetalesYFrutas, etc.)
        self.ingrediente_pasos = ingrediente_pasos or []  # pasos que requerirá el ingrediente

    def interactuar(self, chef):
        # Crea un ingrediente NUEVO cada vez (despensa ilimitada) y lo entrega
        # solo si el chef tiene la mano libre.
        if chef.mano_libre():
            nuevo = self.ingrediente_clase(self.ingrediente_nombre, self.ingrediente_pasos)
            chef.tomar(nuevo)
            return True
        return False


class EstacionTrabajo(Estacion):
    """Procesa un ingrediente con un paso específico (picar, freír, plancha).

    A diferencia de una versión instantánea, aquí la estación SOSTIENE el
    ingrediente y lo procesa durante 'tiempo_proceso' segundos (requerimiento
    extra: cocción con tiempo). El flujo es:

      1. El chef deja el ingrediente en la estación (1ª pulsación). Su mano
         queda libre y puede ir a hacer otra cosa.
      2. La estación procesa el ingrediente con el tiempo (barra de progreso).
      3. El chef vuelve y lo recoge (2ª pulsación).

    En estaciones de cocción (puede_quemar=True), si el ingrediente terminado se
    deja de más, se QUEMA y hay que botarlo.
    """

    def __init__(self, nombre, columna, fila, paso, ingredientes_aceptados,
                 tiempo_proceso=2.5, puede_quemar=False, tiempo_quemado=3.0):
        super().__init__(nombre, columna, fila, ingredientes_aceptados)
        self.paso = paso                      # el paso que esta estación sabe hacer
        self.tiempo_proceso = tiempo_proceso  # segundos que tarda en procesar
        self.puede_quemar = puede_quemar      # solo las de cocción queman
        self.tiempo_quemado = tiempo_quemado  # segundos (tras terminar) antes de quemarse

        # Estado de lo que hay sobre la estación:
        self.ingrediente = None       # ingrediente que se está procesando (o None)
        self.progreso = 0.0           # avance de la cocción, de 0.0 a 1.0
        self.terminado = False        # True cuando ya completó el paso
        self.cooldown_quemado = 0.0   # tiempo acumulado después de terminar

    def acepta(self, ingrediente):
        """True si esta estación puede procesar este ingrediente AHORA.

        Debe estar en su lista de aceptados y, además, el siguiente paso que le
        falta al ingrediente debe ser justamente el de esta estación.
        """
        if ingrediente.nombre not in self.ingredientes_aceptados:
            return False
        idx = ingrediente.paso_actual
        return (idx < len(ingrediente.pasos_requeridos)
                and ingrediente.pasos_requeridos[idx] == self.paso)

    def interactuar(self, chef):
        # Caso 1: la estación ya tiene un ingrediente -> el chef lo recoge.
        if self.ingrediente is not None:
            if chef.mano_libre():
                chef.tomar(self.ingrediente)
                self._vaciar()
                return True
            return False
        # Caso 2: estación vacía -> el chef deja un ingrediente válido a procesar.
        if chef.mano_libre():
            return False
        if not self.acepta(chef.ingrediente_en_mano):
            return False
        self.ingrediente = chef.soltar()
        self.progreso = 0.0
        self.terminado = False
        self.cooldown_quemado = 0.0
        return True

    def actualizar(self, dt):
        if self.ingrediente is None:
            return
        if not self.terminado:
            # Avanza la barra de cocción.
            self.progreso += dt / self.tiempo_proceso
            if self.progreso >= 1.0:
                self.progreso = 1.0
                self.terminado = True
                self.ingrediente.avanzar_paso(self.paso)   # cambia el estado del ingrediente
        elif self.puede_quemar and not self.ingrediente.esta_quemado():
            # Ya terminó: en estaciones de cocción, si se deja de más, se quema.
            self.cooldown_quemado += dt
            if self.cooldown_quemado >= self.tiempo_quemado:
                self.ingrediente.quemar()

    def _vaciar(self):
        """Deja la estación libre (al recoger el ingrediente)."""
        self.ingrediente = None
        self.progreso = 0.0
        self.terminado = False
        self.cooldown_quemado = 0.0


class TablaDePicar(EstacionTrabajo):
    def __init__(self, columna, fila):
        super().__init__(
            "Tabla de picar", columna, fila, paso="picar",
            ingredientes_aceptados=["tomate", "lechuga", "papa"],
            tiempo_proceso=2.0, puede_quemar=False,
        )


class Sarten(EstacionTrabajo):
    def __init__(self, columna, fila):
        super().__init__(
            "Sartén", columna, fila, paso="plancha",
            ingredientes_aceptados=["carne", "huevo"],
            tiempo_proceso=2.5, puede_quemar=True, tiempo_quemado=6.0,
        )


class Freidora(EstacionTrabajo):
    def __init__(self, columna, fila):
        super().__init__(
            "Freidora", columna, fila, paso="freír",
            ingredientes_aceptados=["pollo", "papa"],
            tiempo_proceso=2.5, puede_quemar=True, tiempo_quemado=6.0,
        )


class Basurero(Estacion):
    """Descarta el ingrediente en mano del chef (incluido uno quemado).

    El vaciado del plato en la EstacionEntrega lo coordina Cocina (porque cruza
    dos estaciones distintas), no esta clase.
    """

    def __init__(self, columna, fila):
        super().__init__("Basurero", columna, fila)

    def interactuar(self, chef):
        if not chef.mano_libre():
            chef.soltar()   # tira lo que tenía (no nos importa qué era)
            return True
        return False


class EstacionEntrega(Estacion):
    """Estación donde se arma el plato y se entrega cuando coincide con una receta.

    El chef trae ingredientes uno por uno. Al interactuar, el ingrediente del
    chef se transfiere al plato. La comprobación contra recetas activas la hace
    Cocina después de la interacción.
    """

    def __init__(self, columna, fila, num_platos=1):
        # Importación local para evitar un import circular con plato.py.
        from plato import Plato
        super().__init__("Estación de entrega", columna, fila)
        self.platos = [Plato() for _ in range(num_platos)]

    def interactuar(self, chef):
        if chef.mano_libre():
            return False
        # Pasa el ingrediente de la mano del chef al primer plato.
        self.platos[0].agregar(chef.soltar())
        return True


class Mesa(Estacion):
    """Mostrador para DEJAR ingredientes temporalmente (no los procesa).

    Sirve para liberar la mano del chef o pasarle un ingrediente al otro chef:
    uno lo deja en la mesa y cualquiera lo recoge después. Guarda un ingrediente.
    Las mesas rodean todo el borde de la cocina.
    """

    def __init__(self, columna, fila):
        super().__init__("Mesa", columna, fila)
        self.ingrediente = None   # lo que está puesto sobre la mesa (o None)

    def interactuar(self, chef):
        # Si la mesa tiene algo y el chef tiene la mano libre, lo recoge.
        if self.ingrediente is not None:
            if chef.mano_libre():
                chef.tomar(self.ingrediente)
                self.ingrediente = None
                return True
            return False
        # Si la mesa está vacía y el chef trae algo, lo deja sobre la mesa.
        if not chef.mano_libre():
            self.ingrediente = chef.soltar()
            return True
        return False
