#!/usr/bin/env python
# -*- coding: utf-8 -*-
# Flujo de Telegram de Carrera de Bichos: apuestas en serpiente, aportes secretos al
# mazo y la carrera transmitida en vivo editando un mensaje carta por carta.

import asyncio
import logging as log
import re

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.constants import ParseMode
from telegram.ext import CallbackContext

from Utils import get_game, save, player_call
from Utils.animacion import lanzar, en_curso, enviar, editar, enviar_foto, editar_foto
from Constants.Config import ADMIN
from CarreraBichos.Boardgamebox.Game import Game
from CarreraBichos.Boardgamebox.State import Bicho
from CarreraBichos.Constants.Cartas import (
    ORDEN_BICHOS, CANTIDAD_CARRERAS, DINERO_INICIAL, MANO_INICIAL, PAUSA_CARTA, APUESTAS_ESPECIALES,
    MULTA_FUERTE, MULTIPLICADOR_FINAL, carta_txt, bicho_txt, mano_txt, RECORDATORIO_CARTAS, AYUDA_CARTAS,
)
import CarreraBichos.Motor as M
import CarreraBichos.render as R
import CarreraBichos.repeticion as RP

import GamesController

logger = log.getLogger(__name__)

TIPO = "CarreraBichos"
GUARDAR_CADA = 6


def clave_tarea(cid):
    return "CB-{}".format(cid)


def teclado(cid, comando, uid, opciones, columnas=1):
    filas, fila = [], []
    for clave, texto in opciones.items():
        fila.append(InlineKeyboardButton(texto, callback_data="{}*{}*{}*{}".format(cid, comando, clave, uid)))
        if len(fila) == columnas:
            filas.append(fila)
            fila = []
    if fila:
        filas.append(fila)
    return InlineKeyboardMarkup(filas)


def destino_privado(game, uid):
    return ADMIN[0] if game.is_debugging else uid


def es_actor_valido(game, actor_uid, uid_esperado):
    return actor_uid == uid_esperado or (game.is_debugging and actor_uid == ADMIN[0])


def _parse(callback_data, comando):
    regex = re.search(r"(-[0-9]*)\*" + comando + r"\*(.*)\*([0-9]*)", callback_data)
    if not regex:
        return None, None, None
    return int(regex.group(1)), regex.group(2), int(regex.group(3))


def _juego(cid):
    game = get_game(cid)
    if not game or game.tipo != TIPO or not game.board:
        return None
    return game


def _sigue_vigente(game):
    """False si la partida se borró o se reemplazó mientras corría una tarea."""
    return GamesController.games.get(game.cid) is game


async def _responder(callback, texto=None):
    try:
        await callback.answer(texto)
    except Exception:
        pass


# ---------------------------------------------------------------------------
# Inicio
# ---------------------------------------------------------------------------

async def init_game(bot, game):
    try:
        game.shuffle_player_sequence()
        for p in game.player_sequence:
            p.dinero = DINERO_INICIAL
            p.mano = [M.carta_al_azar() for _ in range(MANO_INICIAL)]
            p.apuestas = []
        await bot.send_message(
            game.cid,
            "🏟️ *¡Bienvenidos a la Carrera de Bichos!*\n\n"
            "{}\n\n"
            "Cada uno arranca con *${}*. Se corren *{} carreras*: antes de cada una apuestan, "
            "meten en secreto una carta al mazo y después... ¡a gritar frente a la pantalla! 📺\n"
            "Usá /rules para el reglamento y /info para ver tu mano.".format(
                "\n".join(bicho_txt(b) for b in ORDEN_BICHOS), DINERO_INICIAL, CANTIDAD_CARRERAS),
            parse_mode=ParseMode.MARKDOWN
        )
        await iniciar_apuestas(bot, game)
    except Exception as e:
        logger.error("CB init_game error: %s", e)
        await bot.send_message(ADMIN[0], "CB init_game error: {}".format(e))
        raise


def _primer_apostador(game):
    st = game.board.state
    seq = game.player_sequence
    if st.carrera == 1 or st.primer_apostador_uid is None:
        return seq[0]
    # El que tiene menos plata elige primero (desempata el que sigue al anterior).
    previo = game.playerlist.get(st.primer_apostador_uid)
    i0 = (seq.index(previo) + 1) % len(seq) if previo in seq else 0
    rotada = seq[i0:] + seq[:i0]
    minimo = min(p.dinero for p in seq)
    return [p for p in rotada if p.dinero == minimo][0]


