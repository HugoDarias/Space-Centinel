"""Proyectil disparado por la nave."""

import math

import pygame
import pymunk

from config import (
  CAT_ASTEROIDE,
  CAT_PARED,
  CAT_PROYECTIL,
  PROYECTIL,
)


class Proyectil:
  def __init__(
    self,
    space: pymunk.Space,
    posicion: tuple[float, float],
    angulo: float,
    velocidad: float = 550,
    rebotes: int = 0,
  ):
    self.radio = 5
    self.viva = True
    self.acerto = False
    self.rebotes_restantes = rebotes
    self.body = pymunk.Body()
    self.body.position = posicion
    self.body.velocity = (
      math.cos(angulo) * velocidad,
      math.sin(angulo) * velocidad,
    )
    self.shape = pymunk.Circle(self.body, self.radio)
    self.shape.mass = 0.2
    self.shape.elasticity = 1.0
    self.shape.friction = 0.0
    self.shape.collision_type = PROYECTIL
    mascara = CAT_ASTEROIDE
    if rebotes > 0:
      mascara |= CAT_PARED
    self.shape.filter = pymunk.ShapeFilter(
      categories=CAT_PROYECTIL,
      mask=mascara,
    )
    self.shape.ref = self
    space.add(self.body, self.shape)

  def dibujar(self, screen: pygame.Surface) -> None:
    pos = (int(self.body.position.x), int(self.body.position.y))
    color = (90, 240, 255) if self.rebotes_restantes > 0 else (255, 230, 90)
    pygame.draw.circle(screen, color, pos, self.radio)

  def esta_fuera(self, ancho: int, alto: int) -> bool:
    x, y = self.body.position
    margen = self.radio * 2
    return x < -margen or x > ancho + margen or y < -margen or y > alto + margen

  def eliminar(self, space: pymunk.Space) -> None:
    if self.shape in space.shapes:
      space.remove(self.shape, self.body)
