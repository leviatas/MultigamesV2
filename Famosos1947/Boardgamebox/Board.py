import random

from Boardgamebox.Board import Board as BaseBoard
from Famosos1947.Boardgamebox.State import State
from Famosos1947.Constants.Cards import (
    build_deck, build_generos, genero_txt, trabajo_txt, dado_txt, victorias_necesarias
)


class Board(BaseBoard):
    def __init__(self, playercount, game):
        self.state = State()
        self.num_players = playercount
        self.cartas = build_deck()
        self.discards = []
        self.state.mazo_generos = build_generos()

    def robar_carta(self):
        if not self.cartas:
            self.cartas = self.discards
            self.discards = []
            random.shuffle(self.cartas)
        if not self.cartas:
            return None
        return self.cartas.pop()

    def print_board(self, game):
        st = self.state
        board = "--- 🎬 *Famosos 1947* — Película {} ---\n".format(st.ronda)
        n = len(game.playerlist)
        board += "Marcador: 🦅 Patriotas *{}*/{} — ☭ Comunistas *{}*/{}\n".format(
            st.marcador["P"], victorias_necesarias(n, "P"), st.marcador["C"], victorias_necesarias(n, "C"))
        board += "Género: *{}*\n".format(genero_txt(st.genero))
        board += "Fichas en el centro: {}   Cartas en el mazo: {}\n".format(st.fichas_disponibles, len(self.cartas))
        centro = [trabajo_txt(t) for t in st.trabajos_en_juego if st.duenos[t - 1] is None]
        if centro:
            board += "Trabajos en el centro: {}\n".format(", ".join(centro))
        if st.editor_uid is not None:
            board += "✂️ El Editor va a editar esta película.\n"
        if st.compositor_jugo:
            board += "🎼 El Compositor ya metió una carta.\n"

        activo = st.turno_uid if st.fase_actual == "Produccion" else None
        board += "\n--- *Equipo (en orden de turno)* ---\n"
        orden = []
        for uid in (st.orden_turno or [p.uid for p in game.player_sequence]):
            if uid not in orden:
                orden.append(uid)
        for uid in orden:
            p = game.playerlist.get(uid)
            if p is None:
                continue
            marca = " ⬅️" if uid == activo else ""
            fichas = " 🎟️x{}".format(p.fichas) if p.fichas else ""
            trabajos = " + ".join(
                trabajo_txt(t) + (" ✔️" if t in st.trabajos_realizados else "") for t in sorted(p.trabajos)) or "-"
            board += "{} {} — {}{}{}\n".format(
                p.dados_txt(), p.name.replace("_", " "), trabajos, fichas, marca)
        for i, f in enumerate(st.fantasmas):
            board += "{} 👻 Carta fantasma {}{}\n".format(
                dado_txt(f["estrella"]), i + 1, " 🎟️x{}".format(f["fichas"]) if f["fichas"] else "")

        if st.peliculas:
            board += "\n--- *Películas* ---\n"
            for peli in st.peliculas:
                board += "{}. {} — 🦅{} vs ☭{} → {}\n".format(
                    peli["ronda"], peli["genero"], peli["p"], peli["c"],
                    "🦅" if peli["ganador"] == "P" else "☭")
        return board
