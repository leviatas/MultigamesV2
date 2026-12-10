TOKEN = "PUT HERE TOKEN OR IN DB"
ADMIN = [387393551, 441820689, 445782140] #your telegram ID
#Leviatas Ale Cadogan
STATS = "../stats.json"

# Se incrementa manualmente (semver) con cada cambio relevante que se despliega.
VERSION = "1.5.0"

JUEGOS_DISPONIBLES = {
        "LostExpedition" : {
                "comandos" : {
                    "LostExpedition" : "Lost Expedition"
                },
                "restriccion" : "admin",
        },
        "JustOne" : {
                "comandos" : {
                    "JustOne" : "Just One"
                },
		"permitir_ingreso_tardio" : True
        },
        "SistemaD100" : {
                "comandos" : {
                    "SistemaD100" : "SistemaD100"
                },
                "permitir_ingreso_tardio" : True
        },
	"SayAnything" : {
                "comandos" : {
                    "SayAnything" : "Say Anything"
                },
                "permitir_ingreso_tardio" : True
        },
	"Arcana" : {
                "comandos" : {
                    "Arcana" : "Arcana"
                },
		"permitir_ingreso_tardio" : True
        },
	"Wavelength" : {
                "comandos" : {
                    "Wavelength" : "Wavelength"
                },
		"permitir_ingreso_tardio" : True

        },
	"Decrypt" : {
                "comandos" : {
                    "Decrypt" : "Decrypt"
                },
		"permitir_ingreso_tardio" : True

        },
        "Resistance" : {
                "comandos" : {
                    "Resistance" : "Resistance"
                },
                "restriccion" : "admin"
        },
        "Deception" : {
                "comandos" : {
                    "Deception" : "Deception"
                },
                "restriccion" : "admin"
        },
        "Werewords" : {
                "comandos" : {
                    "Werewords" : "Werewords"
                },
        },
        "Unanimo" : {
                "comandos" : {
                    "Unanimo" : "Unanimo"
                },
		"permitir_ingreso_tardio" : True
        },
	"SecretoCodigo" : {
                "comandos" : {
                    "SecretoCodigo" : "Secreto Código"
                },
        },
	"SpyFall" : {
                "comandos" : {
                    "SpyFall" : "Spy Fall"
                },
		"permitir_ingreso_tardio" : True
        },
	"Insider" : {
                "comandos" : {
                    "Insider" : "Insider"
                },
        },
	"BattlestarGalactica" : {
                "comandos" : {
                    "BattlestarGalactica" : "Battlestar Galactica"
                },
        },
	"PuertoBanana" : {
                "comandos" : {
                    "PuertoBanana" : "Puerto Banana"
                },
        },
	"Flip7" : {
                "comandos" : {
                    "Flip7" : "Flip 7"
                },
        },
	"GranPremioArcano" : {
                "comandos" : {
                    "GranPremioArcano" : "Gran Premio Arcano"
                },
        },
	"CarreraBichos" : {
                "comandos" : {
                    "CarreraBichos" : "Carrera de Bichos"
                },
        },
	"Coordenadas" : {
                "comandos" : {
                    "Coordenadas" : "Coordenadas"
                },
        },
	"Famosos1947" : {
                "comandos" : {
                    "Famosos1947" : "Famosos 1947"
                },
        },
}


HOJAS_AYUDA = {
        "JustOne" : "_Pistas no validas:_\n" + \
		"*Pista con más de 1 palabra.* Ej: El Padrino para Don\n" + \
		"*Pista con ortografia diferente.* Ej: Kamiza para Camisa\n" + \
		"*Palabras escritas en otro idioma.* Ej:Black para Negro\n"  + \
		"*Una palabra de la misma familia* Ej:Principe para Princesa\n"  + \
		"*Una palabra inventada* Ej:Cositadulz para Pastel\n"  + \
		"*Una palabra foneticamente identica.* Ej: Tuvo para Tubo\n" + \
		"Pistas *identicas*\n" + \
		"_Dos palabras identicas._\n" + \
		"*Variantes de una misma familia de palabras* Ej: Princesa y Principe\n" + \
		"*Las variantes de una misma palabra: los plurales, diferencias de genero" + \
		" y faltas de ortografia no cuenta como diferencias reales* Ej: Principe y Principes, " + \
		"Panadero y Panadera, Tobogán y Tovogan son identicas.",
        "LostExpedition" : "Eventos amarillos son obligatorios\n" + \
		"Eventos rojo son obligatorios pero tenes que elegir 1\n"  + \
		"Eventos Azules son opcionales",
        "Insider" : "El Guía conoce la palabra y responde sí/no/no lo sé.\n" + \
		"El Infiltrado también la conoce y guía la charla sin que lo descubran.\n" + \
		"Los Ciudadanos no la conocen y deben adivinarla.\n" + \
		"`/acerto` (Guía): marca quién adivinó.\n" + \
		"`/notiempo` (Guía): se acabó el tiempo, todos pierden.\n" + \
		"`/mirol`: ver tu rol en privado."
}

