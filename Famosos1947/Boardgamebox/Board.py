import random

from Boardgamebox.Board import Board as BaseBoard
from Famosos1947.Boardgamebox.State import State
from Famosos1947.Constants.Cards import (
    build_deck, build_generos, genero_txt, trabajo_txt, dado_txt, TRABAJOS, VICTORIAS_PARA_GANAR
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
        board += "Marcador: 🦅 Patriotas *{}* — ☭ Comunistas *{}* (ganan con {})\n".format(
            st.marcador["P"], st.marcador["C"], VICTORIAS_PARA_GANAR)
        board += "Género: *{}*\n".format(genero_txt(st.genero))
        board += "Fichas en el centro: {}   Cartas en el mazo: {}\n".format(st.fichas_disponibles, len(self.cartas))
        centro = [trabajo_txt(n) for n in TRABAJOS if st.duenos[n - 1] is None]
        if centro:
            board += "Trabajos en el centro: {}\n".format(", ".join(centro))
        if st.editor_uid is not None:
            board += "✂️ El Editor va a editar esta película.\n"
        if st.compositor_jugo:
            board += "🎼 El Compositor ya metió una carta.\n"

        activo = None
        if st.fase_actual == "Produccion" and st.turno_idx < len(st.orden_turno):
            activo = st.orden_turno[st.turno_idx]
        board += "\n--- *Equipo (en orden de turno)* ---\n"
        orden = st.orden_turno or [p.uid for p in game.player_sequence]
        for uid in orden:
            p = game.playerlist.get(uid)
            if p is None:
                continue
            marca = " ⬅️" if uid == activo else ""
            fichas = " 🎟️x{}".format(p.fichas) if p.fichas else ""
            realizado = " ✔️" if p.trabajo in st.trabajos_realizados else ""
            board += "{} {} — {}{}{}{}\n".format(
                dado_txt(p.estrella), p.name.replace("_", " "),
                trabajo_txt(p.trabajo) if p.trabajo else "-", realizado, fichas, marca)

        if st.peliculas:
            board += "\n--- *Películas* ---\n"
            for peli in st.peliculas:
                board += "{}. {} — 🦅{} vs ☭{} → {}\n".format(
                    peli["ronda"], peli["genero"], peli["p"], peli["c"],
                    "🦅" if peli["ganador"] == "P" else "☭")
        return board
