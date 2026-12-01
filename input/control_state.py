"""Estado normalizado que recibe el motor del juego.

Los controladores transforman su hardware concreto (raton, cámara, teclado)
en este dataclass. De este modo, Juego no depende directamente de Pygame ni
de OpenCV para interpretar la entrada.
"""

from dataclasses import dataclass


@dataclass
class ControlState:
  # Coordenada de pantalla hacia la que apunta la nave.
  posicion: tuple[float, float]
  # Verdadero mientras se solicita disparar o cerrar la mano.
  accion: bool = False
  # Permite distinguir una mano ausente de una mano abierta.
  mano_detectada: bool = True
  # Movimiento normalizado en ejes X/Y: izquierda/arriba son negativos.
  movimiento: tuple[float, float] = (0.0, 0.0)
