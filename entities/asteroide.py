"""Entidad dinamica que representa un asteroide.

Cada asteroide nace fuera de uno de los bordes y recibe una velocidad hacia
una posicion interior aleatoria. Su ciclo de vida lo controla Game/Juego.
"""

import math
import random

import pygame
import pymunk

from config import ASTEROIDE, CAT_ASTEROIDE, CAT_NAVE, CAT_PROYECTIL


class Asteroide:
  def __init__(
    self,
    space: pymunk.Space,
    ancho: int,
    alto: int,
    vel_min: float = 120,
    vel_max: float = 280,
    radio: int = 15,
  ):
    self.radio = radio
    self.viva = True
    margen = radio + 5
    # Se elige una de las cuatro entradas posibles; el asteroide comienza
    # totalmente fuera del borde correspondiente.
    lado = random.choice(("arriba", "abajo", "izquierda", "derecha"))
    if lado == "arriba":
      posicion = (random.randint(0, ancho), -margen)
    elif lado == "abajo":
      posicion = (random.randint(0, ancho), alto + margen)
    elif lado == "izquierda":
      posicion = (-margen, random.randint(0, alto))
    else:
      posicion = (ancho + margen, random.randint(0, alto))

    # El destino crea trayectorias variadas, pero siempre hacia el interior.
    destino = (random.randint(100, ancho - 100), random.randint(100, alto - 100))
    # atan2 devuelve el angulo entre el origen y el destino en radianes.
    angulo = math.atan2(destino[1] - posicion[1], destino[0] - posicion[0])
    velocidad = random.uniform(vel_min, vel_max)

    self.body = pymunk.Body()
    self.body.position = posicion
    # cos/sin descomponen la velocidad en movimiento horizontal y vertical.
    self.body.velocity = (math.cos(angulo) * velocidad, math.sin(angulo) * velocidad)
    self.shape = pymunk.Circle(self.body, radio)
    self.shape.mass = radio * 0.1
    self.shape.collision_type = ASTEROIDE
    self.shape.elasticity = 0.8
    self.shape.filter = pymunk.ShapeFilter(
      categories=CAT_ASTEROIDE,
      mask=CAT_NAVE | CAT_PROYECTIL,
    )
    self.shape.ref = self
    space.add(self.body, self.shape)

  def dibujar(self, screen: pygame.Surface) -> None:
    # Se dibuja el centro desplazado de cualquier borde de forma segura.
    pos = (int(self.body.position.x), int(self.body.position.y))
    pygame.draw.circle(screen, (160, 90, 45), pos, self.radio)
    pygame.draw.circle(screen, (205, 150, 90), pos, max(2, self.radio - 5), 3)

  def esta_fuera(self, ancho: int, alto: int) -> bool:
    # El margen adicional deja tiempo para que el asteroide salga por completo
    # antes de eliminarlo. Si cumple, el resultado True activa la limpieza.
    margen = self.radio * 2
    x, y = self.body.position
    return x < -margen or x > ancho + margen or y < -margen or y > alto + margen

  def eliminar(self, space: pymunk.Space) -> None:
    # Este return de control sale del metodo si el objeto ya fue eliminado.
    # Si aun existe, se separa del espacio para evitar referencias muertas.
    if self.shape in space.shapes:
      space.remove(self.shape, self.body)
