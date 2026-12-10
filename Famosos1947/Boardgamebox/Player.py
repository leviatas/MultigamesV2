from Boardgamebox.Player import Player as BasePlayer
from Famosos1947.Constants.Cards import (
    LEALTAD_TXT, OBJETIVO_LEALTAD, TRABAJOS_DESC, trabajo_txt, carta_txt, dado_txt
)


class Player(BasePlayer):
    def __init__(self, name, uid):
        BasePlayer.__init__(self, name, uid)
        self.lealtad = None
        # Números de trabajo (1 por jugador; 2 en partidas de 3)
        self.trabajos = []
        self.mano = []
        # Un valor por dado: True = estrella (2 dados en partidas de 3)
        self.dados = []
        self.fichas = 0

    def estrellas(self):
        return sum(1 for d in self.dados if d)

    def trabajos_txt(self):
        return " + ".join(trabajo_txt(t) for t in sorted(self.trabajos)) or "sin trabajo"

    def dados_txt(self):
        return "".join(dado_txt(d) for d in self.dados)

    def get_private_info(self, game):
        txt = "--- 🎬 *Famosos 1947* — Info de {} ---\n".format(self.name)
        if self.lealtad:
            txt += "Lealtad: *{}*\n_{}_\n".format(LEALTAD_TXT[self.lealtad], OBJETIVO_LEALTAD[self.lealtad])
            if self.lealtad == "Comunista" and game.board:
                otros = [p.name for p in game.player_sequence if p.lealtad == "Comunista" and p.uid != self.uid]
                if otros:
                    txt += "Tus camaradas: {}\n".format(", ".join(otros))
        for t in sorted(self.trabajos):
            txt += "\nTrabajo: *{}* — {}".format(trabajo_txt(t), TRABAJOS_DESC[t])
        txt += "\nDados: {}   Fichas: {}\n".format(self.dados_txt(), self.fichas)
        txt += "\n*Tu mano:*\n"
        txt += "\n".join("• {}".format(carta_txt(c)) for c in self.mano) or "(vacía)"
        return txt
