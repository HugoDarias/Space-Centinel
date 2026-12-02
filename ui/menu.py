"""Menu inicial para elegir entre control por raton o control por mano."""

import pygame

from config import ALTO, ANCHO


class MenuInicio:
  OPCIONES = (
    (
      "raton",
      "[1] Control por Ratón + WASD",
      "Mueve con WASD, apunta con el ratón y dispara con clic izquierdo.",
      (80, 190, 255),
    ),
    (
      "mano",
      "[2] Control por Mano (Cámara)",
      "Mueve con WASD, apunta con la mano y cierra la mano o haz pinza.",
      (110, 245, 195),
    ),
  )

  def __init__(
    self,
    fuente_titulo: pygame.font.Font,
    fuente: pygame.font.Font,
    fuente_peq: pygame.font.Font,
    ancho: int = ANCHO,
    alto: int = ALTO,
  ):
    self.fuente_titulo = fuente_titulo
    self.fuente = fuente
    self.fuente_peq = fuente_peq
    self.ancho = ancho
    self.alto = alto
    self.seleccion = 0
    self.botones = self._crear_botones()

  def _crear_botones(self) -> list[pygame.Rect]:
    ancho_btn = 560
    alto_btn = 96
    x = (self.ancho - ancho_btn) // 2
    return [
      pygame.Rect(x, 225, ancho_btn, alto_btn),
      pygame.Rect(x, 345, ancho_btn, alto_btn),
    ]

  def gestionar_eventos(
    self,
    eventos: list,
    mouse_pos: tuple[int, int],
  ) -> str | None:
    """Devuelve 'raton', 'mano' o None si aun no se eligio modo."""
    for indice, rect in enumerate(self.botones):
      if rect.collidepoint(mouse_pos):
        self.seleccion = indice

    for evento in eventos:
      if evento.type == pygame.KEYDOWN:
        if evento.key == pygame.K_1:
          self.seleccion = 0
          return "raton"
        if evento.key == pygame.K_2:
          self.seleccion = 1
          return "mano"
        if evento.key in (pygame.K_UP, pygame.K_w):
          self.seleccion = (self.seleccion - 1) % len(self.OPCIONES)
        elif evento.key in (pygame.K_DOWN, pygame.K_s):
          self.seleccion = (self.seleccion + 1) % len(self.OPCIONES)
        elif evento.key in (pygame.K_RETURN, pygame.K_SPACE):
          return self.OPCIONES[self.seleccion][0]
      elif evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1:
        for indice, rect in enumerate(self.botones):
          if rect.collidepoint(evento.pos):
            self.seleccion = indice
            return self.OPCIONES[indice][0]
    return None

  def dibujar(
    self,
    screen: pygame.Surface,
    mouse_pos: tuple[int, int],
    mensaje_error: str = "",
  ) -> None:
    cx = self.ancho // 2
    titulo = self.fuente_titulo.render("SPACE CENTINEL", True, (235, 245, 255))
    subtitulo = self.fuente.render(
      "Elige el modo de control",
      True,
      (175, 200, 235),
    )
    screen.blit(titulo, titulo.get_rect(center=(cx, 110)))
    screen.blit(subtitulo, subtitulo.get_rect(center=(cx, 165)))

    for indice, (modo, nombre, descripcion, color_acento) in enumerate(self.OPCIONES):
      rect = self.botones[indice]
      activo = indice == self.seleccion or rect.collidepoint(mouse_pos)
      fondo = (24, 36, 66) if activo else (15, 22, 44)
      borde = color_acento if activo else (70, 90, 130)
      grosor = 3 if activo else 1

      pygame.draw.rect(screen, fondo, rect, border_radius=12)
      pygame.draw.rect(screen, borde, rect, grosor, border_radius=12)

      txt_nombre = self.fuente.render(nombre, True, color_acento if activo else (235, 245, 255))
      txt_desc = self.fuente_peq.render(descripcion, True, (200, 212, 230))
      screen.blit(txt_nombre, (rect.x + 22, rect.y + 18))
      screen.blit(txt_desc, (rect.x + 22, rect.y + 56))

    ayuda = self.fuente_peq.render(
      "Clic en una opción o pulsa 1 / 2 / Enter  |  ESC para salir",
      True,
      (145, 165, 195),
    )
    screen.blit(ayuda, ayuda.get_rect(center=(cx, 485)))

    if mensaje_error:
      error = self.fuente_peq.render(mensaje_error, True, (255, 105, 95))
      screen.blit(error, error.get_rect(center=(cx, 530)))