async def iniciar_apuestas(bot, game):
    st = game.board.state
    st.fase_actual = "Apuestas"
    st.bichos = [Bicho(b) for b in ORDEN_BICHOS]
    st.podio = []
    st.aportes = {}
    st.mazo_base = M.armar_mazo_base()
    M.preparar_apuestas(st)
    for p in game.player_sequence:
        p.apuestas = []
        p.aporto = False
        p.preferencias = []
        p.pref_pendiente = None

    primero = _primer_apostador(game)
    st.primer_apostador_uid = primero.uid
    seq = game.player_sequence
    i0 = seq.index(primero)
    ida = seq[i0:] + seq[:i0]
    st.orden_apuestas = []
    for r in range(game.apuestas_por_jugador()):
        st.orden_apuestas += [p.uid for p in (ida if r % 2 == 0 else list(reversed(ida)))]
    st.apuesta_idx = 0
    st.boleto_pendiente = None

    pregunta = APUESTAS_ESPECIALES[st.especial][0]
    final = st.carrera == CANTIDAD_CARRERAS
    texto = "🎟️ *Carrera {}/{} — ¡Hagan sus apuestas!*{}\n\n".format(
        st.carrera, CANTIDAD_CARRERAS, "\n🔥🔥 *CARRERA FINAL: todo paga x{}* 🔥🔥".format(MULTIPLICADOR_FINAL) if final else "")
    texto += "🃏 *Mazo base (público)* — {} cartas:\n{}\n".format(
        len(st.mazo_base), M.mazo_por_bicho_txt(st.mazo_base))
    texto += "_(+ una carta secreta de cada jugador)_\n{}\n\n".format(RECORDATORIO_CARTAS)
    texto += "❓ *Apuesta especial:* {}\n\n".format(pregunta)
    texto += "Cada uno toma {} boletos. Normal: si pierde, $0. 🔥 Fuerte: cobra doble, si pierde paga ${}.".format(
        game.apuestas_por_jugador(), MULTA_FUERTE)
    texto += "\n\n🎯 *¿No querés esperar tu turno?* Usá /programar y elegí tus boletos de antemano " \
             "(1°, 2° y 3° opción): se compran solos cuando te toque."
    await enviar(bot, game.cid, texto)
    await enviar_manos(bot, game)
    await pedir_apuesta(bot, game)


async def enviar_manos(bot, game):
    """Manda a cada jugador por privado sus cartas, para apostar sabiendo qué puede meter al mazo."""
    st = game.board.state
    sin_privado = []
    for p in game.player_sequence:
        texto = "🏟️ *{}* — carrera {}/{}\n💰 Tenés *${}*\n\n🃏 *Tu mano:*\n{}\n\n{}".format(
            game.groupName, st.carrera, CANTIDAD_CARRERAS, p.dinero, mano_txt(p.mano), RECORDATORIO_CARTAS)
        texto += "\n\n🎯 Podés pre-elegir tus boletos (1°, 2°, 3° opción) y se toman solos cuando te toque. " \
                 "También con /programar."
        markup = teclado(game.cid, "prefCB", p.uid, {"OPEN:{}".format(st.carrera): "🎯 Pre-elegir mis boletos"})
        try:
            await bot.send_message(destino_privado(game, p.uid), texto, parse_mode=ParseMode.MARKDOWN,
                                   reply_markup=markup)
        except Exception as e:
            logger.warning("CB enviar_manos: %s", e)
            sin_privado.append(p)
    if sin_privado:
        await enviar(bot, game.cid,
                     "{} no puedo mandarte tu mano por privado. Abrí el chat con el bot, tocá Start y usá /info.".format(
                         ", ".join(player_call(p) for p in sin_privado)))


def _tablon(game):
    st = game.board.state
    lineas = []
    for b in ORDEN_BICHOS:
        g, pd = st.boletos.get("G_" + b, []), st.boletos.get("P_" + b, [])
        lineas.append("{}  🏆 {}   🥈 {}".format(
            bicho_txt(b),
            "${}".format(g[0]) if g else "agotado",
            "${}".format(pd[0]) if pd else "agotado"))
    si, no = st.boletos.get("SI", []), st.boletos.get("NO", [])
    lineas.append("❓ SÍ {}   NO {}".format("${}".format(si[0]) if si else "agotado",
                                         "${}".format(no[0]) if no else "agotado"))
    return "\n".join(lineas)


def _preferencia_disponible(st, jugador):
    """Primera preferencia del jugador cuyo boleto sigue disponible pagando al menos
    el nivel que eligió, o None."""
    for pref in getattr(jugador, "preferencias", None) or []:
        pila = st.boletos.get(pref["t"])
        if pila and pila[0] >= pref.get("min", 0):
            return pref
    return None


async def _apostar(bot, game, jugador, clave, fuerte, message_id=None, automatico=False):
    """Le da el boleto al jugador y pasa al siguiente turno (o a los aportes)."""
    st = game.board.state
    pago = st.boletos[clave].pop(0)
    jugador.apuestas.append({"t": clave, "pago": pago, "fuerte": fuerte})
    texto = "{} {} apuesta {}{} (paga ${}){}".format(
        "🎯" if automatico else "✅", jugador.name, M.boleto_txt(game, clave), " 🔥 FUERTE" if fuerte else "", pago,
        " — _pre-elegido_" if automatico else "")
    if message_id is None or not await editar(bot, game.cid, message_id, texto):
        await enviar(bot, game.cid, texto)
    st.apuesta_idx += 1
    if st.apuesta_idx < len(st.orden_apuestas):
        await pedir_apuesta(bot, game)
        return
    await iniciar_aportes(bot, game)


