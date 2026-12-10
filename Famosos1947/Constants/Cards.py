# -*- coding: utf-8 -*-
"""Datos fijos de Famosos 1947: lealtades, trabajos, cartas de propaganda, géneros y dados."""
import random

MIN_JUGADORES = 3
MAX_JUGADORES = 9
CARTAS_EN_MANO = 3
MAX_RONDAS = 7
VICTORIAS_PARA_GANAR = 4
FICHAS_TOTALES = 4

# --- Lealtades -------------------------------------------------------------
PATRIOTA = "Patriota"
COMUNISTA = "Comunista"
ESTRELLA = "Estrella Emergente"

# jugadores: (patriotas, comunistas, estrella emergente)
TABLA_LEALTADES = {
    3: (2, 1, 0),
    4: (2, 1, 1),
    5: (3, 2, 0),
    6: (3, 2, 1),
    7: (4, 2, 1),
    8: (4, 3, 1),
    9: (5, 3, 1),
}

LEALTAD_TXT = {
    PATRIOTA: "🦅 Patriota",
    COMUNISTA: "☭ Comunista",
    ESTRELLA: "🌟 Estrella Emergente",
}

OBJETIVO_LEALTAD = {
    PATRIOTA: "Que 4 películas terminen con mayoría de símbolos 🦅.",
    COMUNISTA: "Que 4 películas terminen con mayoría (o empate) de símbolos ☭.",
    ESTRELLA: "Llegar a la 7ª película (3 a 3) y que termine con una diferencia de 1 o menos.",
}

# --- Trabajos (el número define el orden de turno) --------------------------
GUIONISTA = 1
PRODUCTOR = 2
DIRECTOR = 3
ILUMINADOR = 4
CAMAROGRAFO = 5
ACTRIZ = 6
ACTOR = 7
COMPOSITOR = 8
EDITOR = 9

TRABAJOS = {
    GUIONISTA: "Guionista",
    PRODUCTOR: "Productor",
    DIRECTOR: "Director",
    ILUMINADOR: "Iluminador",
    CAMAROGRAFO: "Camarógrafo",
    ACTRIZ: "Actriz",
    ACTOR: "Actor",
    COMPOSITOR: "Compositor",
    EDITOR: "Editor",
}

TRABAJOS_DESC = {
    GUIONISTA: "Roba 2 géneros, elige 1 en secreto y descarta el otro (solo en el primer turno de la ronda).",
    PRODUCTOR: "Intercambia 2 trabajos cualesquiera (de jugadores o del centro).",
    DIRECTOR: "Da una ficha a cualquier jugador (no al mismo que recibió una la ronda anterior).",
    ILUMINADOR: "Vuelve a tirar 3 dados (puede repetir el mismo dado).",
    CAMAROGRAFO: "Obliga a un jugador a descartar su mano y robar una nueva.",
    ACTRIZ: "Un jugador roba 2 cartas y luego descarta 2.",
    ACTOR: "Un jugador roba 2 cartas y luego descarta 2.",
    COMPOSITOR: "Roba 2 cartas, mete 1 boca abajo en la película y descarta la otra.",
    EDITOR: "Decide editar la película: verá la carta que se quita y elegirá descartarla o devolverla.",
}


# Ajustes para partidas chicas (3 jugadores)
CARTAS_FANTASMA = {3: 1}


def es_partida_chica(n_jugadores):
    return n_jugadores <= 3


def victorias_necesarias(n_jugadores, bando):
    """Con 3 jugadores el comunista gana con 3 películas."""
    if bando == "C" and n_jugadores <= 3:
        return 3
    return VICTORIAS_PARA_GANAR


def trabajo_txt(num):
    return "{}·{}".format(num, TRABAJOS[num])


# --- Cartas de propaganda (60) ----------------------------------------------
# código -> (bando, símbolos, especial, nombre)
CARTAS = {
    "P1": ("P", 1, None, "🦅 Patriota"),
    "PA": ("P", 2, "AUDIENCIA", "🦅🦅 Audiencia en el Congreso (re-tirar dados)"),
    "C1": ("C", 1, None, "☭ Comunista"),
    "C2": ("C", 2, None, "☭☭ Doble comunista"),
    "CS": ("C", 2, "SACUDON", "☭☭ Sacudón (mezclar trabajos)"),
    "N": ("N", 0, None, "⚪ Neutral"),
}

# Reparto según el desglose de la comunidad (BoardGameGeek): 60 cartas.
COMPOSICION_MAZO = {
    "P1": 14,
    "PA": 6,
    "C1": 14,
    "C2": 6,
    "CS": 6,
    "N": 14,
}


def build_deck():
    mazo = []
    for codigo, cantidad in COMPOSICION_MAZO.items():
        mazo += [codigo] * cantidad
    random.shuffle(mazo)
    return mazo


def carta_txt(codigo):
    return CARTAS[codigo][3]


def simbolos(codigo):
    """Devuelve (patriotas, comunistas) de una carta."""
    bando, cant, _, _ = CARTAS[codigo]
    if bando == "P":
        return cant, 0
    if bando == "C":
        return 0, cant
    return 0, 0


def especial(codigo):
    return CARTAS[codigo][2]


# --- Géneros (15 afiches) ---------------------------------------------------
GENEROS = {
    "Bélica": "P",
    "Western": "P",
    "Histórica": "P",
    "Aventura": "P",
    "Documental": "P",
    "Terror": "C",
    "Monstruos": "C",
    "Cine Negro": "C",
    "Drama": "C",
    "Ciencia Ficción": "C",
    "Comedia": "N",
    "Musical": "N",
    "Romance": "N",
    "Policial": "N",
    "Animación": "N",
}

SIMBOLO_TXT = {"P": "🦅", "C": "☭", "N": "⚪"}


def build_generos():
    mazo = list(GENEROS.keys())
    random.shuffle(mazo)
    return mazo


def genero_txt(nombre):
    if not nombre:
        return "(sin revelar)"
    return "{} {}".format(nombre, SIMBOLO_TXT[GENEROS[nombre]])


# --- Dados estrella ----------------------------------------------------------
# Dado de 8 caras: 4 estrellas y 4 de "lista negra". True = muestra estrella.
CARAS_DADO = [True] * 4 + [False] * 4


def tirar_dado():
    return random.choice(CARAS_DADO)


def dado_txt(estrella):
    return "⭐" if estrella else "🚫"


# --- Variantes (modos de juego) -------------------------------------------------
def justicia_servida(modo):
    return modo in ("JusticiaServida", "Ambas")


def orden_estudio(modo):
    return modo in ("OrdenEstudio", "Ambas")
