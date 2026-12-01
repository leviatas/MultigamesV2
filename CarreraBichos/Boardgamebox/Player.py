from Boardgamebox.Player import Player as BasePlayer
from CarreraBichos.Constants.Cartas import mano_txt, RECORDATORIO_CARTAS


class Player(BasePlayer):
    def __init__(self, name, uid):
        BasePlayer.__init__(self, name, uid)
        self.dinero = 0
        self.mano = []       # cartas en la mano (privadas)
        self.apuestas = []   # [{"t": clave_boleto, "pago": int, "fuerte": bool}]
        self.aporto = False
        # Boletos pre-elegidos para la carrera actual, en orden de preferencia:
        # [{"t": clave_boleto, "fuerte": bool}]. Se reinician en cada carrera.
        self.preferencias = []
        self.pref_pendiente = None  # boleto elegido en el editor esperando "normal/fuerte"

    def get_private_info(self, game):
        from CarreraBichos.Motor import boleto_txt
        texto = "--- 🏟️ *Carrera de Bichos* — {} ---\n".format(self.name)
        texto += "Dinero: *${}*\n\n".format(self.dinero)
        if self.apuestas:
            texto += "*Tus apuestas:*\n" + "\n".join(
                "• {}{} (paga ${})".format(boleto_txt(game, a["t"]), " 🔥" if a["fuerte"] else "", a["pago"])
                for a in self.apuestas) + "\n\n"
        texto += "*Tu mano:*\n" + mano_txt(self.mano) + "\n\n" + RECORDATORIO_CARTAS
        return texto
