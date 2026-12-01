"""Configuracion global del proyecto.

Centralizar estos valores evita numeros magicos repartidos por el codigo.
Si se cambia el tamaño de la ventana, tambien debe ajustarse la posicion
inicial de la nave en Nave y el reinicio de Juego.
"""

ANCHO = 800
ALTO = 600
FPS = 60
DT = 1 / FPS
VELOCIDAD_NAVE = 280.0
RADIO_NAVE = 22
MINI_DOBLE_RADIO = 11

TIEMPO_INVENCIBLE = 5.0
TIEMPO_MINI_DOBLE = 8.0
TIEMPO_REBOTE_3 = 10.0
TIEMPO_RALENTIZAR = 6.0
FACTOR_RALENTIZAR = 0.5
TIEMPO_LASER = 4.0
LASER_HITS_POR_SEGUNDO = 4.0
LASER_RADIO = 8
COOLDOWN_POST_ESCUDO = 0.6
INTERVALO_POWERUP_MIN = 10
INTERVALO_POWERUP_MAX = 15
VIDA_POWERUP = 12.0

# Puntuacion y configuracion del Asteroide Boss y sus bolas de fuego.
PUNTOS_ASTEROIDE = 1
PUNTOS_BOSS = 10
PUNTOS_POR_PROYECTIL_EXTRA = 100
INTERVALO_BOSS = 15.0
VIDA_BOSS = 10
RADIO_BOSS = 46
VELOCIDAD_BOSS = 75.0
CADENCIA_DISPARO_BOSS = 1.8
ESCALA_BOSS = 1.5
COOLDOWN_CONTACTO_INVENCIBLE_BOSS = 0.35

RADIO_BOLA_FUEGO = 9
VELOCIDAD_BOLA_FUEGO = 250.0

# Configuracion de audio (musica MP3 baja y efectos de hit/explosion).
MUSICA_FONDO = "Main_Theme_from_Star_Wars.mp3"
VOLUMEN_MUSICA = 0.18
VOLUMEN_HITMARKER = 0.55
VOLUMEN_EXPLOSION_BOSS = 0.60

# Categorias de Pymunk; las mascaras permiten colisiones selectivas.
CAT_ASTEROIDE = 1 << 0
CAT_NAVE = 1 << 1
CAT_PROYECTIL = 1 << 2
CAT_PARED = 1 << 3
CAT_POWERUP = 1 << 4
CAT_BOLA_FUEGO = 1 << 5

# Identificadores usados por Pymunk para decidir que pares pueden chocar.
NAVE = 1
ASTEROIDE = 2
PROYECTIL = 3
POWERUP = 4
PARED = 5
BOLA_FUEGO = 6
