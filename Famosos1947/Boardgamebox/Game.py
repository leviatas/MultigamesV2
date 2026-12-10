from Boardgamebox.Game import Game as BaseGame
from Famosos1947.Boardgamebox.Player import Player
from Famosos1947.Boardgamebox.Board import Board


class Game(BaseGame):
    def __init__(self, cid, initiator, groupName, tipo=None, modo=None):
        BaseGame.__init__(self, cid, initiator, groupName, tipo, modo)

    def add_player(self, uid, name):
        self.playerlist[uid] = Player(name, uid)

    def create_board(self):
        self.board = Board(len(self.playerlist), self)

    async def call(self, context):
        import Famosos1947.Commands as FamososCommands
        if self.board is not None:
            await FamososCommands.command_call(context.bot, self)

    def get_rules(self):
        return [
            "Famosos 1947",
            "Es 1947 y trabajás en un pequeño estudio de cine. Se sospecha que hay *comunistas* "
            "metiendo propaganda en las películas. Juego de deducción social de 3 a 9 jugadores.\n\n"
            "*Lealtades (secretas):*\n"
            "• 🦅 *Patriotas*: ganan si 4 películas tienen mayoría de símbolos 🦅.\n"
            "• ☭ *Comunistas* (se conocen entre sí): ganan si 4 películas tienen mayoría *o empate* de ☭.\n"
            "• 🌟 *Estrella Emergente* (4, 6, 7, 8 y 9 jugadores): gana sola si se llega a la 7ª película "
            "(3 a 3) y esa película termina empatada o con diferencia de 1.\n\n"
            "Cada jugador tiene un *trabajo* público, un *dado* (⭐ estrella o 🚫 lista negra) y 3 *cartas de propaganda* secretas.\n\n"
            "*1. Producción:* empezando por quien tenga el trabajo de número más bajo, cada uno en su turno "
            "elige: hacer su trabajo, cambiar su trabajo por uno del centro (no en 9 jugadores), "
            "re-tirar hasta 2 dados (distintos) o pasar.\n"
            "Trabajos: 1 Guionista (elige el género entre 2, solo en el primer turno), 2 Productor "
            "(intercambia 2 trabajos; si cambia el suyo con otro jugador puede usar el nuevo ya mismo), "
            "3 Director (da una ficha), 4 Iluminador (re-tira 3 dados), 5 Camarógrafo (alguien cambia "
            "toda su mano), 6 Actriz y 7 Actor (alguien roba 2 y descarta 2), 8 Compositor (roba 2, mete "
            "1 en la película), 9 Editor (decide editar la película). Ningún trabajo se usa 2 veces por ronda.\n\n"
            "*2. Post:* cada jugador con ⭐ en su dado mete 1 carta boca abajo en la película; quien tenga "
            "fichas puede gastarlas para meter cartas extra. Se agrega 1 carta del mazo (salvo que el "
            "Compositor haya metido una). Se mezcla y se quita 1 al azar: si el Editor edita, la ve y "
            "decide descartarla o devolverla (si la devuelve, se mezcla y se quita otra al azar).\n\n"
            "*3. Estreno:* se revelan las cartas y se suman los símbolos más el del género. Mayoría 🦅 gana "
            "Patriotas; mayoría ☭ o empate gana Comunistas. Si salió *Audiencia en el Congreso* se re-tiran "
            "todos los dados; si salió *Sacudón* se mezclan y reparten todos los trabajos. Todos roban hasta 3.\n\n"
            "*Partidas de 3:* no hay Productor; cada jugador tiene *2 trabajos* y *2 dados* (si los dos muestran ⭐ "
            "mete 2 cartas) y se dan *2 vueltas* por ronda; ningún trabajo se usa 2 veces por ronda. Hay 1 *carta "
            "fantasma* boca abajo con su propio dado: si muestra ⭐ al final de la ronda entra a la película y se "
            "reemplaza (se re-tira al inicio de cada ronda, y se puede elegir al re-tirar dados). Podés gastar tu "
            "turno en mirarla. El Director le puede dar fichas: si no tiene ⭐, gasta una para entrar igual. "
            "El Comunista gana con *3* películas.\n\n"
            "*Variantes (se eligen como modo de juego):*\n"
            "• *Justicia Servida*: en la 7ª película no se agrega carta del mazo ni se quita una al azar "
            "(salvo que edite el Editor).\n"
            "• *Orden del Estudio*: en vez de seguir el orden de la mesa, se juega en el orden de los números "
            "de trabajo. Si cambiás tu trabajo por uno del centro con número mayor, volvés a jugar cuando "
            "llegue ese número.\n\n"
            "Podés hablar y mentir todo lo que quieras, pero nunca mostrar tus cartas ni tu lealtad. "
            "Usá /info para ver tu mano y tu lealtad en privado, y /board para ver la mesa."
        ]
