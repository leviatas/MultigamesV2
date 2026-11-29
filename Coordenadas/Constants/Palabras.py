# Palabras posibles para los encabezados de filas y columnas de la grilla.
# 172 palabras, sin repetidas (validado al importar).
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
    "ESCUELA", "INVIERNO", "LAPICERA", "HELICÓPTERO", "BOMBERO", "LENTO",
    "OREJA", "CABALLO", "GUERRA", "TESORO", "FLECHA", "GRIS",
    "NEGRO", "ENSALADA", "COMIDA", "RARO", "NENE", "NAVE",
    "PALA", "PULPO", "TRISTEZA", "PAPAS FRITAS", "MOTO", "ZOOLÓGICO",
    "ROSA", "RABANITO", "ENFERMEDAD", "VIEJO", "HONGO", "PELOTA",
    "SOLDADO", "COCINERO", "PERRO", "HIELO", "PARACAÍDAS", "AGUJERO",
    "TIEMPO", "HORRIBLE", "CALIENTE", "LINDO", "VACACIONES", "CARACOL",
    "CABALLERO", "ENEMIGO", "TIERRA", "ROJO", "CÁMARA", "COLIFLOR",
    "DÍA", "PESADO", "PLANETA", "BASTÓN", "DINOSAURIO", "DRAGÓN",
    "BICICLETA", "AIRE", "POSTRE", "ROBOT", "NOCHE", "NACIÓN",
    "REINA", "RÁPIDO", "CABEZA", "QUESO", "MANTECA", "PALTA",
    "MADERA", "LIBRO", "INTELIGENTE", "HISTORIA", "CASCO", "PIE",
    "PEZ", "PALOMA", "BANANA", "PIERNA", "CIRCO", "CHOCOLATE",
    "LAMPARITA", "ARMARIO", "BARCO", "DIAMANTE", "PALMERA", "BANDA ELÁSTICA",
    "AZÚCAR", "RATA", "AVIÓN", "CASA RODANTE", "NIEVE", "PERA",
    "OJO", "AGUA", "FELICIDAD", "TORTA", "LAPTOP", "TIBURÓN",
    "MAESTRO", "FLORERO", "SILLÓN", "CAJA",
]

assert len(PALABRAS) == len(set(PALABRAS)), "Hay palabras repetidas en Coordenadas"

LETRAS = "ABCDE"

# Modos de juego: tamaño de la grilla
TAMANIOS = {"5x5": 5, "4x4": 4, "3x3": 3}
