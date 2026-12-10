from Boardgamebox.State import State as BaseState


class State(BaseState):
    def __init__(self):
        BaseState.__init__(self)
        # Fases: "Produccion" -> "Post - Cartas" -> "Post - Edicion" -> (siguiente ronda) | "Finalizado"
        self.fase_actual = "Produccion"
        self.ronda = 0
        self.marcador = {"P": 0, "C": 0}
        # Historial de películas: [{"ronda", "genero", "cartas", "p", "c", "ganador"}]
        self.peliculas = []
        # Dueño de cada trabajo: índice = número de trabajo - 1, valor = uid o None (centro)
        self.duenos = [None] * 9
        # Trabajos que existen en esta partida (con 3 jugadores se quita el Productor)
        self.trabajos_en_juego = list(range(1, 10))
        # Cartas fantasma (partidas de 3): [{"carta": código, "estrella": bool, "fichas": int}]
        self.fantasmas = []
        self.fichas_disponibles = 4
        # {str(uid): última ronda en la que recibió una ficha}
        self.ficha_recibida_ronda = {}

        # --- por ronda ---
        self.genero = None
        self.mazo_generos = []
        self.orden_turno = []
        # Cantidad de turnos ya jugados en la ronda
        self.turno_idx = 0
        # Jugador que tiene el turno actual
        self.turno_uid = None
        # Variante "Orden del Estudio": último número de trabajo que ya jugó
        self.cursor_trabajo = 0
        self.trabajos_realizados = []
        self.editor_uid = None
        self.compositor_jugo = False
        self.pelicula = []
        self.carta_editada = None
        # Acción en curso: {"tipo": ..., "uid": ..., ...}
        self.pendiente = None
        # Fase Post: {str(uid): cartas obligatorias pendientes}
        self.post_obligatorias = {}
        # uids que ya terminaron de jugar cartas en la fase Post
        self.post_listos = []

        self.ganador = None
