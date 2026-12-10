#!/usr/bin/env python
# -*- coding: utf-8 -*-

from Utils import player_call


async def command_call(bot, game):
    """Recordatorio de quién tiene que actuar en este momento."""
    if not game or game.tipo != "Famosos1947" or not game.board:
        return
    st = game.board.state
    fase = st.fase_actual

    async def decir(texto):
        await bot.send_message(game.cid, texto, parse_mode="Markdown")

    if fase == "Produccion":
        if st.pendiente:
            p = game.playerlist.get(st.pendiente.get("uid"))
            if p:
                await decir("⏳ Esperando que {} termine su acción ({}).".format(player_call(p), st.pendiente.get("tipo")))
            return
        if st.turno_idx < len(st.orden_turno):
            p = game.playerlist.get(st.orden_turno[st.turno_idx])
            if p:
                await decir("⏳ Es el turno de {}.".format(player_call(p)))
    elif fase == "Post - Cartas":
        faltan = [player_call(p) for p in game.player_sequence if p.uid not in st.post_listos]
        if faltan:
            await decir("⏳ Faltan meter cartas en la película (por privado): {}".format(", ".join(faltan)))
    elif fase == "Post - Edicion":
        p = game.playerlist.get(st.editor_uid)
        if p:
            await decir("⏳ Esperando que {} (Editor) decida qué hacer con la carta quitada.".format(player_call(p)))
