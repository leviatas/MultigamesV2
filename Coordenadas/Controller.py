#!/usr/bin/env python
# -*- coding: utf-8 -*-

import asyncio
import logging as log
import re
import unicodedata

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.constants import ParseMode
from telegram.ext import CallbackContext

from Utils import get_game, save, simple_choose_buttons, player_call
from Constants.Config import ADMIN
from Coordenadas.Boardgamebox.Game import Game
from Coordenadas.Constants.Palabras import TAMANIOS, DICCIONARIOS
import Coordenadas.render as R

import GamesController

log.basicConfig(format='%(asctime)s - %(name)s - %(levelname)s - %(message)s', level=log.INFO)
logger = log.getLogger(__name__)

# Palabras chicas permitidas en minúscula dentro de un nombre propio (ej: "Mar del Plata")
CONECTORES = {"de", "del", "la", "las", "el", "los", "y", "da", "do", "di", "van", "von"}


def nombre(player):
    return player.name.replace("_", " ")


def normalizar(texto):
    sin_tildes = unicodedata.normalize("NFD", texto)
    sin_tildes = "".join(c for c in sin_tildes if unicodedata.category(c) != "Mn")
    return sin_tildes.upper().strip()


def validar_pista(game, pista):
    """Devuelve un mensaje de error, o None si la pista es válida."""
    palabras = pista.split()
    if not palabras:
        return "Tenés que escribir una pista. Ej: /clue barco"
    if len(palabras) > 1:
        significativas = [p for p in palabras if p.lower() not in CONECTORES]
        if not significativas or not all(p[0].isupper() for p in significativas):
            return ("La pista tiene que ser *una sola palabra*. Solo se permiten varias palabras si es "
                    "un nombre propio, escrito con mayúsculas (ej: /clue Buenos Aires).")
    st = game.board.state
    palabras_grilla = {normalizar(p) for p in list(st.columnas.values()) + list(st.filas.values())}
    if normalizar(pista) in palabras_grilla or any(normalizar(p) in palabras_grilla for p in palabras):
        return "No vale usar una palabra que está en la grilla."
    if normalizar(pista) in st.pistas_usadas:
        return "Esa pista ya se dijo en esta partida. Pensá otra."
    return None


async def imagen_tablero(game):
    """Bytes del PNG del tablero, o None si no se pudo renderizar (sin Chrome, etc.).
    El render lanza Chrome: corre en un hilo para no trabar el bot."""
    try:
        buf = await asyncio.to_thread(R.render_tablero, game)
        return buf.getvalue()
    except Exception as e:
        logger.warning("Coordenadas: falló el render del tablero, uso texto: %s", e)
        return None


async def enviar_tablero(bot, game, caption=None, reply_markup=None):
    """Manda el tablero como imagen (con caption y botones opcionales).
    Si la imagen falla, manda el tablero en texto seguido del caption."""
    foto = await imagen_tablero(game)
    if foto is not None:
        try:
            await bot.send_photo(game.cid, photo=foto, caption=caption,
                                 parse_mode=ParseMode.MARKDOWN, reply_markup=reply_markup)
            return
        except Exception as e:
            logger.warning("Coordenadas: no se pudo mandar la foto del tablero: %s", e)
    texto = game.board.print_board(game)
    if caption:
        texto += "\n\n" + caption
    await bot.send_message(game.cid, texto, parse_mode=ParseMode.MARKDOWN, reply_markup=reply_markup)


async def init_game(bot, game):
    try:
        game.shuffle_player_sequence()
        game.board.state.fase_actual = "Configurando"
        await save(bot, game.cid)
        await simple_choose_buttons(
            bot, game.cid, game.initiator, game.cid, "dicCRD",
            "¿Con qué diccionario quieren jugar?",
            {clave: nombre for clave, (nombre, _) in DICCIONARIOS.items()},
        )
    except Exception as e:
        logger.error(f"Coordenadas init_game error: {e}")
        await bot.send_message(ADMIN[0], f"Coordenadas init_game error: {e}")
        raise


