"""Bola de fuego roja disparada por el Asteroide Boss."""

import math

import pygame
import pymunk

from config import (
  BOLA_FUEGO,
  CAT_BOLA_FUEGO,
  CAT_NAVE,
  RADIO_BOLA_FUEGO,
  VELOCIDAD_BOLA_FUEGO,
)


class BolaFuego:
  def __init__(
    self,
    space: pymunk.Space,
    posicion: tuple[float, float],
    angulo: float,
    velocidad: float = VELOCIDAD_BOLA_FUEGO,
    radio: int = RADIO_BOLA_FUEGO,
    assets=None,
  ):
    self.radio = radio
    self.viva = True
    self.assets = assets
    self.angulo = angulo
    self.body = pymunk.Body()
    self.body.position = posicion
    self.body.velocity = (
      math.cos(angulo) * velocidad,
      math.sin(angulo) * velocidad,
    )
    self.shape = pymunk.Circle(self.body, self.radio)
    self.shape.mass = 0.25
    self.shape.sensor = True
    self.shape.collision_type = BOLA_FUEGO
    self.shape.filter = pymunk.ShapeFilter(
      categories=CAT_BOLA_FUEGO,
      mask=CAT_NAVE,
    )
    self.shape.ref = self
    space.add(self.body, self.shape)

  def dibujar(self, screen: pygame.Surface) -> None:
    pos = (int(self.body.position.x), int(self.body.position.y))
    vx, vy = self.body.velocity
    if vx != 0 or vy != 0:
      self.angulo = math.atan2(vy, vx)

    sprite = (
      self.assets.obtener_bola_fuego(self.radio) if self.assets is not None else None
    )
    if sprite is not None:
      rotado = pygame.transform.rotozoom(sprite, -math.degrees(self.angulo), 1.0)
      screen.blit(rotado, rotado.get_rect(center=pos))
      return

    pygame.draw.circle(screen, (235, 50, 35), pos, self.radio)
    pygame.draw.circle(screen, (255, 190, 90), pos, max(2, self.radio - 4))

  def esta_fuera(self, ancho: int, alto: int) -> bool:
    x, y = self.body.position
    margen = self.radio * 3
    return x < -margen or x > ancho + margen or y < -margen or y > alto + margen

  def eliminar(self, space: pymunk.Space) -> None:
    if self.shape in space.shapes:
      space.remove(self.shape, self.body)
