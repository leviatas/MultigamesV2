# Palabras posibles para los encabezados de filas y columnas de la grilla.
# 72 palabras, sin repetidas (validado al importar).
PALABRAS = [
    "ASCO", "VALIJA", "OSO", "BIGOTE", "REY", "AMIGOS",
    "ENFERMERA", "PIRATA", "OTOÑO", "CARTA", "AEROPUERTO", "CASTILLO",
    "TOMATE", "TREN", "PECHO", "SOMBRERO", "VACA", "BOLSA",
    "MONO", "MIEDO", "RAYO", "AUTO", "GATO", "PRIMAVERA",
    "MONTAÑA", "PLAYA", "UNICORNIO", "PIANO", "CAMISA", "ALTO",
    "LUNA", "MARTE", "FRUTILLA", "DESIERTO", "CAPA", "PIEDRA",
    "CAMELLO", "PATO", "SANDWICH", "VERDE", "HÉROE", "PAPEL",
    "ARAÑA", "MARRÓN", "AZUL", "CAMA", "PLATO", "ANILLO",
    "VETERINARIA", "VIAJE", "MAPA", "PRESIDENTE", "BRAZO", "DETECTIVE",
    "IRA", "SERPIENTE", "FRÍO", "MALO", "NARANJA", "CABRA",
    "LENTEJAS", "CASA", "AGRADABLE", "VIENTO", "FUENTE", "JUNGLA",
    "HOMBRE", "MUJER", "ANTEOJOS", "POLLO", "PICO", "DOCTORA",
]

assert len(PALABRAS) == len(set(PALABRAS)), "Hay palabras repetidas en Coordenadas"

LETRAS = "ABCDE"

# Modos de juego: tamaño de la grilla
TAMANIOS = {"5x5": 5, "4x4": 4, "3x3": 3}