# Comandos específicos de cada juego, para que /help los muestre cuando hay una
# partida de ese tipo activa en el chat (además de los comandos generales).
COMANDOS_JUEGO = {
        "BattlestarGalactica":
		"🚀 Comandos de Battlestar Galactica:\n"
		"/estado - Resumen del estado de la partida\n"
		"/mapa - Mapa de texto de la flota (ubicaciones y espacio)\n"
		"/mapaimg - Imagen del tablero\n"
		"/info - Tu personaje y tus datos (en privado)\n"
		"/lealtad - Ver tu carta de lealtad (en privado)\n"
		"/mano - Ver tu mano de cartas de habilidad (en privado)\n"
		"/mover - Moverte a otra ubicación\n"
		"/accion - Usar la acción de tu ubicación\n"
		"/crisis - Revelar y resolver la Crisis\n"
		"/aportar - En tu turno de un chequeo de Crisis, el bot ya te manda por privado una botonera "
		"para elegir y confirmar tus cartas; si no te llegó, escribí `/aportar` (sin número) para "
		"pedirla de nuevo, o `/aportar N` para aportar directo la carta N de tu mano\n"
		"/pasarchequeo - Ceder tu turno de aporte al siguiente jugador\n"
		"/resolver - Resolver el chequeo de habilidad\n"
		"/jugar - Jugar una carta de habilidad de acción\n"
		"/sonda - Tirar el dado de una Sonda (Launch Scout) que lanzaste\n"
		"/quorum - (Presidente) Jugar una carta de Quórum\n"
		"/habilidad - Usar tu habilidad de una vez por juego\n"
		"/revelar - (Cylon) Revelarte\n"
		"/encarcelar - Enviar a un jugador al Calabozo\n"
		"/liberar - Liberar a un jugador del Calabozo",
        "GranPremioArcano":
		"🏆 Comandos de Gran Premio Arcano:\n"
		"/board - Ver la pista y los puntos\n"
		"/info - Tu equipo de corredores y sus poderes (en privado)\n"
		"/mutante - Poderes que ganaron el Mutante y el Cambiante en esta carrera\n"
		"/call - Reenviar los botones de quien tiene que jugar\n"
		"/rules - Reglamento",
        "CarreraBichos":
		"🏟️ Comandos de Carrera de Bichos:\n"
		"/board - Ver la pista, la plata y las apuestas\n"
		"/info - Tu mano y tus apuestas (en privado)\n"
		"/cartas - Qué hace cada carta\n"
		"/programar - Pre-elegir tus boletos por orden de preferencia\n"
		"/repeticion - Volver a ver en video la última carrera\n"
		"/call - Reenviar los botones pendientes o retomar la transmisión\n"
		"/rules - Reglamento y cartas"
}

