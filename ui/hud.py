"""Dibujo de puntuacion, cronometro, estado del Boss y poderes activos."""

import math

import pygame

from config import PUNTOS_POR_PROYECTIL_EXTRA
from entities.powerup import TipoPowerUp


class HUD:
  ETIQUETAS = {
    TipoPowerUp.INVENCIBLE: "Invencible",
    TipoPowerUp.MINI_DOBLE: "Mini + doble tiro",
    TipoPowerUp.REBOTE_3: "Rebote x3",
    TipoPowerUp.RALENTIZAR: "Tiempo lento x0.5",
    TipoPowerUp.LASER: "Láser",
  }

  def __init__(self, fuente: pygame.font.Font):
    self.fuente = fuente

  def dibujar(
    self,
    screen: pygame.Surface,
    tiempo: float,
    efectos: dict,
    puntuacion: int = 0,
    tiempo_hasta_boss: float | None = None,
    hay_boss: bool = False,
    escudo_activo: bool = False,
    porcentaje_acierto: float = 0.0,
    nivel_disparo: int | None = None,
  ) -> None:
    if nivel_disparo is None:
      nivel_disparo = 1 + puntuacion // PUNTOS_POR_PROYECTIL_EXTRA
    sufijo_disparo = f"  (Tiro x{nivel_disparo})" if nivel_disparo > 1 else ""
    texto_puntos = self.fuente.render(
      f"Puntos: {puntuacion}{sufijo_disparo}",
      True,
      (255, 220, 95),
    )
    screen.blit(texto_puntos, (15, 12))

    cronometro = self.fuente.render(
      f"Tiempo: {tiempo:.1f}s   |   Acierto: {porcentaje_acierto:.0f}%",
      True,
      (235, 245, 255),
    )
    screen.blit(cronometro, (15, 44))

    fila_y = 80
    if escudo_activo:
      texto_escudo = self.fuente.render("Escudo: 1 hit", True, (110, 245, 195))
      screen.blit(texto_escudo, (15, fila_y))
      fila_y += 28

    for tipo, restante in efectos.items():
      etiqueta = self.ETIQUETAS.get(tipo, tipo.value)
      texto = self.fuente.render(
        f"{etiqueta}: {restante:.1f}s",
        True,
        (140, 230, 255),
      )
      screen.blit(texto, (15, fila_y))
      fila_y += 28

    ancho = screen.get_width()
    if hay_boss:
      aviso = self.fuente.render("BOSS ACTIVO", True, (255, 95, 85))
      screen.blit(aviso, (ancho - aviso.get_width() - 15, 12))
    elif tiempo_hasta_boss is not None:
      if tiempo_hasta_boss <= 2.0:
        aviso = self.fuente.render("¡BOSS EN CAMINO!", True, (255, 135, 80))
      else:
        segundos = max(1, math.ceil(tiempo_hasta_boss))
        aviso = self.fuente.render(f"Boss en: {segundos}s", True, (175, 195, 225))
      screen.blit(aviso, (ancho - aviso.get_width() - 15, 12))
