import random

from Boardgamebox.Board import Board as BaseBoard
from Coordenadas.Boardgamebox.State import State
from Coordenadas.Constants.Palabras import DICCIONARIOS, LETRAS


class Board(BaseBoard):
    def __init__(self, playercount, game):
        BaseBoard.__init__(self, playercount, game)
        self.state = State()

    def preparar(self, tamanio):
        st = self.state
        st.tamanio = tamanio
        letras = LETRAS[:tamanio]
        numeros = [str(n) for n in range(1, tamanio + 1)]
        _, lista = DICCIONARIOS.get(getattr(st, 'diccionario', 'original'), DICCIONARIOS['original'])
        palabras = random.sample(lista, tamanio * 2)
        st.columnas = dict(zip(letras, palabras[:tamanio]))
        st.filas = dict(zip(numeros, palabras[tamanio:]))
        st.resueltas = {}
        st.pistas_usadas = []
        self.cartas = [l + n for l in letras for n in numeros]
        random.shuffle(self.cartas)
        self.discards = []

    def nombre_diccionario(self):
        clave = getattr(self.state, "diccionario", "original")
        return DICCIONARIOS.get(clave, DICCIONARIOS["original"])[0]

    def todas_las_coordenadas(self):
        st = self.state
        return [l + n for n in st.filas for l in st.columnas]

    def aciertos(self):
        return {c: r for c, r in self.state.resueltas.items() if r["resultado"] == "acierto"}

    def fallos(self):
        """Cartas falladas, en el orden en que se jugaron."""
        return {c: r for c, r in self.state.resueltas.items() if r["resultado"] == "fallo"}

    def visibles(self):
        """Casillas que se pueden mostrar: los aciertos, y al final de la partida también los fallos."""
        if self.state.fase_actual == "Finalizado":
            return self.state.resueltas
        return self.aciertos()

    def coordenadas_pendientes(self):
        """Coordenadas que todavía se pueden elegir (incluye las falladas, que siguen ocultas)."""
        return [c for c in self.todas_las_coordenadas() if c not in self.aciertos()]

    def describir_coordenada(self, coord):
        st = self.state
        return "*{}* ({} + {})".format(coord, st.columnas[coord[0]], st.filas[coord[1:]])

    def print_board(self, game):
        st = self.state
        board = ""
        if game.is_debugging:
            board += f"--- Fase: {st.fase_actual} ---\n"
        board += "🧭 *Coordenadas* ({0}x{0}) — {1}\n\n".format(st.tamanio, self.nombre_diccionario())
        board += "*Columnas:*\n" + "\n".join(f"  {l} — {p}" for l, p in st.columnas.items()) + "\n"
        board += "*Filas:*\n" + "\n".join(f"  {n} — {p}" for n, p in st.filas.items()) + "\n\n"

        visibles = self.visibles()
        grilla = "   " + " ".join(st.columnas.keys()) + "\n"
        for n in st.filas:
            celdas = []
            for l in st.columnas:
                r = visibles.get(l + n)
                celdas.append("O" if r and r["resultado"] == "acierto" else "X" if r else ".")
            grilla += f"{n}  " + " ".join(celdas) + "\n"
        board += "```\n" + grilla + "```\n"
        board += "O = adivinada · X = fallada · . = sin resolver\n\n"

        fallos = self.fallos()
        board += "✅ Aciertos: {} | ❌ Fallos: {} | 🃏 En el mazo: {}\n".format(
            len(self.aciertos()), len(fallos), len(self.cartas))

        if visibles:
            board += "\n*Aciertos:*\n" if st.fase_actual != "Finalizado" else "\n*Pistas dadas:*\n"
            for coord in self.todas_las_coordenadas():
                r = visibles.get(coord)
                if r:
                    emoji = "✅" if r["resultado"] == "acierto" else "❌"
                    board += "{} {} — «{}» ({})\n".format(emoji, coord, r["pista"], r["jugador"])
        if fallos and st.fase_actual != "Finalizado":
            board += "\n*Pistas falladas (no se pueden repetir):*\n"
            board += ", ".join("«{}»".format(r["pista"]) for r in fallos.values()) + "\n"

        if st.active_player is not None and st.fase_actual not in ("Finalizado", None):
            board += "\n*Turno de:* {}".format(st.active_player.name)
            if st.pista_actual:
                board += "\n*Pista actual:* «{}»".format(st.pista_actual)
        return board