async def pedir_apuesta(bot, game):
    st = game.board.state
    uid = st.orden_apuestas[st.apuesta_idx]
    jugador = game.playerlist[uid]
    pref = _preferencia_disponible(st, jugador)
    if pref is not None:
        jugador.preferencias.remove(pref)
        st.apuesta_msg_id = None
        await _apostar(bot, game, jugador, pref["t"], pref["fuerte"], automatico=True)
        return
    # Un renglón por bicho (Ganador y Podio) y al final la apuesta especial.
    filas = []
    for grupo in [["G_" + b, "P_" + b] for b in ORDEN_BICHOS] + [["SI", "NO"]]:
        fila = [InlineKeyboardButton(M.boleto_boton(c, st.boletos[c][0]),
                                     callback_data="{}*betCB*{}*{}".format(game.cid, c, uid))
                for c in grupo if st.boletos.get(c)]
        if fila:
            filas.append(fila)
    texto = "🎟️ *Boletos disponibles*\n{}\n\n👉 {} elige su boleto ({}/{}) — tenés ${}".format(
        _tablon(game), player_call(jugador),
        sum(1 for u in st.orden_apuestas[:st.apuesta_idx + 1] if u == uid), game.apuestas_por_jugador(),
        jugador.dinero)
    if jugador.apuestas:
        texto += "\n🎫 Tus boletos: {}".format(", ".join(
            "{}{} (paga ${})".format(M.boleto_txt(game, a["t"]), " 🔥" if a["fuerte"] else "", a["pago"])
            for a in jugador.apuestas))
    texto += "\n\n💡 Los demás pueden usar /programar para dejar elegidos sus boletos."
    msg = await enviar(bot, game.cid, texto, reply_markup=InlineKeyboardMarkup(filas))
    st.apuesta_msg_id = msg.message_id if msg else None
    await save(bot, game.cid)


async def preguntar_modo(bot, game, message_id):
    st = game.board.state
    uid = st.orden_apuestas[st.apuesta_idx]
    jugador = game.playerlist[uid]
    clave = st.boleto_pendiente
    pago = st.boletos[clave][0]
    mult = MULTIPLICADOR_FINAL if st.carrera == CANTIDAD_CARRERAS else 1
    texto = "{} eligió *{}*.\n¿Cómo la jugás?".format(jugador.name, M.boleto_txt(game, clave))
    opciones = {
        "N": "🙂 Normal: gana ${}".format(pago * mult),
        "F": "🔥 Fuerte: gana ${} / pierde ${}".format(pago * 2 * mult, MULTA_FUERTE * mult),
        "X": "↩️ Elegir otro",
    }
    markup = teclado(game.cid, "modCB", uid, opciones)
    if message_id is None or not await editar(bot, game.cid, message_id, texto, reply_markup=markup):
        await enviar(bot, game.cid, texto, reply_markup=markup)


async def callback_boleto(update: Update, context: CallbackContext):
    bot = context.bot
    callback = update.callback_query
    try:
        cid, clave, uid = _parse(callback.data, "betCB")
        game = _juego(cid)
        if not game:
            return await _responder(callback)
        st = game.board.state
        if (st.fase_actual != "Apuestas" or st.boleto_pendiente is not None
                or st.orden_apuestas[st.apuesta_idx] != uid or not st.boletos.get(clave)):
            return await _responder(callback, "Ese boleto ya no está disponible.")
        if not es_actor_valido(game, callback.from_user.id, uid):
            return await _responder(callback, "No es tu turno de apostar.")
        await _responder(callback)
        st.boleto_pendiente = clave
        await save(bot, cid)
        await preguntar_modo(bot, game, callback.message.message_id)
    except Exception as e:
        await bot.send_message(ADMIN[0], "CB callback_boleto error: {}".format(e))


async def callback_modo(update: Update, context: CallbackContext):
    bot = context.bot
    callback = update.callback_query
    try:
        cid, modo, uid = _parse(callback.data, "modCB")
        game = _juego(cid)
        if not game:
            return await _responder(callback)
        st = game.board.state
        clave = st.boleto_pendiente
        if (st.fase_actual != "Apuestas" or clave is None or st.orden_apuestas[st.apuesta_idx] != uid
                or modo not in ("N", "F", "X")):
            return await _responder(callback, "Ese botón ya no vale.")
        if not es_actor_valido(game, callback.from_user.id, uid):
            return await _responder(callback, "No es tu turno de apostar.")
        await _responder(callback)

        jugador = game.playerlist[uid]
        st.boleto_pendiente = None
        if modo == "X" or not st.boletos.get(clave):
            await editar(bot, cid, callback.message.message_id, "↩️ {} vuelve a elegir.".format(jugador.name), parse_mode=None)
            await pedir_apuesta(bot, game)
            return

        await _apostar(bot, game, jugador, clave, modo == "F", callback.message.message_id)
    except Exception as e:
        await bot.send_message(ADMIN[0], "CB callback_modo error: {}".format(e))


# ---------------------------------------------------------------------------
# Preferencias: boletos pre-elegidos por privado
# ---------------------------------------------------------------------------

MAX_PREFERENCIAS = 3
ORDINALES = ["1°", "2°", "3°", "4°", "5°"]


def _pref_txt(game, pref):
    return "{} (${} o más)".format(M.boleto_txt(game, pref["t"]), pref.get("min", 0))


def _niveles(pila):
    """Pagos distintos que quedan en una pila, de mayor a menor."""
    return sorted(set(pila), reverse=True)


def _texto_preferencias(game, jugador):
    st = game.board.state
    prefs = getattr(jugador, "preferencias", None) or []
    restantes = sum(1 for u in st.orden_apuestas[st.apuesta_idx:] if u == jugador.uid)
    texto = "🎯 *Pre-elegir boletos* — {} · carrera {}/{}\n\n".format(game.groupName, st.carrera, CANTIDAD_CARRERAS)
    texto += "Elegí boleto y nivel de pago: el actual o uno de los siguientes, por si cuando te toque " \
             "ya se lo llevaron. Se toma sola tu primera opción que siga disponible pagando *ese nivel o más*; " \
             "si no queda ninguna, elegís a mano como siempre.\n"
    texto += "❓ Especial: {}\n\n".format(APUESTAS_ESPECIALES[st.especial][0])
    texto += "*Tus preferencias:*\n"
    if prefs:
        texto += "\n".join("{} {}{}".format(ORDINALES[i], _pref_txt(game, pr), " 🔥" if pr["fuerte"] else "")
                           for i, pr in enumerate(prefs))
    else:
        texto += "_(ninguna)_"
    texto += "\n\nTe quedan {} boleto(s) por tomar en esta carrera.".format(restantes)
    return texto


