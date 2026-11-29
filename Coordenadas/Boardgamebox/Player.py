from Boardgamebox.Player import Player as BasePlayer


class Player(BasePlayer):
    def __init__(self, name, uid):
        BasePlayer.__init__(self, name, uid)
        # Coordenadas en mano, ej: ["A1", "C4"]
        self.mano = []

    def get_private_info(self, game):
        texto = f"--- Info de {self.name} ---\n"
        if not game.board or not self.mano:
            return texto + "No tenés cartas en la mano."
        texto += "Tus cartas:\n"
        for coord in self.mano:
            texto += "• " + game.board.describir_coordenada(coord) + "\n"
        return texto
