"""Dibujo de cronometro y estado de los efectos activos."""

import pygame

from entities.powerup import TipoPowerUp


class HUD:
  ETIQUETAS = {
    TipoPowerUp.INVENCIBLE: "Invencible",
    TipoPowerUp.MINI_DOBLE: "Mini + doble tiro",
    TipoPowerUp.REBOTE_3: "Rebote x3",
  }

  def __init__(self, fuente: pygame.font.Font):
    self.fuente = fuente

  def dibujar(self, screen: pygame.Surface, tiempo: float, efectos: dict) -> None:
    cronometro = self.fuente.render(
      f"Tiempo: {tiempo:.1f}s",
      True,
      (235, 245, 255),
    )
    screen.blit(cronometro, (15, 15))

    for indice, (tipo, restante) in enumerate(efectos.items()):
      texto = self.fuente.render(
        f"{self.ETIQUETAS[tipo]}: {restante:.1f}s",
        True,
        (140, 230, 255),
      )
      screen.blit(texto, (15, 52 + indice * 28))