async def _mostrar_editor(bot, game, jugador, chat_id, message_id, aviso=None):
    texto, markup = await _armar_editor(game, jugador, aviso)
    if message_id is None or not await editar(bot, chat_id, message_id, texto, reply_markup=markup):
        await enviar(bot, chat_id, texto, reply_markup=markup)


async def _armar_editor(game, jugador, aviso=None):
    st = game.board.state
    prefs = jugador.preferencias
    carrera = st.carrera
    texto = _texto_preferencias(game, jugador)
    if aviso:
        texto += "\n\n" + aviso
    opciones = {}
    if jugador.pref_pendiente is not None:
        texto += "\n\n¿Cómo jugás *{}*?".format(_pref_txt(game, jugador.pref_pendiente))
        opciones["MOD:{}:N".format(carrera)] = "🙂 Normal"
        opciones["MOD:{}:F".format(carrera)] = "🔥 Fuerte (paga ${} si pierde)".format(MULTA_FUERTE)
        opciones["CAN:{}".format(carrera)] = "↩️ Cancelar"
        markup = teclado(game.cid, "prefCB", jugador.uid, opciones)
    else:
        elegidas = {(pr["t"], pr.get("min", 0)) for pr in prefs}
        filas = []

        def boton(clave_cb, texto_boton):
            return InlineKeyboardButton(texto_boton, callback_data="{}*prefCB*{}*{}".format(
                game.cid, clave_cb, jugador.uid))

        if len(prefs) < MAX_PREFERENCIAS:
            texto += ("\n\nElegí tu {} opción (por bicho: 🏆 Ganador y 🥈 Podio; al final la especial. "
                      "El primer botón de cada fila es el pago actual):").format(ORDINALES[len(prefs)])
            claves = [pref + b for b in ORDEN_BICHOS for pref in ("G_", "P_")] + ["SI", "NO"]
            for clave in claves:
                fila = [boton("ADD:{}:{}:{}".format(carrera, clave, nivel), M.boleto_boton(clave, nivel))
                        for nivel in _niveles(st.boletos.get(clave, [])) if (clave, nivel) not in elegidas]
                if fila:
                    filas.append(fila)
        cierre = []
        if prefs:
            cierre.append(boton("DEL:{}".format(carrera), "🗑️ Borrar todas"))
        cierre.append(boton("OK:{}".format(carrera), "✅ Listo"))
        filas.append(cierre)
        markup = InlineKeyboardMarkup(filas)
    return texto, markup


def _asegurar_campos_pref(jugador):
    """Partidas guardadas antes de las preferencias no tienen estos campos."""
    if not hasattr(jugador, "preferencias"):
        jugador.preferencias = []
    if not hasattr(jugador, "pref_pendiente"):
        jugador.pref_pendiente = None


async def command_programar(update: Update, context: CallbackContext):
    """/programar: abre por privado el editor para pre-elegir boletos.
    Sirve en el grupo de la partida o en el privado con el bot."""
    bot = context.bot
    chat, uid = update.effective_chat, update.effective_user.id
    if chat.type == "private":
        juegos = [g for g in list(GamesController.games.values())
                  if g and getattr(g, "tipo", None) == TIPO and g.board and uid in g.playerlist
                  and g.board.state.fase_actual == "Apuestas"]
        if not juegos:
            await bot.send_message(chat.id, "No encontré ninguna Carrera de Bichos tuya en apuestas. "
                                            "Probá usando /programar en el grupo de la partida.")
            return
    else:
        game = _juego(chat.id)
        if not game:
            return
        if uid not in game.playerlist and not (game.is_debugging and uid == ADMIN[0]):
            await enviar(bot, chat.id, "No estás jugando esta Carrera de Bichos.", parse_mode=None)
            return
        if game.board.state.fase_actual != "Apuestas":
            await enviar(bot, chat.id, "🎯 Los boletos se pre-eligen durante la fase de apuestas.", parse_mode=None)
            return
        juegos = [game]
    for game in juegos:
        jugador = game.playerlist.get(uid)
        if jugador is None:  # admin en modo debug: edita las del jugador que tiene el turno
            jugador = game.playerlist[game.board.state.orden_apuestas[game.board.state.apuesta_idx]]
        _asegurar_campos_pref(jugador)
        try:
            await _mostrar_editor_privado(bot, game, jugador)
        except Exception as e:
            logger.warning("CB /programar: %s", e)
            await enviar(bot, game.cid, "{} no puedo escribirte por privado. Abrí el chat con el bot, tocá Start "
                                        "y probá de nuevo con /programar.".format(player_call(jugador)))
            continue
        if chat.type != "private":
            await enviar(bot, chat.id, "🎯 {}, te mandé por privado el editor de boletos.".format(jugador.name),
                         parse_mode=None)


