#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Famosos 1947: deducción social en un estudio de cine de 1947.

Flujo de cada ronda (película):
  Produccion     -> cada jugador, en orden de trabajo, hace su trabajo / cambia trabajo / re-tira dados / pasa
  Post - Cartas  -> los que tienen ⭐ meten 1 carta (obligatoria) y quien tenga fichas puede meter extra
  Post - Edicion -> (si el Editor edita) ve la carta quitada y decide descartarla o devolverla
  Estreno        -> se cuentan símbolos, se aplican Audiencia / Sacudón y se roba hasta 3
"""

import logging as log
import random
import re

from telegram import Update
from telegram.constants import ParseMode
from telegram.ext import CallbackContext

from Utils import get_game, save, simple_choose_buttons, player_call
from Constants.Config import ADMIN
from Famosos1947.Boardgamebox.Game import Game
from Famosos1947.Constants.Cards import (
    MIN_JUGADORES, MAX_JUGADORES, CARTAS_EN_MANO, MAX_RONDAS, VICTORIAS_PARA_GANAR,
    PATRIOTA, COMUNISTA, ESTRELLA, TABLA_LEALTADES, LEALTAD_TXT,
    TRABAJOS, GUIONISTA, PRODUCTOR, DIRECTOR, ILUMINADOR, CAMAROGRAFO, ACTRIZ, ACTOR,
    COMPOSITOR, EDITOR, trabajo_txt,
    carta_txt, simbolos, especial, build_generos, genero_txt, GENEROS, SIMBOLO_TXT,
    tirar_dado, dado_txt, justicia_servida, orden_estudio,
)

import GamesController

log.basicConfig(format='%(asctime)s - %(name)s - %(levelname)s - %(message)s', level=log.INFO)
logger = log.getLogger(__name__)

TIPO = "Famosos1947"


# ---------------------------------------------------------------------------
# Helpers de mensajería
# ---------------------------------------------------------------------------

async def enviar(bot, chat_id, texto):
    try:
        await bot.send_message(chat_id, texto, parse_mode=ParseMode.MARKDOWN)
    except Exception:
        await bot.send_message(chat_id, texto)


async def privado(bot, game, uid, texto):
    destino = ADMIN[0] if game.is_debugging else uid
    try:
        await enviar(bot, destino, texto)
    except Exception:
        jugador = game.playerlist.get(uid)
        nombre = jugador.name if jugador else str(uid)
        await enviar(bot, game.cid, "⚠️ No pude escribirle en privado a {}. Tiene que iniciar un chat "
                                    "con el bot y luego usar /info.".format(nombre))


async def botones_grupo(bot, game, uid, accion, mensaje, opciones):
    await simple_choose_buttons(bot, game.cid, uid, game.cid, accion, mensaje, opciones)


async def botones_privado(bot, game, uid, accion, mensaje, opciones):
    await simple_choose_buttons(bot, game.cid, uid, uid, accion, mensaje, opciones)


def nombre(game, uid):
    p = game.playerlist.get(uid)
    return p.name if p else "?"


def mencion(game, uid):
    p = game.playerlist.get(uid)
    return player_call(p) if p else "?"


def mano_txt(player):
    if not player.mano:
        return "(vacía)"
    return "\n".join("• {}".format(carta_txt(c)) for c in player.mano)


def opciones_mano(player):
    return {str(i): carta_txt(c) for i, c in enumerate(player.mano)}


def robar(game, player, cantidad):
    robadas = []
    for _ in range(cantidad):
        carta = game.board.robar_carta()
        if carta is None:
            break
        player.mano.append(carta)
        robadas.append(carta)
    return robadas


# ---------------------------------------------------------------------------
# Inicio de partida
# ---------------------------------------------------------------------------

async def init_game(bot, game):
    try:
        n = len(game.playerlist)
        if n < MIN_JUGADORES or n > MAX_JUGADORES:
            await enviar(bot, game.cid, "Famosos 1947 se juega de {} a {} jugadores.".format(MIN_JUGADORES, MAX_JUGADORES))
            return
        game.shuffle_player_sequence()
        st = game.board.state

        # Lealtades
        pat, com, est = TABLA_LEALTADES[n]
        lealtades = [PATRIOTA] * pat + [COMUNISTA] * com + [ESTRELLA] * est
        random.shuffle(lealtades)
        for player, lealtad in zip(game.player_sequence, lealtades):
            player.lealtad = lealtad

        # Trabajos: uno por jugador, el resto al centro
        trabajos = list(TRABAJOS.keys())
        random.shuffle(trabajos)
        st.duenos = [None] * len(TRABAJOS)
        for player, trabajo in zip(game.player_sequence, trabajos):
            player.trabajo = trabajo
            st.duenos[trabajo - 1] = player.uid

        # Manos, dados y fichas
        for player in game.player_sequence:
            player.mano = []
            robar(game, player, CARTAS_EN_MANO)
            player.estrella = tirar_dado()
            player.fichas = 0

        hay_estrella = "Sí" if est else "No"
        await enviar(
            bot, game.cid,
            "🎬 *¡Comienza Famosos 1947!*\n\n"
            "Hay comunistas escondidos en el estudio metiendo propaganda en las películas.\n"
            "En esta partida hay *{}* 🦅 Patriotas, *{}* ☭ Comunistas y Estrella Emergente: *{}*.\n\n"
            "Les mandé a cada uno su lealtad y su mano por privado. Usá /info para volver a verlas "
            "y /board para ver la mesa. Gana el primer bando en llevarse *{}* películas.".format(
                pat, com, hay_estrella, VICTORIAS_PARA_GANAR)
        )
        for player in game.player_sequence:
            await privado(bot, game, player.uid, player.get_private_info(game))

        await save(bot, game.cid)
        await start_round(bot, game)
    except Exception as e:
        logger.error("Famosos1947 init_game error: {}".format(e))
        await bot.send_message(ADMIN[0], "Famosos1947 init_game error: {}".format(e))
        raise


def calcular_orden(game):
    """Empieza quien tenga el trabajo de número más bajo y sigue en el orden de la mesa.
    En la variante Orden del Estudio se juega por número de trabajo."""
    st = game.board.state
    if orden_estudio(game.modo):
        return [st.duenos[n - 1] for n in sorted(TRABAJOS.keys())
                if st.duenos[n - 1] is not None and st.duenos[n - 1] in game.playerlist]
    secuencia = [p.uid for p in game.player_sequence]
    inicio = 0
    for num in sorted(TRABAJOS.keys()):
        dueno = st.duenos[num - 1]
        if dueno is not None and dueno in secuencia:
            inicio = secuencia.index(dueno)
            break
    return secuencia[inicio:] + secuencia[:inicio]


async def start_round(bot, game):
    st = game.board.state
    st.ronda += 1
    st.fase_actual = "Produccion"
    st.genero = None
    st.turno_idx = 0
    st.turno_uid = None
    st.cursor_trabajo = 0
    st.trabajos_realizados = []
    st.editor_uid = None
    st.compositor_jugo = False
    st.pelicula = []
    st.carta_editada = None
    st.pendiente = None
    st.post_obligatorias = {}
    st.post_listos = []
    st.orden_turno = calcular_orden(game)

    await enviar(bot, game.cid, "🎞️ *Película {}* — ¡Luces, cámara, acción!".format(st.ronda))
    if st.duenos[GUIONISTA - 1] is None:
        await revelar_genero_azar(bot, game)
    await enviar(bot, game.cid, game.board.print_board(game))
    await save(bot, game.cid)
    await siguiente_turno(bot, game)


async def revelar_genero_azar(bot, game):
    st = game.board.state
    if not st.mazo_generos:
        st.mazo_generos = build_generos()
    st.genero = st.mazo_generos.pop()
    await enviar(bot, game.cid, "🎭 Se revela el género al azar: *{}*".format(genero_txt(st.genero)))


# ---------------------------------------------------------------------------
# Producción: turnos
# ---------------------------------------------------------------------------

def jugador_en_turno(game):
    st = game.board.state
    if st.fase_actual != "Produccion" or st.turno_uid is None:
        return None
    return game.playerlist.get(st.turno_uid)


def puede_usar_trabajo(game, player):
    st = game.board.state
    trabajo = player.trabajo
    if not trabajo or trabajo in st.trabajos_realizados:
        return False
    if trabajo == GUIONISTA:
        return st.turno_idx == 0 and st.genero is None
    return True


def hay_trabajos_en_centro(game):
    return any(d is None for d in game.board.state.duenos)


async def siguiente_turno(bot, game):
    """Determina a quién le toca (según la variante) y le muestra el menú."""
    st = game.board.state
    uid = None
    if orden_estudio(game.modo):
        # Se juega por número de trabajo: el siguiente número ocupado mayor al último que jugó.
        for n in sorted(TRABAJOS.keys()):
            dueno = st.duenos[n - 1]
            if n > st.cursor_trabajo and dueno is not None and dueno in game.playerlist:
                st.cursor_trabajo = n
                uid = dueno
                break
    else:
        while st.turno_idx < len(st.orden_turno) and st.orden_turno[st.turno_idx] not in game.playerlist:
            st.turno_idx += 1
        if st.turno_idx < len(st.orden_turno):
            uid = st.orden_turno[st.turno_idx]
    st.turno_uid = uid
    if uid is None:
        await iniciar_post(bot, game)
        return
    await save(bot, game.cid)
    await prompt_turno(bot, game)


async def prompt_turno(bot, game):
    st = game.board.state
    player = jugador_en_turno(game)
    if player is None:
        await siguiente_turno(bot, game)
        return
    opciones = {}
    if puede_usar_trabajo(game, player):
        opciones["trabajo"] = "🎬 Hacer mi trabajo: {}".format(TRABAJOS[player.trabajo])
    if len(game.playerlist) < 9 and hay_trabajos_en_centro(game):
        opciones["cambiar"] = "🔄 Cambiar mi trabajo por uno del centro"
    opciones["dados"] = "🎲 Re-tirar hasta 2 dados"
    opciones["pasar"] = "⏭️ Pasar"

    trabajo = trabajo_txt(player.trabajo) if player.trabajo else "sin trabajo"
    extra = ""
    if player.trabajo and player.trabajo in st.trabajos_realizados:
        extra = " (ya se usó esta ronda)"
    await botones_grupo(bot, game, player.uid, "turnoFM",
                        "🎬 Turno de {} — {}{}. ¿Qué hacés?".format(player_call(player), trabajo, extra),
                        opciones)


async def terminar_turno(bot, game):
    st = game.board.state
    st.pendiente = None
    st.turno_idx += 1
    await save(bot, game.cid)
    await siguiente_turno(bot, game)


async def accion_turno(bot, game, uid, key, callback):
    st = game.board.state
    player = jugador_en_turno(game)
    if player is None or player.uid != uid or st.pendiente is not None:
        return
    if key == "trabajo" and not puede_usar_trabajo(game, player):
        return
    if key == "cambiar" and (len(game.playerlist) >= 9 or not hay_trabajos_en_centro(game)):
        return
    if key not in ("trabajo", "cambiar", "dados", "pasar"):
        return

    etiquetas = {
        "trabajo": "{} hace su trabajo: {}".format(player.name, TRABAJOS.get(player.trabajo, "")),
        "cambiar": "{} cambia su trabajo por uno del centro".format(player.name),
        "dados": "{} re-tira dados".format(player.name),
        "pasar": "{} pasa".format(player.name),
    }
    await quitar_botones(callback, etiquetas[key])

    # Si el primer jugador no usa al Guionista, el género se revela ahora al azar.
    if st.genero is None and not (key == "trabajo" and player.trabajo == GUIONISTA):
        await revelar_genero_azar(bot, game)

    if key == "pasar":
        await enviar(bot, game.cid, "⏭️ {} pasa.".format(player.name))
        await terminar_turno(bot, game)
    elif key == "dados":
        await iniciar_dados(bot, game, player, 2, False)
    elif key == "cambiar":
        st.pendiente = {"tipo": "cambio", "uid": uid}
        opciones = {str(n): trabajo_txt(n) for n in TRABAJOS if st.duenos[n - 1] is None}
        opciones["volver"] = "↩️ Volver"
        await save(bot, game.cid)
        await botones_grupo(bot, game, uid, "cambioFM",
                            "{}, ¿qué trabajo del centro tomás? (lo podrás usar recién la próxima ronda)".format(
                                player_call(player)), opciones)
    else:
        await hacer_trabajo(bot, game, player, player.trabajo)


async def accion_cambio(bot, game, uid, key, callback):
    st = game.board.state
    player = game.playerlist.get(uid)
    if not st.pendiente or st.pendiente.get("tipo") != "cambio" or st.pendiente.get("uid") != uid:
        return
    if key == "volver":
        await quitar_botones(callback, "{} vuelve al menú".format(player.name))
        st.pendiente = None
        await save(bot, game.cid)
        await prompt_turno(bot, game)
        return
    if not key.isdigit() or int(key) not in TRABAJOS or st.duenos[int(key) - 1] is not None:
        return
    nuevo = int(key)
    viejo = player.trabajo
    await quitar_botones(callback, "{} toma {}".format(player.name, trabajo_txt(nuevo)))
    if viejo:
        st.duenos[viejo - 1] = None
    st.duenos[nuevo - 1] = uid
    player.trabajo = nuevo
    await enviar(bot, game.cid, "🔄 {} deja {} en el centro y toma *{}*.".format(
        player.name, trabajo_txt(viejo) if viejo else "-", trabajo_txt(nuevo)))
    await terminar_turno(bot, game)


# ---------------------------------------------------------------------------
# Dados (opción 3 y trabajo del Iluminador)
# ---------------------------------------------------------------------------

async def iniciar_dados(bot, game, player, cantidad, repetir):
    st = game.board.state
    st.pendiente = {"tipo": "dados", "uid": player.uid, "restantes": cantidad,
                    "repetir": repetir, "usados": [], "total": cantidad}
    await save(bot, game.cid)
    await prompt_dados(bot, game)


async def prompt_dados(bot, game):
    st = game.board.state
    pend = st.pendiente
    player = game.playerlist.get(pend["uid"])
    opciones = {}
    for p in game.player_sequence:
        if pend["repetir"] or p.uid not in pend["usados"]:
            opciones[str(p.uid)] = "🎲 {} ({})".format(p.name, dado_txt(p.estrella))
    if not opciones:
        await terminar_turno(bot, game)
        return
    opciones["fin"] = "✅ Terminar"
    await botones_grupo(bot, game, player.uid, "dadoFM",
                        "{}, elegí qué dado re-tirar (te quedan {}):".format(player_call(player), pend["restantes"]),
                        opciones)


async def accion_dado(bot, game, uid, key, callback):
    st = game.board.state
    pend = st.pendiente
    if not pend or pend.get("tipo") != "dados" or pend.get("uid") != uid:
        return
    player = game.playerlist.get(uid)
    if key == "fin":
        await quitar_botones(callback, "{} termina de tirar dados".format(player.name))
        await terminar_turno(bot, game)
        return
    if not key.isdigit():
        return
    objetivo = game.playerlist.get(int(key))
    if objetivo is None or (not pend["repetir"] and objetivo.uid in pend["usados"]):
        return
    objetivo.estrella = tirar_dado()
    pend["usados"].append(objetivo.uid)
    pend["restantes"] -= 1
    await quitar_botones(callback, "{} re-tira el dado de {}".format(player.name, objetivo.name))
    await enviar(bot, game.cid, "🎲 {} re-tira el dado de {}: {}".format(
        player.name, objetivo.name, dado_txt(objetivo.estrella)))
    if pend["restantes"] <= 0:
        await terminar_turno(bot, game)
    else:
        await save(bot, game.cid)
        await prompt_dados(bot, game)


# ---------------------------------------------------------------------------
# Trabajos
# ---------------------------------------------------------------------------

def opciones_jugadores(game, excluir=()):
    return {str(p.uid): p.name for p in game.player_sequence if p.uid not in excluir}


async def hacer_trabajo(bot, game, player, trabajo):
    st = game.board.state
    uid = player.uid
    if trabajo not in st.trabajos_realizados:
        st.trabajos_realizados.append(trabajo)

    if trabajo == GUIONISTA:
        if len(st.mazo_generos) < 2:
            st.mazo_generos = build_generos() + st.mazo_generos
        opciones = [st.mazo_generos.pop(), st.mazo_generos.pop()]
        st.pendiente = {"tipo": "guion", "uid": uid, "opciones": opciones}
        await save(bot, game.cid)
        await enviar(bot, game.cid, "✍️ {} (Guionista) está eligiendo en secreto el género de la película...".format(player.name))
        await botones_privado(bot, game, uid, "guionFM",
                              "✍️ Elegí el género de la película. El otro se descarta boca abajo:",
                              {str(i): genero_txt(g) for i, g in enumerate(opciones)})

    elif trabajo == PRODUCTOR:
        st.pendiente = {"tipo": "prod", "uid": uid, "primero": None}
        await save(bot, game.cid)
        await prompt_productor(bot, game)

    elif trabajo == DIRECTOR:
        candidatos = candidatos_director(game)
        if not candidatos:
            await enviar(bot, game.cid, "🎟️ No hay a quién darle una ficha esta ronda.")
            await terminar_turno(bot, game)
            return
        st.pendiente = {"tipo": "dir", "uid": uid, "destino": None}
        await save(bot, game.cid)
        texto = "🎟️ {} (Director), ¿a quién le das una ficha?".format(player_call(player))
        if st.fichas_disponibles <= 0:
            texto += " (No quedan fichas en el centro: se la vas a quitar a otro jugador.)"
        await botones_grupo(bot, game, uid, "dirFM", texto, {str(u): nombre(game, u) for u in candidatos})

    elif trabajo == ILUMINADOR:
        await iniciar_dados(bot, game, player, 3, True)

    elif trabajo == CAMAROGRAFO:
        st.pendiente = {"tipo": "cam", "uid": uid}
        await save(bot, game.cid)
        await botones_grupo(bot, game, uid, "camFM",
                            "🎥 {} (Camarógrafo), ¿quién descarta toda su mano y roba una nueva?".format(player_call(player)),
                            opciones_jugadores(game))

    elif trabajo in (ACTRIZ, ACTOR):
        st.pendiente = {"tipo": "act", "uid": uid}
        await save(bot, game.cid)
        await botones_grupo(bot, game, uid, "actFM",
                            "🎭 {} ({}), ¿quién roba 2 cartas y luego descarta 2?".format(
                                player_call(player), TRABAJOS[trabajo]),
                            opciones_jugadores(game))

    elif trabajo == COMPOSITOR:
        cartas = []
        for _ in range(2):
            c = game.board.robar_carta()
            if c is not None:
                cartas.append(c)
        if not cartas:
            await enviar(bot, game.cid, "🎼 No quedan cartas para el Compositor.")
            await terminar_turno(bot, game)
            return
        st.pendiente = {"tipo": "comp", "uid": uid, "cartas": cartas}
        await save(bot, game.cid)
        await enviar(bot, game.cid, "🎼 {} (Compositor) está eligiendo en secreto qué carta meter en la película...".format(player.name))
        await botones_privado(bot, game, uid, "compFM",
                              "🎼 Elegí la carta que metés boca abajo en la película (la otra se descarta):",
                              {str(i): carta_txt(c) for i, c in enumerate(cartas)})

    elif trabajo == EDITOR:
        st.editor_uid = uid
        await enviar(bot, game.cid, "✂️ {} (Editor) va a *editar* esta película.".format(player.name))
        await terminar_turno(bot, game)


async def accion_guion(bot, game, uid, key, callback):
    st = game.board.state
    pend = st.pendiente
    if not pend or pend.get("tipo") != "guion" or pend.get("uid") != uid or key not in ("0", "1"):
        return
    if int(key) >= len(pend["opciones"]):
        return
    elegido = pend["opciones"][int(key)]
    await quitar_botones(callback, "Elegiste: {}".format(genero_txt(elegido)))
    st.genero = elegido
    await enviar(bot, game.cid, "🎭 {} (Guionista) eligió el género: *{}*".format(nombre(game, uid), genero_txt(elegido)))
    await terminar_turno(bot, game)


# --- Productor ---

async def prompt_productor(bot, game):
    st = game.board.state
    pend = st.pendiente
    player = game.playerlist.get(pend["uid"])
    opciones = {}
    for n in TRABAJOS:
        if pend["primero"] == n:
            continue
        dueno = st.duenos[n - 1]
        opciones[str(n)] = "{} — {}".format(trabajo_txt(n), nombre(game, dueno) if dueno is not None else "Centro")
    if pend["primero"] is None:
        texto = "🎩 {} (Productor), elegí el *primer* trabajo a intercambiar:".format(player_call(player))
    else:
        texto = "🎩 {}, elegí el trabajo por el que se intercambia *{}*:".format(
            player_call(player), trabajo_txt(pend["primero"]))
    await botones_grupo(bot, game, player.uid, "prodFM", texto, opciones)


def asignar_trabajo(game, trabajo, uid):
    game.board.state.duenos[trabajo - 1] = uid
    if uid is not None and uid in game.playerlist:
        game.playerlist[uid].trabajo = trabajo


async def accion_productor(bot, game, uid, key, callback):
    st = game.board.state
    pend = st.pendiente
    if not pend or pend.get("tipo") != "prod" or pend.get("uid") != uid:
        return
    if not key.isdigit() or int(key) not in TRABAJOS or int(key) == pend["primero"]:
        return
    elegido = int(key)
    if pend["primero"] is None:
        pend["primero"] = elegido
        await quitar_botones(callback, "Primer trabajo: {}".format(trabajo_txt(elegido)))
        await save(bot, game.cid)
        await prompt_productor(bot, game)
        return

    a, b = pend["primero"], elegido
    await quitar_botones(callback, "Intercambio: {} ↔ {}".format(trabajo_txt(a), trabajo_txt(b)))
    dueno_a, dueno_b = st.duenos[a - 1], st.duenos[b - 1]
    asignar_trabajo(game, a, dueno_b)
    asignar_trabajo(game, b, dueno_a)
    await enviar(bot, game.cid, "🎩 El Productor intercambia *{}* ({}) con *{}* ({}).".format(
        trabajo_txt(a), nombre(game, dueno_a) if dueno_a is not None else "Centro",
        trabajo_txt(b), nombre(game, dueno_b) if dueno_b is not None else "Centro"))

    productor = game.playerlist.get(uid)
    # Si cambió su propio trabajo con el de otro jugador, puede usar el nuevo de inmediato.
    otro = dueno_b if dueno_a == uid else (dueno_a if dueno_b == uid else None)
    if (otro is not None and otro != uid and not orden_estudio(game.modo)
            and puede_usar_trabajo(game, productor)):
        st.pendiente = {"tipo": "prodextra", "uid": uid}
        await save(bot, game.cid)
        await botones_grupo(bot, game, uid, "prodexFM",
                            "{}, ¿querés usar ahora tu nuevo trabajo ({})?".format(
                                player_call(productor), trabajo_txt(productor.trabajo)),
                            {"si": "🎬 Sí, usarlo ahora", "no": "⏭️ No, terminar turno"})
        return
    await terminar_turno(bot, game)


async def accion_productor_extra(bot, game, uid, key, callback):
    st = game.board.state
    pend = st.pendiente
    if not pend or pend.get("tipo") != "prodextra" or pend.get("uid") != uid or key not in ("si", "no"):
        return
    player = game.playerlist.get(uid)
    if key == "no" or not puede_usar_trabajo(game, player):
        await quitar_botones(callback, "{} termina su turno".format(player.name))
        await terminar_turno(bot, game)
        return
    await quitar_botones(callback, "{} usa {}".format(player.name, trabajo_txt(player.trabajo)))
    st.pendiente = None
    await hacer_trabajo(bot, game, player, player.trabajo)


# --- Director ---

def candidatos_director(game):
    st = game.board.state
    candidatos = []
    for p in game.player_sequence:
        if st.ficha_recibida_ronda.get(str(p.uid)) == st.ronda - 1:
            continue  # no puede recibir fichas en rondas consecutivas
        if st.fichas_disponibles <= 0 and not any(q.fichas > 0 for q in game.player_sequence if q.uid != p.uid):
            continue
        candidatos.append(p.uid)
    return candidatos


async def accion_director(bot, game, uid, key, callback):
    st = game.board.state
    pend = st.pendiente
    if not pend or pend.get("tipo") != "dir" or pend.get("uid") != uid or pend.get("destino") is not None:
        return
    if not key.isdigit() or int(key) not in candidatos_director(game):
        return
    destino = game.playerlist[int(key)]
    if st.fichas_disponibles > 0:
        await quitar_botones(callback, "Ficha para {}".format(destino.name))
        st.fichas_disponibles -= 1
        destino.fichas += 1
        st.ficha_recibida_ronda[str(destino.uid)] = st.ronda
        await enviar(bot, game.cid, "🎟️ El Director le da una ficha a {}.".format(destino.name))
        await terminar_turno(bot, game)
        return
    pend["destino"] = destino.uid
    await quitar_botones(callback, "Ficha para {}".format(destino.name))
    await save(bot, game.cid)
    origenes = {str(p.uid): "{} (🎟️x{})".format(p.name, p.fichas)
                for p in game.player_sequence if p.fichas > 0 and p.uid != destino.uid}
    await botones_grupo(bot, game, uid, "dirsrcFM",
                        "🎟️ No quedan fichas en el centro. ¿A quién se la quitás para dársela a {}?".format(destino.name),
                        origenes)


async def accion_director_origen(bot, game, uid, key, callback):
    st = game.board.state
    pend = st.pendiente
    if not pend or pend.get("tipo") != "dir" or pend.get("uid") != uid or pend.get("destino") is None:
        return
    if not key.isdigit():
        return
    origen = game.playerlist.get(int(key))
    destino = game.playerlist.get(pend["destino"])
    if origen is None or destino is None or origen.fichas <= 0 or origen.uid == destino.uid:
        return
    await quitar_botones(callback, "Se le quita la ficha a {}".format(origen.name))
    origen.fichas -= 1
    destino.fichas += 1
    st.ficha_recibida_ronda[str(destino.uid)] = st.ronda
    await enviar(bot, game.cid, "🎟️ El Director le quita una ficha a {} y se la da a {}.".format(origen.name, destino.name))
    await terminar_turno(bot, game)


# --- Camarógrafo ---

async def accion_camarografo(bot, game, uid, key, callback):
    st = game.board.state
    pend = st.pendiente
    if not pend or pend.get("tipo") != "cam" or pend.get("uid") != uid or not key.isdigit():
        return
    objetivo = game.playerlist.get(int(key))
    if objetivo is None:
        return
    await quitar_botones(callback, "{} cambia su mano".format(objetivo.name))
    game.board.discards += objetivo.mano
    objetivo.mano = []
    robar(game, objetivo, CARTAS_EN_MANO)
    await enviar(bot, game.cid, "🎥 {} descarta toda su mano y roba una nueva.".format(objetivo.name))
    await privado(bot, game, objetivo.uid, "🎥 Tu nueva mano:\n{}".format(mano_txt(objetivo)))
    await terminar_turno(bot, game)


# --- Actriz / Actor ---

async def accion_actuacion(bot, game, uid, key, callback):
    st = game.board.state
    pend = st.pendiente
    if not pend or pend.get("tipo") != "act" or pend.get("uid") != uid or not key.isdigit():
        return
    objetivo = game.playerlist.get(int(key))
    if objetivo is None:
        return
    await quitar_botones(callback, "{} roba 2 y descarta 2".format(objetivo.name))
    robadas = robar(game, objetivo, 2)
    a_descartar = min(2, len(objetivo.mano))
    await enviar(bot, game.cid, "🎭 {} roba {} cartas y debe descartar {} en privado.".format(
        mencion(game, objetivo.uid), len(robadas), a_descartar))
    if a_descartar == 0:
        await terminar_turno(bot, game)
        return
    st.pendiente = {"tipo": "desc", "uid": objetivo.uid, "restantes": a_descartar, "actor": uid}
    await save(bot, game.cid)
    await prompt_descarte(bot, game)


async def prompt_descarte(bot, game):
    pend = game.board.state.pendiente
    objetivo = game.playerlist.get(pend["uid"])
    await botones_privado(bot, game, objetivo.uid, "descFM",
                          "🗑️ Elegí una carta para descartar (te quedan {} por descartar):".format(pend["restantes"]),
                          opciones_mano(objetivo))


async def accion_descarte(bot, game, uid, key, callback):
    st = game.board.state
    pend = st.pendiente
    if not pend or pend.get("tipo") != "desc" or pend.get("uid") != uid or not key.isdigit():
        return
    player = game.playerlist.get(uid)
    idx = int(key)
    if idx >= len(player.mano):
        return
    carta = player.mano.pop(idx)
    game.board.discards.append(carta)
    pend["restantes"] -= 1
    await quitar_botones(callback, "Descartaste: {}".format(carta_txt(carta)))
    if pend["restantes"] > 0 and player.mano:
        await save(bot, game.cid)
        await prompt_descarte(bot, game)
        return
    await enviar(bot, game.cid, "🗑️ {} ya descartó.".format(player.name))
    await terminar_turno(bot, game)


# --- Compositor ---

async def accion_compositor(bot, game, uid, key, callback):
    st = game.board.state
    pend = st.pendiente
    if not pend or pend.get("tipo") != "comp" or pend.get("uid") != uid or not key.isdigit():
        return
    cartas = pend["cartas"]
    idx = int(key)
    if idx >= len(cartas):
        return
    elegida = cartas[idx]
    otras = [c for i, c in enumerate(cartas) if i != idx]
    await quitar_botones(callback, "Metiste en la película: {}".format(carta_txt(elegida)))
    st.pelicula.append(elegida)
    game.board.discards += otras
    st.compositor_jugo = True
    await enviar(bot, game.cid, "🎼 El Compositor metió una carta boca abajo en la película.")
    await terminar_turno(bot, game)


# ---------------------------------------------------------------------------
# Post-producción
# ---------------------------------------------------------------------------

def post_necesita(game, player):
    st = game.board.state
    if not player.mano:
        return False
    return st.post_obligatorias.get(str(player.uid), 0) > 0 or player.fichas > 0


async def iniciar_post(bot, game):
    st = game.board.state
    st.fase_actual = "Post - Cartas"
    st.pendiente = None
    st.turno_uid = None
    st.post_obligatorias = {str(p.uid): 1 for p in game.player_sequence if p.estrella and p.mano}
    st.post_listos = [p.uid for p in game.player_sequence if not post_necesita(game, p)]

    con_estrella = [p.name for p in game.player_sequence if p.estrella]
    con_fichas = [p.name for p in game.player_sequence if p.fichas > 0 and p.mano]
    texto = "📽️ *Post-producción de la película {}*\n".format(st.ronda)
    texto += "⭐ Deben meter 1 carta: {}\n".format(", ".join(con_estrella) if con_estrella else "nadie")
    if con_fichas:
        texto += "🎟️ Pueden usar fichas para meter cartas extra: {}\n".format(", ".join(con_fichas))
    if len(st.post_listos) < len(game.player_sequence):
        texto += "\nElijan sus cartas en el chat privado con el bot."
    await enviar(bot, game.cid, texto)
    await save(bot, game.cid)

    pendientes = [p for p in game.player_sequence if p.uid not in st.post_listos]
    if not pendientes:
        await cerrar_post(bot, game)
        return
    for p in pendientes:
        await prompt_post(bot, game, p)


async def prompt_post(bot, game, player):
    st = game.board.state
    opciones = opciones_mano(player)
    if st.post_obligatorias.get(str(player.uid), 0) > 0:
        texto = "⭐ Tu dado muestra una estrella: elegí la carta que metés boca abajo en la película {}.".format(st.ronda)
        if player.fichas > 0:
            texto += " (Después vas a poder usar tus fichas.)"
    else:
        texto = "🎟️ Tenés {} ficha(s). ¿Querés gastar una para meter otra carta en la película?".format(player.fichas)
        opciones["no"] = "🚫 No usar (más) fichas"
    await botones_privado(bot, game, player.uid, "postFM", texto, opciones)


async def accion_post(bot, game, uid, key, callback):
    st = game.board.state
    if st.fase_actual != "Post - Cartas" or uid in st.post_listos:
        return
    player = game.playerlist.get(uid)
    obligatorias = st.post_obligatorias.get(str(uid), 0)
    if key == "no":
        if obligatorias > 0:
            return
        await quitar_botones(callback, "No usás más fichas.")
    else:
        if not key.isdigit() or int(key) >= len(player.mano):
            return
        if obligatorias <= 0 and player.fichas <= 0:
            return
        carta = player.mano.pop(int(key))
        st.pelicula.append(carta)
        if obligatorias > 0:
            st.post_obligatorias[str(uid)] = obligatorias - 1
            await quitar_botones(callback, "Metiste en la película: {}".format(carta_txt(carta)))
        else:
            player.fichas -= 1
            st.fichas_disponibles += 1
            await quitar_botones(callback, "Usaste una ficha y metiste: {}".format(carta_txt(carta)))
            await enviar(bot, game.cid, "🎟️ {} gasta una ficha y mete una carta extra.".format(player.name))
        if post_necesita(game, player):
            await save(bot, game.cid)
            await prompt_post(bot, game, player)
            return

    st.post_listos.append(uid)
    faltan = [p.name for p in game.player_sequence if p.uid not in st.post_listos]
    await save(bot, game.cid)
    if faltan:
        await enviar(bot, game.cid, "🎞️ {} ya terminó. Faltan: {}".format(player.name, ", ".join(faltan)))
        return
    await cerrar_post(bot, game)


async def cerrar_post(bot, game):
    st = game.board.state
    if st.fase_actual != "Post - Cartas":
        return
    justicia = justicia_servida(game.modo) and st.ronda >= MAX_RONDAS
    if justicia:
        await enviar(bot, game.cid, "⚖️ *Justicia Servida:* en la 7ª película no se agrega carta del mazo "
                                    "ni se quita una al azar (salvo que edite el Editor).")
    if not st.compositor_jugo and not justicia:
        carta = game.board.robar_carta()
        if carta is not None:
            st.pelicula.append(carta)
            await enviar(bot, game.cid, "🃏 Se agrega 1 carta del mazo a la película.")
    random.shuffle(st.pelicula)
    hay_editor = st.editor_uid is not None and st.editor_uid in game.playerlist
    if justicia and not hay_editor:
        await enviar(bot, game.cid, "🎞️ La película tiene *{}* cartas.".format(len(st.pelicula)))
        await estreno(bot, game)
        return
    await enviar(bot, game.cid, "✂️ La película tiene *{}* cartas. Se mezclan y se quita 1 al azar...".format(len(st.pelicula)))

    if not st.pelicula:
        await estreno(bot, game)
        return
    quitada = st.pelicula.pop(random.randrange(len(st.pelicula)))
    if hay_editor:
        st.fase_actual = "Post - Edicion"
        st.carta_editada = quitada
        await save(bot, game.cid)
        await enviar(bot, game.cid, "✂️ {} (Editor) está revisando la carta quitada...".format(nombre(game, st.editor_uid)))
        await botones_privado(bot, game, st.editor_uid, "editFM",
                              "✂️ La carta quitada de la película es: *{}*\n¿Qué hacés?".format(carta_txt(quitada)),
                              {"desc": "🗑️ Descartarla", "dev": "↩️ Devolverla a la película"})
        return
    game.board.discards.append(quitada)
    await estreno(bot, game)


async def accion_editor(bot, game, uid, key, callback):
    st = game.board.state
    if st.fase_actual != "Post - Edicion" or st.editor_uid != uid or key not in ("desc", "dev"):
        return
    carta = st.carta_editada
    st.carta_editada = None
    if key == "desc":
        await quitar_botones(callback, "Descartaste: {}".format(carta_txt(carta)))
        game.board.discards.append(carta)
        await enviar(bot, game.cid, "✂️ El Editor *descartó* la carta.")
    else:
        await quitar_botones(callback, "Devolviste: {}".format(carta_txt(carta)))
        st.pelicula.append(carta)
        random.shuffle(st.pelicula)
        if justicia_servida(game.modo) and st.ronda >= MAX_RONDAS:
            await enviar(bot, game.cid, "✂️ El Editor *devolvió* la carta (Justicia Servida: no se quita otra).")
        else:
            otra = st.pelicula.pop(random.randrange(len(st.pelicula)))
            game.board.discards.append(otra)
            await enviar(bot, game.cid, "✂️ El Editor *devolvió* la carta. Se mezcla de nuevo y se quita otra al azar.")
    await estreno(bot, game)


# ---------------------------------------------------------------------------
# Estreno
# ---------------------------------------------------------------------------

async def estreno(bot, game):
    st = game.board.state
    st.fase_actual = "Estreno"
    p_total, c_total = 0, 0
    for carta in st.pelicula:
        p, c = simbolos(carta)
        p_total += p
        c_total += c
    simbolo_genero = GENEROS.get(st.genero, "N")
    if simbolo_genero == "P":
        p_total += 1
    elif simbolo_genero == "C":
        c_total += 1

    ganador = "P" if p_total > c_total else "C"
    texto = "🍿 *¡Estreno de la película {}!*\n".format(st.ronda)
    texto += "Género: *{}*\n".format(genero_txt(st.genero))
    texto += "Cartas reveladas:\n"
    texto += "\n".join("• {}".format(carta_txt(c)) for c in st.pelicula) or "• (ninguna)"
    texto += "\n\nTotal: 🦅 *{}* vs ☭ *{}*".format(p_total, c_total)
    await enviar(bot, game.cid, texto)

    hay_estrella = any(p.lealtad == ESTRELLA for p in game.player_sequence)
    if st.ronda >= MAX_RONDAS and hay_estrella and abs(p_total - c_total) <= 1:
        st.peliculas.append({"ronda": st.ronda, "genero": st.genero, "p": p_total, "c": c_total, "ganador": ganador})
        await finalizar(bot, game, ESTRELLA)
        return

    st.marcador[ganador] += 1
    st.peliculas.append({"ronda": st.ronda, "genero": st.genero, "p": p_total, "c": c_total, "ganador": ganador})
    if ganador == "P":
        await enviar(bot, game.cid, "🦅 ¡Película *patriota*! Marcador: 🦅 {} — ☭ {}".format(st.marcador["P"], st.marcador["C"]))
    else:
        motivo = " (empate)" if p_total == c_total else ""
        await enviar(bot, game.cid, "☭ ¡Película *comunista*{}! Marcador: 🦅 {} — ☭ {}".format(
            motivo, st.marcador["P"], st.marcador["C"]))

    if st.marcador[ganador] >= VICTORIAS_PARA_GANAR:
        await finalizar(bot, game, PATRIOTA if ganador == "P" else COMUNISTA)
        return

    especiales = [especial(c) for c in st.pelicula]
    if "AUDIENCIA" in especiales:
        for p in game.player_sequence:
            p.estrella = tirar_dado()
        await enviar(bot, game.cid, "🏛️ *¡Audiencia en el Congreso!* Se re-tiran todos los dados:\n" + "\n".join(
            "{} {}".format(dado_txt(p.estrella), p.name) for p in game.player_sequence))
    if "SACUDON" in especiales:
        trabajos = list(TRABAJOS.keys())
        random.shuffle(trabajos)
        st.duenos = [None] * len(TRABAJOS)
        for p in game.player_sequence:
            p.trabajo = None
        for p, t in zip(game.player_sequence, trabajos):
            asignar_trabajo(game, t, p.uid)
        await enviar(bot, game.cid, "🌪️ *¡Sacudón!* Se mezclan y reparten todos los trabajos:\n" + "\n".join(
            "{}: {}".format(p.name, trabajo_txt(p.trabajo)) for p in game.player_sequence))

    game.board.discards += st.pelicula
    st.pelicula = []
    for p in game.player_sequence:
        faltan = CARTAS_EN_MANO - len(p.mano)
        if faltan > 0:
            robar(game, p, faltan)
            await privado(bot, game, p.uid, "🃏 Robaste hasta {}. Tu mano:\n{}".format(CARTAS_EN_MANO, mano_txt(p)))

    await save(bot, game.cid)
    if st.ronda >= MAX_RONDAS:
        # No debería pasar (con 7 películas alguien llega a 4), pero por las dudas.
        await finalizar(bot, game, PATRIOTA if st.marcador["P"] > st.marcador["C"] else COMUNISTA)
        return
    await start_round(bot, game)


async def finalizar(bot, game, lealtad_ganadora):
    st = game.board.state
    st.fase_actual = "Finalizado"
    st.ganador = lealtad_ganadora
    st.pendiente = None
    ganadores = [p.name for p in game.player_sequence if p.lealtad == lealtad_ganadora]
    titulos = {
        PATRIOTA: "🦅 *¡Ganan los Patriotas!* El estudio quedó libre de propaganda.",
        COMUNISTA: "☭ *¡Ganan los Comunistas!* El estudio fue clausurado.",
        ESTRELLA: "🌟 *¡Gana la Estrella Emergente!* La 7ª película fue demasiado pareja.",
    }
    texto = titulos[lealtad_ganadora] + "\n"
    texto += "Ganadores: {}\n\n".format(", ".join(ganadores) if ganadores else "-")
    texto += "Marcador final: 🦅 {} — ☭ {}\n\n*Lealtades:*\n".format(st.marcador["P"], st.marcador["C"])
    texto += "\n".join("{}: {}".format(p.name, LEALTAD_TXT.get(p.lealtad, "?")) for p in game.player_sequence)
    await enviar(bot, game.cid, texto)
    await save(bot, game.cid)
    await continue_playing(bot, game)


async def continue_playing(bot, game):
    opciones_botones = {
        "Nuevo": "Nueva partida con nuevos jugadores",
        "Mismos": "Misma partida, mismos jugadores",
    }
    await simple_choose_buttons(bot, game.cid, 1, game.cid, "chooseendFM", "¿Quieren seguir jugando?", opciones_botones)


async def callback_finish_game_buttons_fm(update: Update, context: CallbackContext):
    bot = context.bot
    callback = update.callback_query
    try:
        regex = re.search(r"(-[0-9]*)\*chooseendFM\*(.*)\*([0-9]*)", callback.data)
        cid, opcion = int(regex.group(1)), regex.group(2)
        uid = callback.from_user.id
        game = get_game(cid)
        if not game or game.tipo != TIPO or not game.board or game.board.state.fase_actual != "Finalizado":
            return
        await quitar_botones(callback, "Has elegido: {}".format(opcion))

        groupName, tipo, modo = game.groupName, game.tipo, game.modo
        players = game.playerlist.copy()
        new_game = Game(cid, uid, groupName, tipo, modo)
        GamesController.games[cid] = new_game

        if opcion == "Nuevo":
            await bot.send_message(cid, "Cada jugador puede unirse con /join. El iniciador puede escribir "
                                        "/startgame cuando todos estén listos.")
            await save(bot, cid)
            return

        for uid_p, p in players.items():
            new_game.add_player(uid_p, p.name)
        new_game.create_board()
        await init_game(bot, new_game)
    except Exception as e:
        await bot.send_message(ADMIN[0], "callback_finish_game_buttons_fm error: {}".format(e))
        await bot.send_message(ADMIN[0], callback.data)


# ---------------------------------------------------------------------------
# Despacho de callbacks
# ---------------------------------------------------------------------------

async def quitar_botones(callback, texto):
    try:
        await callback.edit_message_text(texto)
    except Exception:
        pass


ACCIONES = {
    "turnoFM": accion_turno,
    "cambioFM": accion_cambio,
    "dadoFM": accion_dado,
    "guionFM": accion_guion,
    "prodFM": accion_productor,
    "prodexFM": accion_productor_extra,
    "dirFM": accion_director,
    "dirsrcFM": accion_director_origen,
    "camFM": accion_camarografo,
    "actFM": accion_actuacion,
    "descFM": accion_descarte,
    "compFM": accion_compositor,
    "postFM": accion_post,
    "editFM": accion_editor,
}

PATRON_CALLBACK = r"(-[0-9]*)\*(turnoFM|cambioFM|dadoFM|guionFM|prodFM|prodexFM|dirFM|dirsrcFM|camFM|actFM|descFM|compFM|postFM|editFM)\*(.*)\*([0-9]*)"


async def callback_accion(update: Update, context: CallbackContext):
    bot = context.bot
    callback = update.callback_query
    try:
        regex = re.search(PATRON_CALLBACK, callback.data)
        if not regex:
            return
        cid, accion, key, uid = int(regex.group(1)), regex.group(2), regex.group(3), int(regex.group(4))
        try:
            await callback.answer()
        except Exception:
            pass
        game = get_game(cid)
        if not game or game.tipo != TIPO or not game.board or game.board.state.fase_actual == "Finalizado":
            return
        actor = callback.from_user.id
        if actor != uid and not (game.is_debugging and actor in ADMIN):
            return
        if uid not in game.playerlist:
            return
        await ACCIONES[accion](bot, game, uid, key, callback)
    except Exception as e:
        logger.exception("Famosos1947 callback error")
        await bot.send_message(ADMIN[0], "Famosos1947 callback_accion error: {}".format(e))
        await bot.send_message(ADMIN[0], callback.data)