MODULOS_DISPONIBES = {
        "LostExpedition" : {
                "Solitario" : {
                        "comandos" : {
                            "Solitario" : "Solitario"
                        },
                        "min_jugadores" : 1,
                        "max_jugadores" : 1
                },
                "Cooperativo" : {
                        "comandos" : {
                            "Cooperativo" : "Cooperativo"
                        },
                        "min_jugadores" : 2,
                        "max_jugadores" : 5
                },
                "Competitivo" : {
                        "comandos" : {
                            "Competitivo" : "Competitivo"
                        },
                        "min_jugadores" : 2,
                        "max_jugadores" : 2
                }
        },
        "JustOne" : {
                "Cooperativo" : {
                        "comandos" : {
                            "Cooperativo" : "Cooperativo"
                        },
                        "min_jugadores" : 1,
                        "max_jugadores" : 15
                },
                "Extreme" : {
                        "comandos" : {
                            "Extreme" : "Extreme"
                        },
                        "min_jugadores" : 1,
                        "max_jugadores" : 15
                }
        },
	"SayAnything" : {
                "Cooperativo" : {
                        "comandos" : {
                            "Cooperativo" : "Cooperativo"
                        },
                        "min_jugadores" : 4,
                        "max_jugadores" : 8
                }
        },
        "SistemaD100" : {
                "Cooperativo" : {
                        "comandos" : {
                            "Cooperativo" : "Cooperativo"
                        },
                        "min_jugadores" : 1,
                        "max_jugadores" : 99
                }
        },
	"Wavelength" : {
                "Cooperativo" : {
                        "comandos" : {
                            "Cooperativo" : "Cooperativo"
                        },
                        "min_jugadores" : 4,
                        "max_jugadores" : 20
                }
        },
	"Arcana" : {
                "Cooperativo" : {
                        "comandos" : {
                            "Cooperativo" : "Cooperativo"
                        },
                        "min_jugadores" : 1,
                        "max_jugadores" : 7
                }
        },
	"Decrypt" : {
                "Cooperativo" : {
                        "comandos" : {
                            "Cooperativo" : "Cooperativo"
                        },
                        "min_jugadores" : 4,
                        "max_jugadores" : 20
                }
        },
        "Resistance" : {
                "Cooperativo" : {
                        "comandos" : {
                            "Cooperativo" : "Cooperativo"
                        },
                        "min_jugadores" : 5,
                        "max_jugadores" : 10
                }
        },
        "Deception" : {
                "Cooperativo" : {
                        "comandos" : {
                            "Cooperativo" : "Cooperativo"
                        },
                        "min_jugadores" : 1,
                        "max_jugadores" : 12
                }
        },
        "Werewords" : {
                "Cooperativo" : {
                        "comandos" : {
                            "Cooperativo" : "Cooperativo"
                        },
                        "min_jugadores" : 1,
                        "max_jugadores" : 20
                }
        },
        "Unanimo" : {
                "Cooperativo" : {
                        "comandos" : {
                            "Cooperativo" : "Cooperativo"
                        },
                        "min_jugadores" : 3,
                        "max_jugadores" : 12
                }
        },
	"SecretoCodigo" : {
                "Competitivo" : {
                        "comandos" : {
                            "Competitivo" : "Competitivo"
                        },
                        "min_jugadores" : 4,
                        "max_jugadores" : 20
                },
                "Cooperativo" : {
                        "comandos" : {
                            "Cooperativo" : "Cooperativo (Dúo)"
                        },
                        "min_jugadores" : 2,
                        "max_jugadores" : 2
                }
        },
	"SpyFall" : {
                "Cooperativo" : {
                        "comandos" : {
                            "Cooperativo" : "Cooperativo"
                        },
                        "min_jugadores" : 3,
                        "max_jugadores" : 10
                }
        },
	"Insider" : {
                "Clasico" : {
                        "comandos" : {
                            "Clasico" : "Clásico"
                        },
                        "min_jugadores" : 4,
                        "max_jugadores" : 8
                }
        },
	"BattlestarGalactica" : {
                "Base" : {
                        "comandos" : {
                            "Base" : "Juego Base"
                        },
                        "min_jugadores" : 3,
                        "max_jugadores" : 6
                }
        },
	"PuertoBanana" : {
                "Clasico" : {
                        "comandos" : {
                            "Clasico" : "Clásico"
                        },
                        "min_jugadores" : 3,
                        "max_jugadores" : 10
                }
        },
	"Flip7" : {
                "Clasico" : {
                        "comandos" : {
                            "Clasico" : "Clásico"
                        },
                        "min_jugadores" : 3,
                        "max_jugadores" : 18
                }
        },
	"GranPremioArcano" : {
                "Clasico" : {
                        "comandos" : {
                            "Clasico" : "Clásico"
                        },
                        "min_jugadores" : 2,
                        "max_jugadores" : 6
                }
        },
	"CarreraBichos" : {
                "Clasico" : {
                        "comandos" : {
                            "Clasico" : "Clásico"
                        },
                        "min_jugadores" : 2,
                        "max_jugadores" : 8
                }
        },
	"Coordenadas" : {
                "5x5" : {
                        "comandos" : {
                            "5x5" : "Grilla 5x5"
                        },
                        "min_jugadores" : 2,
                        "max_jugadores" : 12
                },
                "4x4" : {
                        "comandos" : {
                            "4x4" : "Grilla 4x4"
                        },
                        "min_jugadores" : 2,
                        "max_jugadores" : 12
                },
                "3x3" : {
                        "comandos" : {
                            "3x3" : "Grilla 3x3"
                        },
                        "min_jugadores" : 2,
                        "max_jugadores" : 12
                }
        },
	"Famosos1947" : {
                "Clasico" : {
                        "comandos" : {
                            "Clasico" : "Clásico"
                        },
                        "min_jugadores" : 3,
                        "max_jugadores" : 9
                },
                "JusticiaServida" : {
                        "comandos" : {
                            "JusticiaServida" : "Justicia Servida"
                        },
                        "min_jugadores" : 3,
                        "max_jugadores" : 9
                },
                "OrdenEstudio" : {
                        "comandos" : {
                            "OrdenEstudio" : "Orden del Estudio"
                        },
                        "min_jugadores" : 3,
                        "max_jugadores" : 9
                },
                "Ambas" : {
                        "comandos" : {
                            "Ambas" : "Justicia Servida + Orden del Estudio"
                        },
                        "min_jugadores" : 3,
                        "max_jugadores" : 9
                }
        },
}
