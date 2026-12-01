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
INTERVALO_POWERUP_MIN = 10
INTERVALO_POWERUP_MAX = 15
VIDA_POWERUP = 12.0

# Categorias de Pymunk; las mascaras permiten colisiones selectivas.
CAT_ASTEROIDE = 1 << 0
CAT_NAVE = 1 << 1
CAT_PROYECTIL = 1 << 2
CAT_PARED = 1 << 3
CAT_POWERUP = 1 << 4

# Identificadores usados por Pymunk para decidir que pares pueden chocar.
NAVE = 1
ASTEROIDE = 2
PROYECTIL = 3
POWERUP = 4
PARED = 5
