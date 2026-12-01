"""Controlador de entrada para usar el raton como sustituto de la cámara."""

import pygame

from .base_controller import InputController
from .control_state import ControlState


class MouseController(InputController):
  def actualizar(self, eventos: list) -> ControlState:
    # El cursor define el punto hacia el que la nave apunta.
    posicion = pygame.mouse.get_pos()
    # accion representa el clic principal mantenido: (False, False, False)
    # y sus variantes pasan a ser False/True segun el estado del boton.
    accion = pygame.mouse.get_pressed()[0]
    # W/A/S/D forman los dos ejes de movimiento.
    teclas = pygame.key.get_pressed()
    movimiento_x = 0.0
    movimiento_y = 0.0
    if teclas[pygame.K_a]:
      movimiento_x -= 1.0
    if teclas[pygame.K_d]:
      movimiento_x += 1.0
    if teclas[pygame.K_w]:
      movimiento_y -= 1.0
    if teclas[pygame.K_s]:
      movimiento_y += 1.0
    # Normalizar evita que moverse en diagonal sea mas rapido.
    longitud = (movimiento_x ** 2 + movimiento_y ** 2) ** 0.5
    if longitud > 0:
      movimiento_x /= longitud
      movimiento_y /= longitud
    # Al construir el dataclass se normaliza la entrada para Nave y Juego.
    # El return termina este metodo y entrega el estado al llamador.
    return ControlState(
      posicion=posicion,
      accion=accion,
      movimiento=(movimiento_x, movimiento_y),
    )
