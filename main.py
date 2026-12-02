"""Punto de entrada de Space Centinel.

Este archivo debe permanecer pequeño: crea el objeto principal del juego,
que muestra el menú inicial para elegir entre control por ratón o por mano.
"""

from core.game import Juego


if __name__ == "__main__":
  juego = Juego()
  juego.ejecutar()