async def _mostrar_editor_privado(bot, game, jugador):
    """Manda el editor como mensaje nuevo; lanza excepción si el privado falla."""
    jugador.pref_pendiente = None
    texto_y_markup = await _armar_editor(game, jugador)
    await bot.send_message(destino_privado(game, jugador.uid), texto_y_markup[0], parse_mode=ParseMode.MARKDOWN,
                           reply_markup=texto_y_markup[1])


async def callback_preferencias(update: Update, context: CallbackContext):
    bot = context.bot
    callback = update.callback_query
    try:
        cid, clave, uid = _parse(callback.data, "prefCB")
        game = _juego(cid)
        partes = (clave or "").split(":")
        st = game.board.state if game else None
        if (not game or st.fase_actual != "Apuestas" or len(partes) < 2
                or not partes[1].isdigit() or int(partes[1]) != st.carrera):
            return await _responder(callback, "Las apuestas de esa carrera ya cerraron.")
        if not es_actor_valido(game, callback.from_user.id, uid):
            return await _responder(callback)
        jugador = game.playerlist.get(uid)
        if not jugador:
            return await _responder(callback)
        _asegurar_campos_pref(jugador)
        await _responder(callback)

        accion = partes[0]
        chat_id, message_id = callback.message.chat_id, callback.message.message_id
        aviso = None
        if accion == "ADD" and len(partes) == 4 and partes[3].isdigit():
            boleto, nivel = partes[2], int(partes[3])
            if (nivel in st.boletos.get(boleto, []) and len(jugador.preferencias) < MAX_PREFERENCIAS
                    and (boleto, nivel) not in {(pr["t"], pr.get("min", 0)) for pr in jugador.preferencias}):
                jugador.pref_pendiente = {"t": boleto, "min": nivel}
        elif accion == "MOD" and len(partes) == 3 and jugador.pref_pendiente is not None:
            if len(jugador.preferencias) < MAX_PREFERENCIAS:
                pend = jugador.pref_pendiente
                jugador.preferencias.append({"t": pend["t"], "min": pend["min"], "fuerte": partes[2] == "F"})
            jugador.pref_pendiente = None
        elif accion == "CAN":
            jugador.pref_pendiente = None
        elif accion == "DEL":
            jugador.preferencias = []
            jugador.pref_pendiente = None
        elif accion == "OK":
            jugador.pref_pendiente = None
            await editar(bot, chat_id, message_id, _texto_preferencias(game, jugador) + "\n\n✅ Guardado.")
            await save(bot, cid)
            await _aplicar_si_es_su_turno(bot, game, jugador)
            return
        await save(bot, cid)
        await _mostrar_editor(bot, game, jugador, chat_id, message_id, aviso)
    except Exception as e:
        await bot.send_message(ADMIN[0], "CB callback_preferencias error: {}".format(e))


async def _aplicar_si_es_su_turno(bot, game, jugador):
    """Si el jugador ya estaba esperando para elegir, usa sus preferencias en el acto."""
    st = game.board.state
    if (st.fase_actual != "Apuestas" or st.boleto_pendiente is not None
            or st.apuesta_idx >= len(st.orden_apuestas) or st.orden_apuestas[st.apuesta_idx] != jugador.uid):
        return
    pref = _preferencia_disponible(st, jugador)
    if pref is None:
        return
    jugador.preferencias.remove(pref)
    message_id, st.apuesta_msg_id = st.apuesta_msg_id, None
    await _apostar(bot, game, jugador, pref["t"], pref["fuerte"], message_id, automatico=True)


# ---------------------------------------------------------------------------
# Aportes secretos al mazo
# ---------------------------------------------------------------------------

async def iniciar_aportes(bot, game):
    st = game.board.state
    st.fase_actual = "Aportes"
    resumen = "\n".join("• *{}*: {}".format(
        p.name, ", ".join(M.boleto_boton(a["t"], a["pago"]) + ("🔥" if a["fuerte"] else "") for a in p.apuestas))
        for p in game.player_sequence)
    await enviar(bot, game.cid,
                 "📋 *Apuestas cerradas*\n{}\n\n🤫 Ahora cada uno mete *en secreto* una carta de su mano al "
                 "mazo. ¡Revisen el privado!".format(resumen))
    await save(bot, game.cid)
    for p in game.player_sequence:
        await pedir_aporte(bot, game, p)


async def pedir_aporte(bot, game, jugador):
    st = game.board.state
    opciones = {str(i): carta_txt(c) for i, c in enumerate(jugador.mano)}
    apuestas = ", ".join(M.boleto_boton(a["t"], a["pago"]) + ("🔥" if a["fuerte"] else "") for a in jugador.apuestas)
    texto = "🏟️ *{}* — carrera {}\nTus apuestas: {}\n\n🃏 *Tu mano:*\n{}\n\n🤫 ¿Qué carta metés en el mazo?\n{}".format(
        game.groupName, st.carrera, apuestas or "-", mano_txt(jugador.mano), RECORDATORIO_CARTAS)
    try:
        await bot.send_message(destino_privado(game, jugador.uid), texto, parse_mode=ParseMode.MARKDOWN,
                               reply_markup=teclado(game.cid, "aporCB", jugador.uid, opciones))
    except Exception as e:
        logger.warning("CB pedir_aporte: %s", e)
        await enviar(bot, game.cid,
                     "{} no puedo escribirte por privado. Abrí el chat con el bot, tocá Start y usá /call.".format(
                         player_call(jugador)))


