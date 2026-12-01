"""Entidad controlada por el jugador.

La nave usa un cuerpo cinematico de Pymunk: el movimiento lo decide el
controlador y Pymunk lo incluye en el sistema de colisiones.
"""

import pygame
import pymunk
import math

from config import (
  ALTO,
  ANCHO,
  CAT_ASTEROIDE,
  CAT_BOLA_FUEGO,
  CAT_NAVE,
  CAT_POWERUP,
  COOLDOWN_POST_ESCUDO,
  MINI_DOBLE_RADIO,
  NAVE,
  RADIO_NAVE,
  TIEMPO_INVENCIBLE,
  TIEMPO_LASER,
  TIEMPO_MINI_DOBLE,
  TIEMPO_RALENTIZAR,
  TIEMPO_REBOTE_3,
  VELOCIDAD_NAVE,
)
from entities.proyectil import Proyectil
from entities.powerup import TipoPowerUp


class Nave:
  def __init__(self, space: pymunk.Space, radio: int = RADIO_NAVE, assets=None):
    self.space = space
    self.assets = assets
    self.radio_base = radio
    self.radio = radio
    # KINEMATIC significa que su posicion la fija el codigo, no la gravedad.
    self.body = pymunk.Body(body_type=pymunk.Body.KINEMATIC)
    self.body.position = (400, 300)
    self.shape = pymunk.Circle(self.body, radio)
    # El collision_type permite que Juego registre NAVE vs ASTEROIDE.
    self.shape.collision_type = NAVE
    self.shape.filter = pymunk.ShapeFilter(
      categories=CAT_NAVE,
      mask=CAT_ASTEROIDE | CAT_POWERUP | CAT_BOLA_FUEGO,
    )
    # ref enlaza la forma fisica con su objeto de Pygame/Python.
    self.shape.ref = self
    self.viva = True
    self.angulo = -math.pi / 2
    self.cargada = True
    self.accion_anterior = False
    self.velocidad_movimiento = VELOCIDAD_NAVE
    self.efectos_activos: dict[TipoPowerUp, float] = {}
    self.escudo_activo = False
    self.tiempo_inmune_escudo = 0.0
    space.add(self.body, self.shape)

  def actualizar(
    self,
    control,
    dt: float,
    proyectiles_extra: int = 0,
  ) -> list[Proyectil]:
    """Mueve con WASD, apunta al raton y devuelve los proyectiles del frame."""
    self._actualizar_efectos(dt)
    movimiento_x, movimiento_y = control.movimiento
    x = self.body.position.x + movimiento_x * self.velocidad_movimiento * dt
    y = self.body.position.y + movimiento_y * self.velocidad_movimiento * dt
    x = max(self.radio, min(x, ANCHO - self.radio))
    y = max(self.radio, min(y, ALTO - self.radio))
    self.body.position = (x, y)

    # El angulo se recalcula desde el centro de la nave hacia el cursor.
    dx = control.posicion[0] - x
    dy = control.posicion[1] - y
    if dx != 0 or dy != 0:
      self.angulo = math.atan2(dy, dx)

    disparos = []
    # Disparo al presionar; soltar vuelve a cargar el arma.
    if control.accion and not self.accion_anterior and self.cargada:
      total_proyectiles = (
        1
        + max(0, proyectiles_extra)
        + (1 if TipoPowerUp.MINI_DOBLE in self.efectos_activos else 0)
      )
      if total_proyectiles == 1:
        disparos.append(self._crear_disparo(self.angulo))
      else:
        paso = math.radians(16) if total_proyectiles == 2 else math.radians(8)
        for indice in range(total_proyectiles):
          desplazamiento = (indice - (total_proyectiles - 1) / 2.0) * paso
          disparos.append(self._crear_disparo(self.angulo + desplazamiento))
      self.cargada = False
    elif not control.accion:
      self.cargada = True
    self.accion_anterior = control.accion
    return disparos

  def obtener_rayo_laser(self, longitud: float = 1100.0) -> tuple[tuple[float, float], tuple[float, float]]:
    """Devuelve el segmento (inicio, fin) del laser desde la punta de la nave."""
    cx = math.cos(self.angulo)
    sy = math.sin(self.angulo)
    inicio = (
      self.body.position.x + cx * (self.radio + 8),
      self.body.position.y + sy * (self.radio + 8),
    )
    fin = (
      inicio[0] + cx * longitud,
      inicio[1] + sy * longitud,
    )
    return inicio, fin

  def consumir_escudo(self) -> bool:
    """Consume el escudo de 1 hit y activa breve inmunidad para evitar doble golpe."""
    if not self.escudo_activo:
      return False
    self.escudo_activo = False
    self.tiempo_inmune_escudo = COOLDOWN_POST_ESCUDO
    return True

  def _crear_disparo(self, angulo: float) -> Proyectil:
    """Crea un proyectil en la punta de la nave siguiendo el angulo indicado."""
    x = self.body.position.x + math.cos(angulo) * (self.radio + 12)
    y = self.body.position.y + math.sin(angulo) * (self.radio + 12)
    rebotes = 3 if TipoPowerUp.REBOTE_3 in self.efectos_activos else 0
    return Proyectil(
      self.space,
      (x, y),
      angulo,
      rebotes=rebotes,
    )

  def activar_poder(self, tipo: TipoPowerUp) -> None:
    """Activa o renueva un efecto, y ajusta la hitbox si cambia el tamaño."""
    if tipo == TipoPowerUp.ESCUDO:
      self.escudo_activo = True
      return

    duraciones = {
      TipoPowerUp.INVENCIBLE: TIEMPO_INVENCIBLE,
      TipoPowerUp.MINI_DOBLE: TIEMPO_MINI_DOBLE,
      TipoPowerUp.REBOTE_3: TIEMPO_REBOTE_3,
      TipoPowerUp.RALENTIZAR: TIEMPO_RALENTIZAR,
      TipoPowerUp.LASER: TIEMPO_LASER,
    }
    ya_tenia_mini = TipoPowerUp.MINI_DOBLE in self.efectos_activos
    self.efectos_activos[tipo] = duraciones[tipo]
    tiene_mini = TipoPowerUp.MINI_DOBLE in self.efectos_activos
    if ya_tenia_mini != tiene_mini:
      nuevo_radio = MINI_DOBLE_RADIO if tiene_mini else self.radio_base
      self._cambiar_hitbox(nuevo_radio)

  def _actualizar_efectos(self, dt: float) -> None:
    if self.tiempo_inmune_escudo > 0.0:
      self.tiempo_inmune_escudo = max(0.0, self.tiempo_inmune_escudo - dt)
    tenia_mini = TipoPowerUp.MINI_DOBLE in self.efectos_activos
    self.efectos_activos = {
      tipo: restante - dt
      for tipo, restante in self.efectos_activos.items()
      if restante - dt > 0
    }
    tiene_mini = TipoPowerUp.MINI_DOBLE in self.efectos_activos
    if tenia_mini and not tiene_mini:
      self._cambiar_hitbox(self.radio_base)

  def _cambiar_hitbox(self, radio: int) -> None:
    """Reemplaza la forma manteniendo cuerpo y filtros de colision."""
    if radio == self.radio:
      return
    estaba_en_espacio = self.shape in self.space.shapes
    if estaba_en_espacio:
      self.space.remove(self.shape)
    self.radio = radio
    self.shape = pymunk.Circle(self.body, radio)
    self.shape.collision_type = NAVE
    self.shape.filter = pymunk.ShapeFilter(
      categories=CAT_NAVE,
      mask=CAT_ASTEROIDE | CAT_POWERUP | CAT_BOLA_FUEGO,
    )
    self.shape.ref = self
    if estaba_en_espacio:
      self.space.add(self.shape)

  def reiniciar(self) -> None:
    """Quita los efectos y devuelve nave, hitbox y arma al estado inicial."""
    self.efectos_activos.clear()
    self.escudo_activo = False
    self.tiempo_inmune_escudo = 0.0
    self._cambiar_hitbox(self.radio_base)
    self.body.position = (ANCHO / 2, ALTO / 2)
    self.angulo = -math.pi / 2
    self.cargada = True
    self.accion_anterior = False
    self.viva = True

  def dibujar(self, screen: pygame.Surface) -> None:
    # Pymunk usa floats; Pygame necesita enteros para dibujar con precision.
    pos = (int(self.body.position.x), int(self.body.position.y))
    sprite = self.assets.obtener_nave(self.radio) if self.assets is not None else None
    if sprite is not None:
      if self.escudo_activo:
        pygame.draw.circle(screen, (110, 245, 195), pos, int(self.radio * 1.5), 2)
      if TipoPowerUp.INVENCIBLE in self.efectos_activos:
        pygame.draw.circle(screen, (80, 200, 255), pos, int(self.radio * 1.35), 2)
      rotado = pygame.transform.rotozoom(sprite, -math.degrees(self.angulo), 1.0)
      screen.blit(rotado, rotado.get_rect(center=pos))
      return

    pygame.draw.circle(screen, (40, 140, 255), pos, self.radio)
    pygame.draw.circle(screen, (220, 245, 255), pos, self.radio - 7)
    if self.escudo_activo:
      pygame.draw.circle(screen, (110, 245, 195), pos, self.radio + 7, 2)
    if TipoPowerUp.INVENCIBLE in self.efectos_activos:
      pygame.draw.circle(screen, (80, 190, 255), pos, self.radio + 5, 2)
    # El triangulo amarillo se coloca en la direccion de atan2.
    punta = (
      int(pos[0] + math.cos(self.angulo) * (self.radio + 10)),
      int(pos[1] + math.sin(self.angulo) * (self.radio + 10)),
    )
    perpendicular = self.angulo + math.pi / 2
    base1 = (
      int(pos[0] + math.cos(perpendicular) * 8),
      int(pos[1] + math.sin(perpendicular) * 8),
    )
    base2 = (
      int(pos[0] - math.cos(perpendicular) * 8),
      int(pos[1] - math.sin(perpendicular) * 8),
    )
    pygame.draw.polygon(screen, (255, 220, 80), [punta, base1, base2])

  def eliminar(self, space: pymunk.Space) -> None:
    # Comprobar membership evita intentar quitar dos veces la misma forma.
    # Esto es util durante reinicios o si llega a cambiarse el estado.
    if self.shape in space.shapes:
      space.remove(self.shape, self.body)
