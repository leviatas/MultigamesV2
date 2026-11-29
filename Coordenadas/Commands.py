#!/usr/bin/env python
# -*- coding: utf-8 -*-

import logging as log

from telegram import Update
from telegram.constants import ParseMode
from telegram.ext import CallbackContext

from Utils import get_game, player_call
import Coordenadas.Controller as CoordenadasController

log.basicConfig(format='%(asctime)s - %(name)s - %(levelname)s - %(message)s', level=log.INFO)
logger = log.getLogger(__name__)


def _validar_partida(game):
    return game and game.tipo == "Coordenadas" and game.board


async def command_clue(update: Update, context: CallbackContext):
    """/clue PISTA en el grupo: el jugador activo da su pista."""
    bot = context.bot
    cid = update.message.chat_id
    uid = update.message.from_user.id
    game = get_game(cid)
    if not _validar_partida(game):
        return
    if uid not in game.playerlist:
        await bot.send_message(cid, "No estás en esta partida.")
        return
    error = await CoordenadasController.recibir_pista(bot, game, uid, " ".join(context.args))
    if error:
        await bot.send_message(cid, error, parse_mode=ParseMode.MARKDOWN)


async def command_guess(update: Update, context: CallbackContext):
    """/guess B3 en el grupo: alternativa a los botones."""
    bot = context.bot
    cid = update.message.chat_id
    uid = update.message.from_user.id
    game = get_game(cid)
    if not _validar_partida(game):
        return
    if len(context.args) != 1:
        await bot.send_message(cid, "Usá /guess seguido de la coordenada. Ej: /guess B3")
        return
    error = await CoordenadasController.resolver_intento(bot, game, uid, context.args[0])
    if error:
        await bot.send_message(cid, error)


async def command_call(bot, game):
    """Recordatorio de quién tiene que actuar en este momento."""
    if not _validar_partida(game):
        return
    st = game.board.state
    jugador = st.active_player
    if st.fase_actual == "Eligiendo carta" and jugador:
        await bot.send_message(
            game.cid, "⏳ Esperando que {} elija su carta por privado.".format(player_call(jugador)),
            parse_mode=ParseMode.MARKDOWN)
        await CoordenadasController.pedir_carta(bot, game, jugador)
    elif st.fase_actual == "Dando pista" and jugador:
        await bot.send_message(
            game.cid, "⏳ Esperando que {} dé su pista con /clue PISTA.".format(player_call(jugador)),
            parse_mode=ParseMode.MARKDOWN)
    elif st.fase_actual == "Adivinando":
        await CoordenadasController.enviar_botones_adivinar(bot, game)
