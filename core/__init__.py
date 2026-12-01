"""Exporta las clases principales del nucleo del juego."""

from .assets import AssetManager
from .game import Juego
from .spawner import Spawner

__all__ = ["AssetManager", "Juego", "Spawner"]
