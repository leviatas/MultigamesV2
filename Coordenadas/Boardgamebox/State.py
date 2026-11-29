from Boardgamebox.State import State as BaseState


class State(BaseState):
    def __init__(self):
        BaseState.__init__(self)
        self.tamanio = 5
        # Palabras de encabezado: {"A": "PIRATA", ...} y {"1": "OSO", ...}
        self.columnas = {}
        self.filas = {}
        # Cartas jugadas: {"B3": {"resultado": "acierto"|"fallo", "pista": str, "jugador": str}}
        # Las falladas se descartan en secreto: no se muestran hasta que termina la partida.
        self.resueltas = {}
        # Todas las pistas dichas (normalizadas), para no repetirlas
        self.pistas_usadas = []
        self.cartas_por_jugador = 1
        # Clave de Constants.Palabras.DICCIONARIOS
        self.diccionario = "original"
        # Carta para la que el jugador activo va a dar pista (ej: "B3")
        self.carta_elegida = None
        self.pista_actual = None
        # Se incrementa con cada pista, para invalidar botones viejos
        self.numero_pista = 0
