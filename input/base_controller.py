"""Contrato comun para los controladores de entrada.

El patron Strategy permite cambiar entre raton y cámara creando una nueva
clase que implemente los mismos metodos.
"""

from abc import ABC, abstractmethod

from .control_state import ControlState


class InputController(ABC):
  @abstractmethod
  def actualizar(self, eventos: list) -> ControlState:
    """Lee eventos y devuelve el estado normalizado de entrada."""
    pass

  def liberar(self) -> None:
    """Libera recursos externos si el controlador los utiliza.

    Los controladores basicos no necesitan abrir recursos. HandController
    podra cerrar la cámara aqui en una fase posterior.
    """
    pass
