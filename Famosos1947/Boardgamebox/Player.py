from Boardgamebox.Player import Player as BasePlayer
from Famosos1947.Constants.Cards import (
    LEALTAD_TXT, OBJETIVO_LEALTAD, TRABAJOS_DESC, trabajo_txt, carta_txt, dado_txt
)


class Player(BasePlayer):
    def __init__(self, name, uid):
        BasePlayer.__init__(self, name, uid)
        self.lealtad = None
        self.trabajo = None
        self.mano = []
        self.estrella = False
        self.fichas = 0

    def get_private_info(self, game):
        txt = "--- 🎬 *Famosos 1947* — Info de {} ---\n".format(self.name)
        if self.lealtad:
            txt += "Lealtad: *{}*\n_{}_\n".format(LEALTAD_TXT[self.lealtad], OBJETIVO_LEALTAD[self.lealtad])
            if self.lealtad == "Comunista" and game.board:
                otros = [p.name for p in game.player_sequence if p.lealtad == "Comunista" and p.uid != self.uid]
                if otros:
                    txt += "Tus camaradas: {}\n".format(", ".join(otros))
        if self.trabajo:
            txt += "\nTrabajo: *{}* — {}\n".format(trabajo_txt(self.trabajo), TRABAJOS_DESC[self.trabajo])
        txt += "Dado: {}   Fichas: {}\n".format(dado_txt(self.estrella), self.fichas)
        txt += "\n*Tu mano:*\n"
        txt += "\n".join("• {}".format(carta_txt(c)) for c in self.mano) or "(vacía)"
        return txt