async def callback_aporte(update: Update, context: CallbackContext):
    bot = context.bot
    callback = update.callback_query
    try:
        cid, idx, uid = _parse(callback.data, "aporCB")
        game = _juego(cid)
        if not game or game.board.state.fase_actual != "Aportes":
            return await _responder(callback, "Ya no se pueden aportar cartas.")
        if not es_actor_valido(game, callback.from_user.id, uid):
            return await _responder(callback)
        st = game.board.state
        jugador = game.playerlist.get(uid)
        if not jugador or jugador.aporto or not idx.isdigit() or int(idx) >= len(jugador.mano):
            return await _responder(callback, "Ya aportaste tu carta.")
        await _responder(callback)

        carta = jugador.mano.pop(int(idx))
        st.aportes[str(uid)] = carta
        jugador.aporto = True
        await editar(bot, callback.message.chat_id, callback.message.message_id,
                     "🤫 Metiste *{}* en el mazo. ¡Que gane el mejor!".format(carta_txt(carta)))

        faltan = [p for p in game.player_sequence if not p.aporto]
        if faltan:
            await enviar(bot, cid, "🃏 {} ya metió su carta. Faltan: {}".format(
                jugador.name, ", ".join(p.name for p in faltan)), parse_mode=None)
            await save(bot, cid)
            return
        await largar(bot, game)
    except Exception as e:
        await bot.send_message(ADMIN[0], "CB callback_aporte error: {}".format(e))


# ---------------------------------------------------------------------------
# La carrera, en vivo
# ---------------------------------------------------------------------------

async def largar(bot, game):
    st = game.board.state
    M.preparar_carrera(st, list(st.aportes.values()))
    st.fase_actual = "Carrera"
    await save(bot, game.cid)
    lanzar(clave_tarea(game.cid), transmitir(bot, game))


MAX_CAPTION = 1000  # Telegram permite captions de hasta 1024 caracteres


class _Pantalla(object):
    """El mensaje de la transmisión: una imagen que se va reemplazando cuadro a cuadro,
    con el relato en el caption. Si la imagen falla, sigue en texto (pista dibujada
    con caracteres), como antes."""

    def __init__(self, bot, game):
        self.bot, self.game = bot, game
        self.con_imagen = True
        self.msg_es_foto = False

    async def _foto(self, **kw):
        if not self.con_imagen:
            return None
        try:
            return await asyncio.to_thread(R.render_cuadro, self.game, **kw)
        except Exception as e:
            logger.warning("CB render del cuadro falló, sigo en texto: %s", e)
            self.con_imagen = False
            return None

    async def mostrar(self, nuevo, cartas=None, eventos=None, titulo=None, grabar=True, **kw):
        """Manda (`nuevo`) o actualiza el cuadro. Devuelve False si no se pudo mandar."""
        st, cid = self.game.board.state, self.game.cid
        if grabar:
            RP.grabar(st, cartas=cartas, **kw)
        foto = await self._foto(cartas=cartas, **kw)
        if foto is not None:
            caption = M.cuadro_en_vivo(st, cartas, eventos, titulo, con_pista=False)[:MAX_CAPTION]
            if not nuevo and self.msg_es_foto:
                return await editar_foto(self.bot, cid, st.live_msg_id, foto, caption=caption)
            msg = await enviar_foto(self.bot, cid, foto, caption=caption)
            if msg is not None:
                st.live_msg_id, self.msg_es_foto = msg.message_id, True
                return True
            self.con_imagen = False
        texto = M.cuadro_en_vivo(st, cartas, eventos if foto is None else None, titulo)
        if not nuevo and not self.msg_es_foto and st.live_msg_id:
            return await editar(self.bot, cid, st.live_msg_id, texto)
        msg = await enviar(self.bot, cid, texto)
        if msg is None:
            return False
        st.live_msg_id, self.msg_es_foto = msg.message_id, False
        return True


async def transmitir(bot, game, retomar=False):
    st = game.board.state
    cid = game.cid
    reloj = asyncio.get_running_loop().time
    pantalla = _Pantalla(bot, game)
    try:
        titulo = "Carrera {}/{}".format(st.carrera, CANTIDAD_CARRERAS)
        if retomar:
            ok = await pantalla.mostrar(True, titulo="🔴 *SE RETOMA LA TRANSMISIÓN* — " + titulo, grabar=False,
                                        titular_fijo=("¡SE RETOMA LA TRANSMISIÓN!", (254, 202, 202)))
        else:
            RP.empezar(st, game)
            ok = await pantalla.mostrar(True, eventos=[],
                                        titulo="*{}* — los bichos se acomodan en la largada...".format(titulo),
                                        titular_fijo=("¡EN SUS MARCAS!", (253, 230, 138)))
        if not ok:
            raise RuntimeError("no se pudo enviar el mensaje de la carrera")

        if not retomar:
            for paso, cuenta in (("3️⃣ ...", "3"), ("2️⃣ ...", "2"),
                                 ("1️⃣ ... 🔥 se queman {} cartas boca abajo".format(len(st.quemadas)), "1"),
                                 ("🔫 *¡¡LARGARON!!*", "¡¡LARGARON!!")):
                await asyncio.sleep(1.5)
                await pantalla.mostrar(False, eventos=[], titulo="*{}* — {}".format(titulo, paso), cuenta=cuenta)
            await asyncio.sleep(1.0)

        desde_guardado = 0
        while not M.carrera_terminada(st):
            if not _sigue_vigente(game):
                return
            inicio = reloj()
            previas = R.instantanea(st)
            cartas, eventos = [], []
            for _ in range(M.cartas_por_cuadro(st)):
                if M.carrera_terminada(st):
                    break
                carta, ev = M.paso_de_carrera(st)
                cartas.append(carta)
                eventos += ev
            await pantalla.mostrar(False, cartas, eventos, previas=previas)
            desde_guardado += 1
            if desde_guardado >= GUARDAR_CADA:
                desde_guardado = 0
                await save(bot, cid)
            pausa = PAUSA_CARTA
            if any("🏁" in e for e in eventos):
                pausa += 1.8  # que se saboree el cruce de meta
            elif any("😱" in e for e in eventos):
                pausa += 0.6
            # La pausa cuenta desde que arrancó el cuadro: subir la imagen ya lleva su tiempo.
            await asyncio.sleep(max(0.5, pausa - (reloj() - inicio)))

        if not _sigue_vigente(game):
            return
        await pantalla.mostrar(False, eventos=st.ticker + ["🏁 *¡TERMINÓ LA CARRERA!*"],
                               titulo="🏁 *FINAL* — {}".format(titulo), final=True)
        RP.cerrar(st)
        await asyncio.sleep(1.5)
        await terminar_carrera(bot, game)
    except Exception as e:
        logger.exception("CB transmitir error")
        await bot.send_message(ADMIN[0], "CB transmitir error en {}: {}".format(cid, e))
        await enviar(bot, cid, "⚠️ Se cortó la transmisión. Usen /call para retomarla.", parse_mode=None)


