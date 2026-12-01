"""Asteroide Boss con vida aumentada y disparo de bolas de fuego rojas.

Aparece periodicamente, patrulla dentro de la pantalla para que el jugador
pueda enfrentarlo hasta completar los 10 impactos, y dispara bolas de fuego
hacia la posicion de la nave.
"""

import math

import pygame
import pymunk

from config import (
  CADENCIA_DISPARO_BOSS,
  PUNTOS_BOSS,
  RADIO_BOSS,
  VELOCIDAD_BOSS,
  VIDA_BOSS,
)
from entities.asteroide import Asteroide
from entities.bola_fuego import BolaFuego


class AsteroideBoss(Asteroide):
  def __init__(
    self,
    space: pymunk.Space,
    ancho: int,
    alto: int,
    assets=None,
    vida: int = VIDA_BOSS,
    radio: int = RADIO_BOSS,
    velocidad: float = VELOCIDAD_BOSS,
    cadencia_disparo: float = CADENCIA_DISPARO_BOSS,
    posicion: tuple[float, float] | None = None,
    nivel: int = 1,
  ):
    super().__init__(
      space=space,
      ancho=ancho,
      alto=alto,
      vel_min=velocidad,
      vel_max=velocidad,
      radio=radio,
      vida_max=vida,
      puntos=PUNTOS_BOSS,
      assets=assets,
      posicion=posicion,
    )
    self.space = space
    self.es_boss = True
    self.nivel = nivel
    self.vel_rotacion = 24.0
    self.cadencia_disparo = cadencia_disparo
    self.tiempo_disparo = cadencia_disparo * 0.6
    self.cooldown_contacto = 0.0
    self.tiempo_aura = 0.0
    self.ha_entrado = False
    # Mayor masa para que los proyectiles con rebote no lo saquen disparado.
    self.shape.mass = 25.0

  def actualizar(
    self,
    dt: float,
    objetivo_pos: tuple[float, float] | None = None,
    ancho: int = 0,
    alto: int = 0,
  ) -> list[BolaFuego]:
    super().actualizar(dt, objetivo_pos, ancho, alto)
    self.tiempo_aura += dt
    if self.cooldown_contacto > 0.0:
      self.cooldown_contacto = max(0.0, self.cooldown_contacto - dt)

    x, y = self.body.position
    vx, vy = self.body.velocity
    margen = self.radio + 14

    if ancho > 0 and alto > 0:
      if margen <= x <= ancho - margen and margen <= y <= alto - margen:
        self.ha_entrado = True

      if self.ha_entrado:
        # Rebote suave en los limites interiores para mantener el combate en pantalla.
        if x < margen:
          x = margen
          vx = abs(vx)
        elif x > ancho - margen:
          x = ancho - margen
          vx = -abs(vx)
        if y < margen:
          y = margen
          vy = abs(vy)
        elif y > alto - margen:
          y = alto - margen
          vy = -abs(vy)
        self.body.position = (x, y)
        self.body.velocity = (vx, vy)

    bolas_disparadas: list[BolaFuego] = []
    if objetivo_pos is not None and self._esta_visible(ancho, alto):
      self.tiempo_disparo -= dt
      if self.tiempo_disparo <= 0.0:
        self.tiempo_disparo = self.cadencia_disparo
        bolas_disparadas.append(self.disparar_hacia(objetivo_pos))
    return bolas_disparadas

  def _esta_visible(self, ancho: int, alto: int) -> bool:
    if ancho <= 0 or alto <= 0:
      return True
    x, y = self.body.position
    return -self.radio * 0.5 <= x <= ancho + self.radio * 0.5 and -self.radio * 0.5 <= y <= alto + self.radio * 0.5

  def disparar_hacia(self, objetivo_pos: tuple[float, float]) -> BolaFuego:
    """Crea una bola de fuego roja desde el borde del Boss hacia el objetivo."""
    x, y = self.body.position
    angulo = math.atan2(objetivo_pos[1] - y, objetivo_pos[0] - x)
    origen = (
      x + math.cos(angulo) * (self.radio + 6),
      y + math.sin(angulo) * (self.radio + 6),
    )
    return BolaFuego(
      self.space,
      posicion=origen,
      angulo=angulo,
      assets=self.assets,
    )

  def esta_fuera(self, ancho: int, alto: int) -> bool:
    if self.ha_entrado:
      return False
    margen = self.radio * 3
    x, y = self.body.position
    return x < -margen or x > ancho + margen or y < -margen or y > alto + margen

  def dibujar(self, screen: pygame.Surface) -> None:
    pos = (int(self.body.position.x), int(self.body.position.y))

    # Aura roja pulsante para distinguir de inmediato al Boss sobre el espacio.
    pulso = int(3 * math.sin(self.tiempo_aura * 5.0))
    pygame.draw.circle(
      screen,
      (200, 45, 45),
      pos,
      self.radio + 5 + pulso,
      2,
    )

    sprite = None
    if self.assets is not None:
      if self.flash_tiempo > 0.0:
        sprite = self.assets.obtener_boss_flash(self.radio)
      else:
        sprite = self.assets.obtener_boss(self.radio)

    if sprite is not None:
      rotado = pygame.transform.rotozoom(sprite, self.angulo_visual, 1.0)
      screen.blit(rotado, rotado.get_rect(center=pos))
    else:
      color = (255, 150, 120) if self.flash_tiempo > 0.0 else (140, 45, 45)
      pygame.draw.circle(screen, color, pos, self.radio)
      pygame.draw.circle(screen, (255, 100, 70), pos, self.radio - 6, 3)

    self._dibujar_barra_vida(screen, pos)

  def _dibujar_barra_vida(
    self,
    screen: pygame.Surface,
    pos: tuple[int, int],
  ) -> None:
    ancho_barra = 76
    alto_barra = 8
    x = pos[0] - ancho_barra // 2
    y = max(6, pos[1] - self.radio - 18)

    pygame.draw.rect(screen, (20, 24, 38), (x - 1, y - 1, ancho_barra + 2, alto_barra + 2))
    proporcion = self.vida / self.vida_max if self.vida_max > 0 else 0.0
    ancho_relleno = int(ancho_barra * proporcion)
    if proporcion > 0.5:
      color_vida = (85, 225, 110)
    elif proporcion > 0.25:
      color_vida = (245, 200, 65)
    else:
      color_vida = (240, 70, 65)

    if ancho_relleno > 0:
      pygame.draw.rect(screen, color_vida, (x, y, ancho_relleno, alto_barra))
    pygame.draw.rect(screen, (220, 230, 245), (x - 1, y - 1, ancho_barra + 2, alto_barra + 2), 1)
