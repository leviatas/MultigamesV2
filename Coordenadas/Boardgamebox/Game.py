from Boardgamebox.Game import Game as BaseGame
from Coordenadas.Boardgamebox.Player import Player
from Coordenadas.Boardgamebox.Board import Board


class Game(BaseGame):
    def __init__(self, cid, initiator, groupName, tipo=None, modo=None):
        BaseGame.__init__(self, cid, initiator, groupName, tipo, modo)

    def add_player(self, uid, name):
        self.playerlist[uid] = Player(name, uid)

    def create_board(self):
        self.board = Board(len(self.playerlist), self)

    async def call(self, context):
        import Coordenadas.Commands as CoordenadasCommands
        if self.board is not None:
            await CoordenadasCommands.command_call(context.bot, self)

    def get_rules(self):
        return [
            "Coordenadas (cooperativo)",
            "Hay una grilla (5x5, 4x4 o 3x3) con una palabra en cada columna (A, B, C...) "
            "y otra en cada fila (1, 2, 3...).\n\n"
            "Cada jugador recibe en privado 1 o 2 cartas de coordenadas (ej: *B3*). En tu turno "
            "elegís una de tus cartas y das en el grupo */clue PISTA*: una sola palabra que "
            "relacione la palabra de la columna con la de la fila. Se permiten varias palabras "
            "solo si es un nombre propio (ej: *Buenos Aires*). No vale usar una palabra de la grilla.\n\n"
            "El resto adivina con los botones o con */guess B3*. Si aciertan, la casilla queda "
            "resuelta ✅. Si fallan, la carta se descarta sin revelar cuál era ❌ y la pista queda "
            "anotada. Después robás una carta nueva.\n\n"
            "No se puede repetir una pista que ya se dijo en la partida (acertada o fallada).\n\n"
            "El juego termina cuando no quedan cartas por jugar. Al final se revela qué coordenadas se fallaron."
        ]