async def terminar_carrera(bot, game):
    st = game.board.state
    if st.fase_actual != "Carrera":
        return
    st.fase_actual = "Pagos"

    podio = "\n".join("{} {}".format(M.MEDALLAS[i + 1], bicho_txt(b)) for i, b in enumerate(st.podio))
    pregunta = APUESTAS_ESPECIALES[st.especial][0]
    especial = "❓ {} → *{}*".format(pregunta, "SÍ" if M.especial_cumplida(st) else "NO")
    secretos = "\n".join("• {} metió {}".format(game.playerlist[int(u)].name, carta_txt(c))
                         for u, c in st.aportes.items() if int(u) in game.playerlist)
    pagos = M.pagar_apuestas(game)
    texto = ("🏆 *Resultado de la carrera {}* ({} cartas)\n{}\n\n{}\n\n🤫 *Las cartas secretas:*\n{}\n\n"
             "💰 *Pagos{}:*\n{}").format(
        st.carrera, st.reveladas, podio, especial, secretos,
        " (x{})".format(MULTIPLICADOR_FINAL) if st.carrera == CANTIDAD_CARRERAS else "", pagos)
    boton = None
    if RP.disponible(st):
        boton = InlineKeyboardMarkup([[InlineKeyboardButton(
            "🎬 Ver la repetición", callback_data="{}*repCB*{}*0".format(game.cid, st.carrera))]])
    await enviar(bot, game.cid, texto, reply_markup=boton)

    if st.carrera >= CANTIDAD_CARRERAS:
        await finalizar_juego(bot, game)
        return

    st.carrera += 1
    for p in game.player_sequence:
        while len(p.mano) < MANO_INICIAL:
            p.mano.append(M.carta_al_azar())
    await asyncio.sleep(2)
    await iniciar_apuestas(bot, game)


async def finalizar_juego(bot, game):
    st = game.board.state
    st.fase_actual = "Finalizado"
    maximo = max(p.dinero for p in game.player_sequence)
    ganadores = [p for p in game.player_sequence if p.dinero == maximo]
    st.ganadores_uids = [p.uid for p in ganadores]
    await save(bot, game.cid)
    tabla = "\n".join("{}. {} — ${}".format(i + 1, p.name, p.dinero)
                      for i, p in enumerate(sorted(game.player_sequence, key=lambda p: -p.dinero)))
    await enviar(bot, game.cid, "💰🏆 *¡{} {} la Carrera de Bichos con ${}!*\n\n{}".format(
        " y ".join(p.name for p in ganadores), "ganan" if len(ganadores) > 1 else "gana", maximo, tabla))
    await bot.send_message(
        game.cid, "¿Quieren seguir jugando?",
        reply_markup=teclado(game.cid, "chooseendCB", 1, {
            "Nuevo": "Nueva partida con nuevos jugadores",
            "Mismos": "Misma partida, mismos jugadores",
        })
    )


async def callback_finish_game_buttons_cb(update: Update, context: CallbackContext):
    bot = context.bot
    callback = update.callback_query
    try:
        cid, opcion, uid = _parse(callback.data, "chooseendCB")
        game = get_game(cid)
        if not game or game.tipo != TIPO or not game.board or game.board.state.fase_actual != "Finalizado":
            return await _responder(callback)
        await _responder(callback)
        await editar(bot, cid, callback.message.message_id, "Has elegido: {}".format(opcion), parse_mode=None)

        groupName, tipo, modo = game.groupName, game.tipo, game.modo
        players = game.playerlist.copy()
        new_game = Game(cid, callback.from_user.id, groupName, tipo, modo)
        GamesController.games[cid] = new_game

        if opcion == "Nuevo":
            await bot.send_message(
                cid, "Cada jugador puede unirse con /join. El iniciador puede escribir /startgame cuando todos estén listos.")
            await save(bot, cid)
            return

        for uid_p, p in players.items():
            new_game.add_player(uid_p, p.name)
        new_game.create_board()
        await init_game(bot, new_game)
    except Exception as e:
        await bot.send_message(ADMIN[0], "CB callback_finish_game_buttons_cb error: {}".format(e))


