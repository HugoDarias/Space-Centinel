"""Motor principal del juego.

Este modulo conecta Pygame, Pymunk, los controladores y las entidades.
Mantiene el estado de partida y ejecuta el bucle principal.
"""

import sys

import pygame
import pymunk

from config import (
  ALTO,
  ANCHO,
  ASTEROIDE,
  CAT_PARED,
  CAT_PROYECTIL,
  DT,
  FPS,
  NAVE,
  PARED,
  POWERUP,
  PROYECTIL,
)
from entities.nave import Nave
from entities.powerup import PowerUp, TipoPowerUp
from core.spawner import Spawner
from ui.hud import HUD


class Juego:
  def __init__(self, controller):
    # pygame.init prepara video, reloj, fuentes y el resto de subsistemas.
    pygame.init()
    self.ancho = ANCHO
    self.alto = ALTO
    self.controller = controller
    self.screen = pygame.display.set_mode((self.ancho, self.alto))
    pygame.display.set_caption("Space Centinel")
    self.clock = pygame.time.Clock()
    self.fuente = pygame.font.SysFont("Arial", 28)
    self.hud = HUD(self.fuente)

    self.space = pymunk.Space()
    # La gravedad cero permite trayectorias puramente controladas por velocidad.
    self.space.gravity = (0, 0)
    self.nave = Nave(self.space)
    self.asteroides = []
    self.proyectiles = []
    self.powerups: list[PowerUp] = []
    self.poderes_pendientes: list[TipoPowerUp] = []
    self._crear_paredes()
    self.spawner = Spawner()
    self.game_over = False
    self.tiempo_inicio = pygame.time.get_ticks()
    self.tiempo_final = 0.0
    # El callback recibe cada choque nuevo entre collision_type 1 y 2.
    self.space.on_collision(NAVE, ASTEROIDE, begin=self.al_chocar)
    self.space.on_collision(PROYECTIL, ASTEROIDE, begin=self.al_disparar_asteroide)
    self.space.on_collision(PROYECTIL, PARED, begin=self.al_rebotar_pared)
    self.space.on_collision(NAVE, POWERUP, begin=self.al_recoger_powerup)

  def _crear_paredes(self) -> None:
    """Crea limites que solo reciben colisiones de proyectiles con rebote."""
    esquinas = (
      ((0, 0), (self.ancho, 0)),
      ((self.ancho, 0), (self.ancho, self.alto)),
      ((self.ancho, self.alto), (0, self.alto)),
      ((0, self.alto), (0, 0)),
    )
    self.paredes = []
    for inicio, fin in esquinas:
      pared = pymunk.Segment(self.space.static_body, inicio, fin, 1)
      pared.collision_type = PARED
      pared.elasticity = 1.0
      pared.friction = 0.0
      pared.filter = pymunk.ShapeFilter(
        categories=CAT_PARED,
        mask=CAT_PROYECTIL,
      )
      self.paredes.append(pared)
    self.space.add(*self.paredes)

  def al_chocar(self, arbiter, space, data):
    # La invencibilidad destruye el asteroide al contacto sin Game Over.
    if TipoPowerUp.INVENCIBLE in self.nave.efectos_activos:
      for shape in arbiter.shapes:
        entidad = getattr(shape, "ref", None)
        if entidad is not None and hasattr(entidad, "viva") and entidad is not self.nave:
          entidad.viva = False
      return False

    # El callback solo cambia estados: nunca elimina cuerpos de Pymunk aqui.
    self.game_over = True
    # True indica a Pymunk que el choque debe seguir procesandose. El return
    # de la callback termina la funcion y devuelve esa decision a Pymunk.
    return True

  def al_disparar_asteroide(self, arbiter, space, data):
    proyectil = next(
      (shape.ref for shape in arbiter.shapes if shape.collision_type == PROYECTIL),
      None,
    )
    asteroide = next(
      (shape.ref for shape in arbiter.shapes if shape.collision_type == ASTEROIDE),
      None,
    )
    if proyectil is None or asteroide is None:
      return False

    asteroide.viva = False
    if proyectil.rebotes_restantes > 0:
      proyectil.rebotes_restantes -= 1
      return True
    proyectil.viva = False
    return False

  def al_rebotar_pared(self, arbiter, space, data):
    proyectil = next(
      (shape.ref for shape in arbiter.shapes if shape.collision_type == PROYECTIL),
      None,
    )
    if proyectil is None:
      return False
    if proyectil.rebotes_restantes > 0:
      proyectil.rebotes_restantes -= 1
      return True
    proyectil.viva = False
    return False

  def al_recoger_powerup(self, arbiter, space, data):
    for shape in arbiter.shapes:
      entidad = getattr(shape, "ref", None)
      if isinstance(entidad, PowerUp) and entidad.viva:
        entidad.viva = False
        self.poderes_pendientes.append(entidad.tipo)
    # El pickup es sensor; no debe desplazar a la nave.
    return False

  def reiniciar(self) -> None:
    # Los cuerpos existentes deben salir del espacio antes de iniciar otra vez.
    for asteroide in self.asteroides:
      asteroide.eliminar(self.space)
    for proyectil in self.proyectiles:
      proyectil.eliminar(self.space)
    for powerup in self.powerups:
      powerup.eliminar(self.space)
    self.asteroides.clear()
    self.proyectiles.clear()
    self.powerups.clear()
    self.poderes_pendientes.clear()
    self.nave.reiniciar()
    self.spawner = Spawner()
    self.game_over = False
    self.tiempo_inicio = pygame.time.get_ticks()
    self.tiempo_final = 0.0

  def gestionar_eventos(self) -> None:
    # pygame.event.get vacia la cola. El controlador recibe una copia para
    # poder interpretar acciones propias o adicionales.
    eventos = pygame.event.get()
    for evento in eventos:
      if evento.type == pygame.QUIT:
        pygame.quit()
        sys.exit(0)
      if evento.type == pygame.KEYDOWN:
        if evento.key == pygame.K_ESCAPE:
          pygame.quit()
          sys.exit(0)
        if evento.key == pygame.K_r and self.game_over:
          self.reiniciar()
    # El controlador entrega ControlState al metodo actualizar.
    self.control = self.controller.actualizar(eventos)

  def actualizar(self) -> None:
    # Early return: en Game Over no se mueve la nave ni se crea fisica nueva.
    # Esto congela la partida sin salir del bucle de Pygame.
    if self.game_over:
      return

    nuevos_proyectiles = self.nave.actualizar(self.control, DT)
    self.proyectiles.extend(nuevos_proyectiles)
    self.tiempo_final = (pygame.time.get_ticks() - self.tiempo_inicio) / 1000.0
    nuevo = self.spawner.actualizar(
      self.space,
      self.ancho,
      self.alto,
      self.tiempo_final,
    )
    if nuevo is not None:
      self.asteroides.append(nuevo)
    nuevo_powerup = self.spawner.actualizar_powerup(
      self.space,
      self.ancho,
      self.alto,
      hay_powerup=bool(self.powerups),
    )
    if nuevo_powerup is not None:
      self.powerups.append(nuevo_powerup)
    for powerup in self.powerups:
      powerup.actualizar(DT)

    # step avanza el tiempo de Pymunk una fraccion fija DT.
    self.space.step(DT)

    # Los callbacks solo encolan activaciones; se aplican cuando Pymunk ya
    # desbloqueo el espacio, asi se puede reemplazar la hitbox de la nave.
    for tipo in self.poderes_pendientes:
      self.nave.activar_poder(tipo)
    self.poderes_pendientes.clear()

    # La limpieza se hace despues de space.step, nunca dentro del callback.
    for asteroide in list(self.asteroides):
      if not asteroide.viva or asteroide.esta_fuera(self.ancho, self.alto):
        asteroide.eliminar(self.space)
        self.asteroides.remove(asteroide)
    for proyectil in list(self.proyectiles):
      if not proyectil.viva or proyectil.esta_fuera(self.ancho, self.alto):
        proyectil.eliminar(self.space)
        self.proyectiles.remove(proyectil)
    for powerup in list(self.powerups):
      if not powerup.viva:
        powerup.eliminar(self.space)
        self.powerups.remove(powerup)

  def dibujar(self) -> None:
    # fill limpia la imagen anterior y evita que queden rastros de entidades.
    self.screen.fill((8, 12, 28))
    if not self.game_over:
      for asteroide in self.asteroides:
        asteroide.dibujar(self.screen)
      for proyectil in self.proyectiles:
        proyectil.dibujar(self.screen)
      for powerup in self.powerups:
        powerup.dibujar(self.screen)
      self.nave.dibujar(self.screen)
      self.hud.dibujar(self.screen, self.tiempo_final, self.nave.efectos_activos)
    else:
      titulo = self.fuente.render(
        f"GAME OVER - Tiempo: {self.tiempo_final:.1f}s",
        True,
        (255, 90, 90),
      )
      reinicio = self.fuente.render("Pulsa R para reiniciar", True, (235, 245, 255))
      self.screen.blit(titulo, (170, 250))
      self.screen.blit(reinicio, (270, 300))

    pygame.display.flip()

  def ejecutar(self) -> None:
    self.control = self.controller.actualizar([])
    while True:
      self.gestionar_eventos()
      self.actualizar()
      self.dibujar()
      self.clock.tick(FPS)