async def callback_diccionario(update: Update, context: CallbackContext):
    bot = context.bot
    callback = update.callback_query
    try:
        regex = re.search(r"(-[0-9]*)\*dicCRD\*([a-z]+)\*([0-9]*)", callback.data)
        cid, clave = int(regex.group(1)), regex.group(2)
        game = get_game(cid)
        if not game or game.tipo != "Coordenadas" or not game.board or clave not in DICCIONARIOS:
            return
        if game.board.state.fase_actual != "Configurando" or game.configs.get("diccionario_elegido"):
            await callback.answer("El diccionario ya está elegido.")
            return
        if callback.from_user.id not in game.playerlist:
            await callback.answer("Solo los jugadores de la partida pueden elegir.")
            return
        game.board.state.diccionario = clave
        game.configs["diccionario_elegido"] = True
        await save(bot, game.cid)
        try:
            await bot.edit_message_text(f"Diccionario: {DICCIONARIOS[clave][0]}", cid, callback.message.message_id)
        except Exception:
            pass
        await simple_choose_buttons(
            bot, game.cid, game.initiator, game.cid, "handCRD",
            "¿Cuántas cartas de coordenadas recibe cada jugador?",
            {"1": "1 carta", "2": "2 cartas"},
        )
    except Exception as e:
        await bot.send_message(ADMIN[0], f"callback_diccionario (Coordenadas) error: {e}")
        await bot.send_message(ADMIN[0], callback.data)


async def callback_cartas_por_jugador(update: Update, context: CallbackContext):
    bot = context.bot
    callback = update.callback_query
    try:
        regex = re.search(r"(-[0-9]*)\*handCRD\*([12])\*([0-9]*)", callback.data)
        cid, cantidad = int(regex.group(1)), int(regex.group(2))
        game = get_game(cid)
        if not game or game.tipo != "Coordenadas" or not game.board:
            return
        if game.board.state.fase_actual != "Configurando":
            await callback.answer("La partida ya está configurada.")
            return
        if not game.configs.get("diccionario_elegido"):
            await callback.answer("Primero elijan el diccionario.")
            return
        if callback.from_user.id not in game.playerlist:
            await callback.answer("Solo los jugadores de la partida pueden elegir.")
            return
        try:
            await bot.edit_message_text(f"Cada jugador recibe {cantidad} carta(s).", cid, callback.message.message_id)
        except Exception:
            pass
        game.board.state.cartas_por_jugador = cantidad
        await empezar_partida(bot, game)
    except Exception as e:
        await bot.send_message(ADMIN[0], f"callback_cartas_por_jugador (Coordenadas) error: {e}")
        await bot.send_message(ADMIN[0], callback.data)


async def empezar_partida(bot, game):
    board = game.board
    st = board.state
    board.preparar(TAMANIOS.get(game.modo, 5))
    for _ in range(st.cartas_por_jugador):
        for player in game.player_sequence:
            if board.cartas:
                player.mano.append(board.cartas.pop())
    st.player_counter = 0
    st.active_player = None
    await bot.send_message(
        game.cid,
        "🧭 *¡Empieza Coordenadas!*\n\nCada jugador recibió sus cartas por privado. En tu turno "
        "das una pista en el grupo con */clue PISTA* y el resto adivina la coordenada.",
        parse_mode=ParseMode.MARKDOWN,
    )
    await enviar_tablero(bot, game)
    for player in game.player_sequence:
        await enviar_mano(bot, game, player)
    await iniciar_turno(bot, game)


async def enviar_mano(bot, game, player):
    try:
        await bot.send_message(
            player.uid,
            "[{}] {}".format(game.groupName, player.get_private_info(game)),
            parse_mode=ParseMode.MARKDOWN,
        )
    except Exception as e:
        logger.error(f"No se pudo mandar la mano a {player.name}: {e}")
        await bot.send_message(
            game.cid,
            "⚠️ No pude escribirle por privado a {}. Tiene que iniciar una conversación con el bot y usar /info.".format(
                player_call(player)),
            parse_mode=ParseMode.MARKDOWN,
        )