# ---------------------------------------------------------------------------
# Recordatorio (/call)
# ---------------------------------------------------------------------------

async def recordar(bot, game):
    st = game.board.state
    fase = st.fase_actual
    if fase == "Apuestas":
        if st.boleto_pendiente is not None:
            await preguntar_modo(bot, game, None)
        else:
            await pedir_apuesta(bot, game)
    elif fase == "Aportes":
        faltan = [p for p in game.player_sequence if not p.aporto]
        await enviar(bot, game.cid, "⏳ Falta que metan su carta secreta: {}".format(
            ", ".join(player_call(p) for p in faltan)))
        for p in faltan:
            await pedir_aporte(bot, game, p)
    elif fase == "Carrera":
        if en_curso(clave_tarea(game.cid)):
            await enviar(bot, game.cid, "📺 ¡La carrera está en vivo! Miren el mensaje de la transmisión.", parse_mode=None)
        else:
            lanzar(clave_tarea(game.cid), transmitir(bot, game, retomar=True))
    elif fase == "Pagos":
        # Se cortó entre el final de la carrera y las apuestas siguientes.
        st.fase_actual = "Carrera"
        await terminar_carrera(bot, game)


async def command_cartas(update: Update, context: CallbackContext):
    """/cartas: qué hace cada carta de Carrera de Bichos (sirve en el grupo y en privado)."""
    await context.bot.send_message(update.effective_chat.id, "🃏 *Cartas de Carrera de Bichos*\n\n" + AYUDA_CARTAS,
                                   parse_mode=ParseMode.MARKDOWN)


# ---------------------------------------------------------------------------
# Repetición en video de la última carrera
# ---------------------------------------------------------------------------

_armando_repeticion = set()  # cids con un video en preparación


async def mandar_repeticion(bot, game):
    """Manda el video de la última carrera (lo arma la primera vez y después reusa el file_id)."""
    st, cid = game.board.state, game.cid
    rep = RP.disponible(st)
    if not rep:
        await enviar(bot, cid, "🎬 Todavía no hay ninguna carrera terminada para repetir.", parse_mode=None)
        return
    if cid in _armando_repeticion:
        return
    caption = "🎬 *Repetición* — carrera {}/{}".format(rep["carrera"], CANTIDAD_CARRERAS)
    file_id = getattr(st, "repeticion_file_id", None)
    if file_id:  # ya se subió: Telegram lo reenvía al instante
        try:
            await _enviar_video(bot, cid, file_id, getattr(st, "repeticion_formato", "mp4"), caption)
            return
        except Exception as e:
            logger.warning("CB repetición con file_id: %s", e)
    _armando_repeticion.add(cid)
    aviso = await enviar(bot, cid, "🎬 Preparando la repetición de la carrera {}...".format(rep["carrera"]),
                         parse_mode=None)
    try:
        datos, formato = await asyncio.to_thread(RP.armar_video, rep)
        msg = await _enviar_video(bot, cid, datos, formato, caption,
                                  nombre="carrera_{}.{}".format(rep["carrera"], formato))
        media = msg.video if formato == "mp4" else msg.animation
        # Sólo se guarda si sigue siendo la misma carrera (no terminó otra mientras tanto).
        if media is not None and RP.disponible(st) is rep:
            st.repeticion_file_id, st.repeticion_formato = media.file_id, formato
            await save(bot, cid)
    except Exception as e:
        logger.exception("CB repetición")
        await enviar(bot, cid, "⚠️ No pude armar la repetición: {}".format(e), parse_mode=None)
    finally:
        _armando_repeticion.discard(cid)
        if aviso is not None:
            try:
                await bot.delete_message(cid, aviso.message_id)
            except Exception:
                pass


async def _enviar_video(bot, cid, video, formato, caption, nombre=None):
    """`video` son los bytes o un file_id ya subido."""
    if formato == "mp4":
        return await bot.send_video(cid, video=video, filename=nombre, caption=caption,
                                    parse_mode=ParseMode.MARKDOWN, width=R.W, height=R.H,
                                    supports_streaming=True, read_timeout=120, write_timeout=120)
    return await bot.send_animation(cid, animation=video, filename=nombre, caption=caption,
                                    parse_mode=ParseMode.MARKDOWN, read_timeout=120, write_timeout=120)


async def callback_repeticion(update: Update, context: CallbackContext):
    callback = update.callback_query
    cid, carrera, _ = _parse(callback.data, "repCB")
    game = _juego(cid) if cid is not None else None
    rep = RP.disponible(game.board.state) if game else None
    if not rep or str(rep["carrera"]) != carrera:
        return await _responder(callback, "Esa repetición ya no está: solo se guarda la última carrera.")
    if cid in _armando_repeticion:
        return await _responder(callback, "Ya se está preparando, ¡aguanten!")
    await _responder(callback, "🎬 Ahí va la repetición")
    await mandar_repeticion(context.bot, game)


async def command_repeticion(update: Update, context: CallbackContext):
    """/repeticion: vuelve a ver en video la última carrera de la partida del grupo."""
    game = _juego(update.effective_chat.id)
    if game is None:
        await enviar(context.bot, update.effective_chat.id, "No hay una Carrera de Bichos en este grupo.",
                     parse_mode=None)
        return
    await mandar_repeticion(context.bot, game)
