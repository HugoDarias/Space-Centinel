"""Control de aparicion progresiva de asteroides, Boss y power-ups.

La dificultad aumenta con el tiempo: aparecen mas rapido y pueden ser mas
grandes y rapidos. Cada INTERVALO_BOSS segundos (15 s) genera un AsteroideBoss
si no hay uno activo en pantalla.
"""

import random

from config import (
  CADENCIA_DISPARO_BOSS,
  ESCALA_BOSS,
  FPS,
  INTERVALO_BOSS,
  INTERVALO_POWERUP_MAX,
  INTERVALO_POWERUP_MIN,
  VIDA_BOSS,
)
from entities.asteroide import Asteroide
from entities.asteroide_boss import AsteroideBoss
from entities.powerup import PowerUp, TipoPowerUp


class Spawner:
  def __init__(self):
    # Contador de fotogramas restantes hasta el siguiente asteroide.
    self.contador = 0
    self.contador_powerup = random.randint(
      INTERVALO_POWERUP_MIN * FPS,
      INTERVALO_POWERUP_MAX * FPS,
    )
    self.tiempo_hasta_boss = INTERVALO_BOSS
    self.apariciones_boss = 0

  def actualizar(
    self,
    space,
    ancho: int,
    alto: int,
    tiempo_seg: float,
    assets=None,
  ) -> Asteroide | None:
    # Cada minuto representa la dificultad completa. min() evita superar 1.
    intervalo = max(20, int(50 - tiempo_seg * 0.4))
    self.contador -= 1
    # Early return: mientras quedan fotogramas no se crea un asteroide.
    # El llamador recibe None y no añade nada a su lista.
    if self.contador > 0:
      return None

    dificultad = min(tiempo_seg / 60.0, 1.0)
    radio = random.randint(12, 18 + int(dificultad * 24))
    velocidad_maxima = 280 + int(dificultad * 170)
    self.contador = intervalo
    return Asteroide(
      space,
      ancho,
      alto,
      vel_min=120 + int(dificultad * 100),
      vel_max=velocidad_maxima,
      radio=radio,
      assets=assets,
    )

  def actualizar_boss(
    self,
    space,
    ancho: int,
    alto: int,
    dt: float,
    hay_boss_activo: bool = False,
    assets=None,
  ) -> AsteroideBoss | None:
    """Genera un AsteroideBoss cada 15 s cuando no hay otro Boss en pantalla."""
    if hay_boss_activo:
      return None

    self.tiempo_hasta_boss -= dt
    if self.tiempo_hasta_boss > 0.0:
      return None

    self.tiempo_hasta_boss = INTERVALO_BOSS
    factor = ESCALA_BOSS ** self.apariciones_boss
    self.apariciones_boss += 1
    vida_boss = max(1, int(round(VIDA_BOSS * factor)))
    cadencia_boss = max(0.2, CADENCIA_DISPARO_BOSS / factor)
    return AsteroideBoss(
      space,
      ancho,
      alto,
      assets=assets,
      vida=vida_boss,
      cadencia_disparo=cadencia_boss,
      nivel=self.apariciones_boss,
    )

  def actualizar_powerup(
    self,
    space,
    ancho: int,
    alto: int,
    hay_powerup: bool,
  ) -> PowerUp | None:
    """Genera un pickup cada 10-15 s cuando no hay otro en pantalla."""
    if hay_powerup:
      return None
    self.contador_powerup -= 1
    if self.contador_powerup > 0:
      return None

    self.contador_powerup = random.randint(
      INTERVALO_POWERUP_MIN * FPS,
      INTERVALO_POWERUP_MAX * FPS,
    )
    posicion = (
      random.randint(50, ancho - 50),
      random.randint(50, alto - 50),
    )
    return PowerUp(
      space,
      tipo=random.choice(list(TipoPowerUp)),
      posicion=posicion,
    )