def siguiente_jugador_con_cartas(game, desde):
    """Índice del próximo jugador (empezando en `desde`) que tenga cartas, o None."""
    cantidad = len(game.player_sequence)
    for i in range(cantidad):
        idx = (desde + i) % cantidad
        if game.player_sequence[idx].mano:
            return idx
    return None


async def iniciar_turno(bot, game):
    st = game.board.state
    idx = siguiente_jugador_con_cartas(game, st.player_counter)
    if idx is None:
        await finalizar_juego(bot, game)
        return
    st.player_counter = idx
    player = game.player_sequence[idx]
    st.active_player = player
    st.pista_actual = None
    st.carta_elegida = None

    if len(player.mano) == 1:
        st.carta_elegida = player.mano[0]
        st.fase_actual = "Dando pista"
        await save(bot, game.cid)
        await bot.send_message(
            game.cid,
            "🗣 Turno de {}: tiene que dar una pista con /clue PISTA.".format(player_call(player)),
            parse_mode=ParseMode.MARKDOWN,
        )
        try:
            await bot.send_message(
                player.uid,
                "[{}] Es tu turno. Tu carta es {}.\nDa tu pista *en el grupo* con /clue PISTA.".format(
                    game.groupName, game.board.describir_coordenada(st.carta_elegida)),
                parse_mode=ParseMode.MARKDOWN,
            )
        except Exception as e:
            logger.error(f"No se pudo avisar a {player.name}: {e}")
        return

    st.fase_actual = "Eligiendo carta"
    await save(bot, game.cid)
    await bot.send_message(
        game.cid,
        "🗣 Turno de {}: está eligiendo para cuál de sus cartas dar pista.".format(player_call(player)),
        parse_mode=ParseMode.MARKDOWN,
    )
    await pedir_carta(bot, game, player)


async def pedir_carta(bot, game, player):
    st = game.board.state
    btns = []
    for coord in player.mano:
        texto = "{} ({} + {})".format(coord, st.columnas[coord[0]], st.filas[coord[1:]])
        datos = "{}*cardCRD*{}*{}".format(game.cid, coord, player.uid)
        btns.append([InlineKeyboardButton(texto, callback_data=datos)])
    try:
        await bot.send_message(
            player.uid,
            "[{}] Es tu turno. ¿Para cuál carta vas a dar la pista?".format(game.groupName),
            reply_markup=InlineKeyboardMarkup(btns),
        )
    except Exception as e:
        logger.error(f"No se pudo pedir carta a {player.name}: {e}")
        await bot.send_message(
            game.cid,
            "⚠️ No pude escribirle por privado a {}. Tiene que iniciar una conversación con el bot y usar /call.".format(
                player_call(player)),
            parse_mode=ParseMode.MARKDOWN,
        )


async def callback_elegir_carta(update: Update, context: CallbackContext):
    bot = context.bot
    callback = update.callback_query
    try:
        regex = re.search(r"(-[0-9]*)\*cardCRD\*([A-E][1-5])\*([0-9]*)", callback.data)
        cid, coord, uid = int(regex.group(1)), regex.group(2), int(regex.group(3))
        game = get_game(cid)
        if not game or game.tipo != "Coordenadas" or not game.board:
            return
        st = game.board.state
        player = game.playerlist.get(uid)
        if (st.fase_actual != "Eligiendo carta" or st.active_player is None
                or st.active_player.uid != uid or player is None or coord not in player.mano):
            await callback.answer("Ese botón ya no es válido.")
            return
        st.carta_elegida = coord
        st.fase_actual = "Dando pista"
        await save(bot, game.cid)
        try:
            await bot.edit_message_text(
                "Elegiste {}. Ahora da tu pista *en el grupo* con /clue PISTA.".format(
                    game.board.describir_coordenada(coord)),
                uid, callback.message.message_id, parse_mode=ParseMode.MARKDOWN)
        except Exception:
            pass
    except Exception as e:
        await bot.send_message(ADMIN[0], f"callback_elegir_carta (Coordenadas) error: {e}")
        await bot.send_message(ADMIN[0], callback.data)


