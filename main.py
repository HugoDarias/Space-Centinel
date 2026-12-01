"""Punto de entrada de Space Centinel.

Este archivo debe permanecer pequeño: crea el controlador de entrada y el
objeto principal del juego. Toda la lógica ejecutable está separada en core/,
entities/ e input/.
"""

from core.game import Juego
from input.mouse_controller import MouseController


if __name__ == "__main__":
  # El controlador permite reemplazar MouseController por una implementación
  # de cámara sin modificar Juego.
  juego = Juego(MouseController())
  juego.ejecutar()
