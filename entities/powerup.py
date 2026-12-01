"""Power-ups coleccionables que activan efectos temporizados."""

from enum import Enum
import random

import pygame
import pymunk

from config import (
  ALTO,
  ANCHO,
  CAT_NAVE,
  CAT_POWERUP,
  POWERUP,
  VIDA_POWERUP,
)


class TipoPowerUp(str, Enum):
  INVENCIBLE = "INVENCIBLE"
  MINI_DOBLE = "MINI_DOBLE"
  REBOTE_3 = "REBOTE_3"
  ESCUDO = "ESCUDO"
  RALENTIZAR = "RALENTIZAR"
  LASER = "LASER"


class PowerUp:
  COLORES = {
    TipoPowerUp.INVENCIBLE: (60, 170, 255),
    TipoPowerUp.MINI_DOBLE: (100, 230, 120),
    TipoPowerUp.REBOTE_3: (255, 170, 60),
    TipoPowerUp.ESCUDO: (110, 245, 195),
    TipoPowerUp.RALENTIZAR: (165, 130, 255),
    TipoPowerUp.LASER: (255, 85, 125),
  }
  SIMBOLOS = {
    TipoPowerUp.INVENCIBLE: "I",
    TipoPowerUp.MINI_DOBLE: "D",
    TipoPowerUp.REBOTE_3: "R",
    TipoPowerUp.ESCUDO: "E",
    TipoPowerUp.RALENTIZAR: "T",
    TipoPowerUp.LASER: "L",
  }
  _FUENTE: pygame.font.Font | None = None

  def __init__(
    self,
    space: pymunk.Space,
    tipo: TipoPowerUp | None = None,
    posicion: tuple[float, float] | None = None,
  ):
    self.tipo = tipo or random.choice(list(TipoPowerUp))
    self.viva = True
    self.tiempo_restante = VIDA_POWERUP
    self.radio = 16
    if posicion is None:
      posicion = (
        random.randint(50, ANCHO - 50),
        random.randint(50, ALTO - 50),
      )

    self.body = pymunk.Body(body_type=pymunk.Body.STATIC)
    self.body.position = posicion
    self.shape = pymunk.Circle(self.body, self.radio)
    self.shape.sensor = True
    self.shape.collision_type = POWERUP
    self.shape.filter = pymunk.ShapeFilter(
      categories=CAT_POWERUP,
      mask=CAT_NAVE,
    )
    self.shape.ref = self
    if PowerUp._FUENTE is None:
      PowerUp._FUENTE = pygame.font.SysFont("Arial", 18, bold=True)
    self.fuente = PowerUp._FUENTE
    space.add(self.body, self.shape)

  def actualizar(self, dt: float) -> None:
    """Reduce el tiempo de vida; al llegar a cero se marca para limpiar."""
    self.tiempo_restante -= dt
    if self.tiempo_restante <= 0:
      self.viva = False

  def dibujar(self, screen: pygame.Surface) -> None:
    centro = (int(self.body.position.x), int(self.body.position.y))
    pygame.draw.circle(screen, self.COLORES[self.tipo], centro, self.radio)
    pygame.draw.circle(screen, (245, 250, 255), centro, self.radio, 2)
    simbolo = self.fuente.render(self.SIMBOLOS[self.tipo], True, (10, 15, 25))
    screen.blit(simbolo, simbolo.get_rect(center=centro))

  def eliminar(self, space: pymunk.Space) -> None:
    if self.shape in space.shapes:
      space.remove(self.shape, self.body)