async def recibir_pista(bot, game, uid, pista):
    """Procesa un /clue en el grupo. Devuelve un mensaje de error o None."""
    st = game.board.state
    if st.fase_actual == "Eligiendo carta" and st.active_player and st.active_player.uid == uid:
        return "Primero elegí por privado para cuál carta vas a dar la pista."
    if st.fase_actual != "Dando pista" or st.active_player is None or st.active_player.uid != uid:
        return "No es tu turno de dar pista."
    pista = re.sub(r"[*_`\[\]]", "", pista).strip()
    error = validar_pista(game, pista)
    if error:
        return error

    st.pista_actual = pista
    st.numero_pista += 1
    st.fase_actual = "Adivinando"
    await save(bot, game.cid)
    await enviar_botones_adivinar(bot, game)
    return None


def teclado_adivinar(game):
    st = game.board.state
    btns = []
    for n in st.filas:
        fila = []
        for l in st.columnas:
            coord = l + n
            if coord in game.board.aciertos():
                continue
            datos = "{}*guessCRD*{}-{}*{}".format(game.cid, st.numero_pista, coord, st.active_player.uid)
            fila.append(InlineKeyboardButton(coord, callback_data=datos))
        if fila:
            btns.append(fila)
    return InlineKeyboardMarkup(btns)


async def enviar_botones_adivinar(bot, game):
    st = game.board.state
    caption = ("💡 Pista de {}: *«{}»*\n\n¿A qué coordenada se refiere? Respondan con los botones o con "
               "/guess B3 (solo vale un intento, pónganse de acuerdo).".format(nombre(st.active_player), st.pista_actual))
    await enviar_tablero(bot, game, caption=caption, reply_markup=teclado_adivinar(game))


async def callback_adivinar(update: Update, context: CallbackContext):
    bot = context.bot
    callback = update.callback_query
    try:
        regex = re.search(r"(-[0-9]*)\*guessCRD\*([0-9]+)-([A-E][1-5])\*([0-9]*)", callback.data)
        cid, numero, coord = int(regex.group(1)), int(regex.group(2)), regex.group(3)
        game = get_game(cid)
        if not game or game.tipo != "Coordenadas" or not game.board:
            return
        st = game.board.state
        if st.fase_actual != "Adivinando" or numero != st.numero_pista:
            await callback.answer("Esa pista ya fue resuelta.")
            return
        error = await resolver_intento(bot, game, callback.from_user.id, coord)
        if error:
            await callback.answer(error, show_alert=True)
            return
        try:
            await bot.edit_message_reply_markup(cid, callback.message.message_id, reply_markup=None)
        except Exception:
            pass
    except Exception as e:
        await bot.send_message(ADMIN[0], f"callback_adivinar (Coordenadas) error: {e}")
        await bot.send_message(ADMIN[0], callback.data)


