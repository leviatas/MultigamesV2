import random

from Boardgamebox.Board import Board as BaseBoard
from Coordenadas.Boardgamebox.State import State
from Coordenadas.Constants.Palabras import PALABRAS, LETRAS


class Board(BaseBoard):
    def __init__(self, playercount, game):
        BaseBoard.__init__(self, playercount, game)
        self.state = State()

    def preparar(self, tamanio):
        st = self.state
        st.tamanio = tamanio
        letras = LETRAS[:tamanio]
        numeros = [str(n) for n in range(1, tamanio + 1)]
        palabras = self.elegir_palabras(tamanio * 2)
        st.columnas = dict(zip(letras, palabras[:tamanio]))
        st.filas = dict(zip(numeros, palabras[tamanio:]))
        st.resueltas = {}
        self.cartas = [l + n for l in letras for n in numeros]
        random.shuffle(self.cartas)
        self.discards = []

    @staticmethod
    def elegir_palabras(cantidad):
        """Elige palabras al azar evitando que dos compartan un término (ej: CASA y CASA RODANTE)."""
        candidatas = PALABRAS[:]
        random.shuffle(candidatas)
        elegidas, terminos = [], set()
        for palabra in candidatas:
            propios = set(palabra.split())
            if propios & terminos:
                continue
            elegidas.append(palabra)
            terminos |= propios
            if len(elegidas) == cantidad:
                break
        return elegidas

    def todas_las_coordenadas(self):
        st = self.state
        return [l + n for n in st.filas for l in st.columnas]

    def coordenadas_pendientes(self):
        return [c for c in self.todas_las_coordenadas() if c not in self.state.resueltas]

    def describir_coordenada(self, coord):
        st = self.state
        return "*{}* ({} + {})".format(coord, st.columnas[coord[0]], st.filas[coord[1:]])

    def print_board(self, game):
        st = self.state
        board = ""
        if game.is_debugging:
            board += f"--- Fase: {st.fase_actual} ---\n"
        board += "🧭 *Coordenadas* ({0}x{0})\n\n".format(st.tamanio)
        board += "*Columnas:*\n" + "\n".join(f"  {l} — {p}" for l, p in st.columnas.items()) + "\n"
        board += "*Filas:*\n" + "\n".join(f"  {n} — {p}" for n, p in st.filas.items()) + "\n\n"

        grilla = "   " + " ".join(st.columnas.keys()) + "\n"
        for n in st.filas:
            celdas = []
            for l in st.columnas:
                r = st.resueltas.get(l + n)
                celdas.append("O" if r and r["resultado"] == "acierto" else "X" if r else ".")
            grilla += f"{n}  " + " ".join(celdas) + "\n"
        board += "```\n" + grilla + "```\n"
        board += "O = adivinada · X = fallada · . = pendiente\n\n"

        aciertos = sum(1 for r in st.resueltas.values() if r["resultado"] == "acierto")
        board += "✅ Aciertos: {} | ❌ Fallos: {} | 🃏 En el mazo: {}\n".format(
            aciertos, len(st.resueltas) - aciertos, len(self.cartas))

        if st.resueltas:
            board += "\n*Pistas dadas:*\n"
            for coord in self.todas_las_coordenadas():
                r = st.resueltas.get(coord)
                if r:
                    emoji = "✅" if r["resultado"] == "acierto" else "❌"
                    board += "{} {} — «{}» ({})\n".format(emoji, coord, r["pista"], r["jugador"])

        if st.active_player is not None and st.fase_actual not in ("Finalizado", None):
            board += "\n*Turno de:* {}".format(st.active_player.name)
            if st.pista_actual:
                board += "\n*Pista actual:* «{}»".format(st.pista_actual)
        return board