async def resolver_intento(bot, game, uid, coord):
    """Resuelve el intento de adivinar. Devuelve un mensaje de error o None."""
    st = game.board.state
    coord = coord.upper()
    if st.fase_actual != "Adivinando":
        return "Ahora no hay ninguna pista para adivinar."
    if uid not in game.playerlist:
        return "No estás en esta partida."
    if st.active_player.uid == uid:
        return "No podés adivinar tu propia pista."
    if coord not in game.board.todas_las_coordenadas():
        return "Esa coordenada no existe en la grilla."
    if coord in game.board.aciertos():
        return "Esa coordenada ya está resuelta."

    dador = st.active_player
    adivino = game.playerlist[uid]
    carta = st.carta_elegida
    acierto = coord == carta
    st.resueltas[carta] = {
        "resultado": "acierto" if acierto else "fallo",
        "pista": st.pista_actual,
        "jugador": nombre(dador),
    }
    st.pistas_usadas.append(normalizar(st.pista_actual))
    dador.mano.remove(carta)
    if acierto:
        game.history.append("{} dio «{}» — {} acertó {}".format(nombre(dador), st.pista_actual, nombre(adivino), coord))
    else:
        # No se revela cuál era la carta
        game.history.append("{} dio «{}» — {} dijo {} y falló".format(nombre(dador), st.pista_actual, nombre(adivino), coord))

    if acierto:
        texto = "✅ *¡Correcto!* {} eligió *{}*: {}.".format(
            nombre(adivino), coord, game.board.describir_coordenada(carta))
    else:
        game.board.discards.append(carta)
        texto = ("❌ *Fallaron.* {} eligió *{}*, pero no era esa. La carta se descarta sin revelarse "
                 "y la pista «{}» queda anotada: no se puede volver a usar.").format(
            nombre(adivino), coord, st.pista_actual)
    st.fase_actual = "Resolviendo"
    st.pista_actual = None
    await bot.send_message(game.cid, texto, parse_mode=ParseMode.MARKDOWN)

    if game.board.cartas:
        dador.mano.append(game.board.cartas.pop())
    await enviar_mano(bot, game, dador)
    await enviar_tablero(bot, game)

    st.player_counter = (st.player_counter + 1) % len(game.player_sequence)
    await iniciar_turno(bot, game)
    return None


async def finalizar_juego(bot, game):
    st = game.board.state
    st.fase_actual = "Finalizado"
    st.active_player = None
    total = len(game.board.todas_las_coordenadas())
    aciertos = len(game.board.aciertos())
    await save(bot, game.cid)

    porcentaje = aciertos / total if total else 0
    if porcentaje == 1:
        calificacion = "🏆 ¡Perfecto! Acertaron todas."
    elif porcentaje >= 0.8:
        calificacion = "🥇 ¡Excelente equipo!"
    elif porcentaje >= 0.6:
        calificacion = "🥈 Muy bien."
    elif porcentaje >= 0.4:
        calificacion = "🥉 Nada mal."
    else:
        calificacion = "🤔 Hay que sintonizar mejor..."

    await bot.send_message(
        game.cid,
        "🏁 *¡Terminó la partida!*\n\nAcertaron *{}* de *{}* coordenadas.\n{}".format(aciertos, total, calificacion),
        parse_mode=ParseMode.MARKDOWN,
    )
    await enviar_tablero(bot, game)
    await simple_choose_buttons(
        bot, game.cid, 1, game.cid, "chooseendCRD", "¿Quieren seguir jugando?",
        {"Nuevo": "Nueva partida con nuevos jugadores", "Mismos": "Misma partida, mismos jugadores"},
    )


async def callback_finish_game_buttons_crd(update: Update, context: CallbackContext):
    bot = context.bot
    callback = update.callback_query
    try:
        regex = re.search(r"(-[0-9]*)\*chooseendCRD\*(.*)\*([0-9]*)", callback.data)
        cid, opcion = int(regex.group(1)), regex.group(2)
        game = get_game(cid)
        if not game or game.tipo != "Coordenadas" or not game.board or game.board.state.fase_actual != "Finalizado":
            return
        try:
            await bot.edit_message_text(f"Has elegido: {opcion}", cid, callback.message.message_id)
        except Exception:
            pass

        players = game.playerlist.copy()
        new_game = Game(cid, callback.from_user.id, game.groupName, game.tipo, game.modo)
        GamesController.games[cid] = new_game

        if opcion == "Nuevo":
            await save(bot, cid)
            await bot.send_message(
                cid,
                "Cada jugador puede unirse con /join. El iniciador puede escribir /startgame cuando todos estén listos.",
            )
            return

        for player in players.values():
            player.mano = []
        new_game.playerlist = players
        new_game.create_board()
        await init_game(bot, new_game)
    except Exception as e:
        await bot.send_message(ADMIN[0], f"callback_finish_game_buttons_crd error: {e}")
        await bot.send_message(ADMIN[0], callback.data)
