"""Motor principal del juego.

Este modulo conecta Pygame, Pymunk, los controladores, los assets y las
entidades. Mantiene el estado de partida y ejecuta el bucle principal.
"""

from array import array
import math
from pathlib import Path
import random
import sys

import pygame
import pymunk

from config import (
  ALTO,
  ANCHO,
  ASTEROIDE,
  BOLA_FUEGO,
  CAT_ASTEROIDE,
  CAT_PARED,
  CAT_PROYECTIL,
  COOLDOWN_CONTACTO_INVENCIBLE_BOSS,
  DT,
  FACTOR_RALENTIZAR,
  FPS,
  LASER_HITS_POR_SEGUNDO,
  LASER_RADIO,
  MUSICA_FONDO,
  NAVE,
  PARED,
  POWERUP,
  PROYECTIL,
  PUNTOS_POR_PROYECTIL_EXTRA,
  VOLUMEN_EXPLOSION_BOSS,
  VOLUMEN_HITMARKER,
  VOLUMEN_MUSICA,
)
from core.assets import AssetManager
from core.spawner import Spawner
from entities.bola_fuego import BolaFuego
from entities.nave import Nave
from entities.powerup import PowerUp, TipoPowerUp
from input.control_state import ControlState
from input.hand_controller import HandController
from input.mouse_controller import MouseController
from ui.hud import HUD
from ui.menu import MenuInicio


def _crear_sfx_hitmarker() -> pygame.mixer.Sound | None:
  """Sonido corto y seco estilo hitmarker de Call of Duty (~55 ms)."""
  init_info = pygame.mixer.get_init()
  if init_info is None:
    return None
  sr, _fmt, ch = init_info
  total = int(sr * 0.055)
  rng = random.Random(1337)
  buf = array("h")
  prev = 0.0
  for i in range(total):
    t = i / sr
    ataque = min(1.0, t / 0.001)
    clic = (
      math.sin(math.tau * 2950.0 * t) * 0.55
      + math.sin(math.tau * 4850.0 * t) * 0.35
    ) * (math.exp(-t / 0.0085) + (0.45 * math.exp(-(t - 0.007) / 0.009) if t >= 0.007 else 0.0))
    cuerpo = math.sin(math.tau * (420.0 - 220.0 * min(1.0, t / 0.018)) * t) * math.exp(-t / 0.011) * 0.42
    blanco = rng.uniform(-1.0, 1.0)
    ruido = (blanco - prev * 0.72) * math.exp(-t / 0.0055) * 0.48
    prev = blanco
    v = int(max(-1.0, min(1.0, ataque * (clic + cuerpo + ruido) * 0.85)) * 32767)
    buf.extend((v, v) if ch == 2 else (v,))
  sonido = pygame.mixer.Sound(buffer=buf.tobytes())
  sonido.set_volume(VOLUMEN_HITMARKER)
  return sonido


def _crear_sfx_explosion_boss() -> pygame.mixer.Sound | None:
  """Explosion grave y suave al derrotar un Asteroide Boss (~1.0 s)."""
  init_info = pygame.mixer.get_init()
  if init_info is None:
    return None
  sr, _fmt, ch = init_info
  duracion = 1.0
  total = int(sr * duracion)
  rng = random.Random(2026)
  buf = array("h")
  fase = lp1 = lp2 = 0.0
  for i in range(total):
    t = i / sr
    progreso = t / duracion
    ataque = min(1.0, t / 0.022)
    fase += math.tau * (30.0 + 80.0 * math.exp(-t / 0.24)) / sr
    sub = math.sin(fase) * math.exp(-t / 0.38) * 0.62
    blanco = rng.uniform(-1.0, 1.0)
    alfa = 0.14 * (1.0 - 0.78 * progreso) + 0.02
    lp1 += alfa * (blanco - lp1)
    lp2 += alfa * (lp1 - lp2)
    muestra = math.tanh(ataque * (sub + lp2 * 2.6 * math.exp(-t / 0.42) * 0.55) * 1.15) * 0.85
    if progreso > 0.85:
      muestra *= (1.0 - progreso) / 0.15
    v = int(max(-1.0, min(1.0, muestra)) * 32767)
    buf.extend((v, v) if ch == 2 else (v,))
  sonido = pygame.mixer.Sound(buffer=buf.tobytes())
  sonido.set_volume(VOLUMEN_EXPLOSION_BOSS)
  return sonido


class Juego:
  def __init__(self, controller=None):
    # pygame.init prepara video, reloj, fuentes y el resto de subsistemas.
    pygame.init()
    self.ancho = ANCHO
    self.alto = ALTO
    self.controller = controller
    self.en_menu = controller is None
    self.error_menu = ""
    self.screen = pygame.display.set_mode((self.ancho, self.alto))
    pygame.display.set_caption("Space Centinel")
    self.clock = pygame.time.Clock()
    self.fuente = pygame.font.SysFont("Arial", 26)
    self.fuente_peq = pygame.font.SysFont("Arial", 18)
    self.fuente_grande = pygame.font.SysFont("Arial", 42, bold=True)
    self.hud = HUD(self.fuente)
    self.menu = MenuInicio(
      self.fuente_grande,
      self.fuente,
      self.fuente_peq,
      self.ancho,
      self.alto,
    )
    self.assets = AssetManager()
    self.sfx_hitmarker = _crear_sfx_hitmarker()
    self.sfx_explosion_boss = _crear_sfx_explosion_boss()
    self.ruta_musica = Path(__file__).resolve().parent.parent / MUSICA_FONDO
    self.estrellas = self._crear_estrellas()

    self.space = pymunk.Space()
    # La gravedad cero permite trayectorias puramente controladas por velocidad.
    self.space.gravity = (0, 0)
    self.nave = Nave(self.space, assets=self.assets)
    self.asteroides = []
    self.proyectiles = []
    self.bolas_fuego: list[BolaFuego] = []
    self.powerups: list[PowerUp] = []
    self.poderes_pendientes: list[TipoPowerUp] = []
    self.particulas: list[dict] = []
    self._crear_paredes()
    self.spawner = Spawner()
    self.control = ControlState(posicion=(self.ancho / 2.0, self.alto / 2.0))
    self.game_over = False
    self.puntuacion = 0
    self.mejor_puntuacion = 0
    self.bosses_derrotados = 0
    self.disparos_totales = 0
    self.impactos_acertados = 0
    self.tiempo_final = 0.0
    self.tiempo_proximo_hit_laser = 0.0

    # Registro de callbacks de colision de Pymunk.
    self.space.on_collision(NAVE, ASTEROIDE, begin=self.al_chocar)
    self.space.on_collision(PROYECTIL, ASTEROIDE, begin=self.al_disparar_asteroide)
    self.space.on_collision(PROYECTIL, PARED, begin=self.al_rebotar_pared)
    self.space.on_collision(NAVE, POWERUP, begin=self.al_recoger_powerup)
    self.space.on_collision(NAVE, BOLA_FUEGO, begin=self.al_chocar_bola_fuego)

  def _crear_estrellas(self, cantidad: int = 75) -> list[tuple[int, int, int, tuple[int, int, int]]]:
    """Genera un fondo estelar ligero para dar profundidad y contraste."""
    rng = random.Random(42)
    paleta = (
      (145, 165, 205),
      (190, 210, 240),
      (235, 240, 255),
      (220, 205, 175),
    )
    return [
      (
        rng.randint(0, self.ancho - 1),
        rng.randint(0, self.alto - 1),
        1 if rng.random() < 0.78 else 2,
        rng.choice(paleta),
      )
      for _ in range(cantidad)
    ]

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

  def _crear_particulas(
    self,
    posicion: tuple[float, float],
    cantidad: int = 8,
    colores: tuple[tuple[int, int, int], ...] = ((255, 200, 95), (255, 120, 65), (210, 220, 235)),
    velocidad_max: float = 150.0,
    vida_max: float = 0.35,
  ) -> None:
    x, y = posicion
    for _ in range(cantidad):
      angulo = random.uniform(0.0, math.tau)
      vel = random.uniform(velocidad_max * 0.3, velocidad_max)
      self.particulas.append(
        {
          "x": x,
          "y": y,
          "vx": math.cos(angulo) * vel,
          "vy": math.sin(angulo) * vel,
          "vida": vida_max,
          "vida_max": vida_max,
          "radio": random.randint(2, 4),
          "color": random.choice(colores),
        }
      )

  def _registrar_eliminacion(self, entidad) -> None:
    """Suma puntuacion y genera particulas al destruir un asteroide o Boss."""
    self.puntuacion += getattr(entidad, "puntos", 1)
    if self.puntuacion > self.mejor_puntuacion:
      self.mejor_puntuacion = self.puntuacion

    pos = tuple(entidad.body.position)
    if getattr(entidad, "es_boss", False):
      self.bosses_derrotados += 1
      if self.sfx_explosion_boss is not None:
        self.sfx_explosion_boss.play()
      self._crear_particulas(
        pos,
        cantidad=20,
        colores=((255, 90, 60), (255, 190, 75), (255, 245, 200)),
        velocidad_max=220.0,
        vida_max=0.55,
      )
    else:
      self._crear_particulas(pos, cantidad=8)

  def _activar_escudo_rotura(self) -> None:
    """Reproduce explosion suave y particulas al romperse el escudo de 1 hit."""
    if self.sfx_explosion_boss is not None:
      self.sfx_explosion_boss.play()
    self._crear_particulas(
      tuple(self.nave.body.position),
      cantidad=14,
      colores=((110, 245, 195), (255, 220, 120), (235, 250, 255)),
      velocidad_max=180.0,
      vida_max=0.4,
    )

  def al_chocar(self, arbiter, space, data):
    # La invencibilidad protege la nave; destruye asteroides normales al tocarlos
    # y aplica 1 hit con breve cooldown al Asteroide Boss.
    if TipoPowerUp.INVENCIBLE in self.nave.efectos_activos:
      for shape in arbiter.shapes:
        entidad = getattr(shape, "ref", None)
        if entidad is None or entidad is self.nave or not getattr(entidad, "viva", False):
          continue
        if getattr(entidad, "es_boss", False):
          if entidad.cooldown_contacto <= 0.0:
            entidad.cooldown_contacto = COOLDOWN_CONTACTO_INVENCIBLE_BOSS
            if self.sfx_hitmarker is not None:
              self.sfx_hitmarker.play()
            if entidad.recibir_impacto(1):
              self._registrar_eliminacion(entidad)
            else:
              self._crear_particulas(
                tuple(entidad.body.position),
                cantidad=4,
                colores=((110, 220, 255), (255, 130, 90)),
                velocidad_max=110.0,
                vida_max=0.2,
              )
        else:
          if entidad.recibir_impacto(entidad.vida):
            if self.sfx_hitmarker is not None:
              self.sfx_hitmarker.play()
            self._registrar_eliminacion(entidad)
      return False

    if self.nave.tiempo_inmune_escudo > 0.0:
      return False

    if self.nave.consumir_escudo():
      for shape in arbiter.shapes:
        entidad = getattr(shape, "ref", None)
        if entidad is not None and entidad is not self.nave and not getattr(entidad, "es_boss", False):
          entidad.viva = False
      self._activar_escudo_rotura()
      return False

    # El callback solo cambia estados: nunca elimina cuerpos de Pymunk aqui.
    self.game_over = True
    # True indica a Pymunk que el choque debe seguir procesandose.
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
    if (
      proyectil is None
      or asteroide is None
      or not proyectil.viva
      or not asteroide.viva
    ):
      return False

    if self.sfx_hitmarker is not None:
      self.sfx_hitmarker.play()
    if not getattr(proyectil, "acerto", False):
      proyectil.acerto = True
      self.impactos_acertados += 1
    destruido = asteroide.recibir_impacto(1)
    if destruido:
      self._registrar_eliminacion(asteroide)
    else:
      self._crear_particulas(
        tuple(proyectil.body.position),
        cantidad=4,
        colores=((255, 110, 75), (255, 220, 120)),
        velocidad_max=120.0,
        vida_max=0.22,
      )

    if proyectil.rebotes_restantes > 0:
      proyectil.rebotes_restantes -= 1
      return True
    proyectil.viva = False
    return False

  def al_chocar_bola_fuego(self, arbiter, space, data):
    bola = next(
      (shape.ref for shape in arbiter.shapes if shape.collision_type == BOLA_FUEGO),
      None,
    )
    if bola is None or not bola.viva:
      return False
    if TipoPowerUp.INVENCIBLE in self.nave.efectos_activos:
      bola.viva = False
      self._crear_particulas(
        tuple(bola.body.position),
        cantidad=6,
        colores=((255, 90, 60), (120, 220, 255)),
        velocidad_max=120.0,
        vida_max=0.25,
      )
      return False
    if self.nave.tiempo_inmune_escudo > 0.0:
      bola.viva = False
      return False
    if self.nave.consumir_escudo():
      bola.viva = False
      self._activar_escudo_rotura()
      return False
    self.game_over = True
    return True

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
    for bola in self.bolas_fuego:
      bola.eliminar(self.space)
    for powerup in self.powerups:
      powerup.eliminar(self.space)
    self.asteroides.clear()
    self.proyectiles.clear()
    self.bolas_fuego.clear()
    self.powerups.clear()
    self.poderes_pendientes.clear()
    self.particulas.clear()
    self.nave.reiniciar()
    self.spawner = Spawner()
    self.game_over = False
    self.puntuacion = 0
    self.bosses_derrotados = 0
    self.disparos_totales = 0
    self.impactos_acertados = 0
    self.tiempo_final = 0.0
    self.tiempo_proximo_hit_laser = 0.0

  def proyectiles_extra_actuales(self) -> int:
    """Devuelve tiros extra: +1 cada 100 puntos y +1 por cada Boss derrotado."""
    return (self.puntuacion // PUNTOS_POR_PROYECTIL_EXTRA) + self.bosses_derrotados

  def porcentaje_acierto(self) -> float:
    """Devuelve el porcentaje de disparos que han impactado al menos una vez."""
    if self.disparos_totales <= 0:
      return 0.0
    return (self.impactos_acertados / self.disparos_totales) * 100.0

  def seleccionar_controlador(self, modo: str) -> bool:
    """Inicializa el controlador elegido en el menu inicial."""
    if self.controller is not None:
      self.controller.liberar()
      self.controller = None

    try:
      if modo == "mano":
        self.controller = HandController(ancho=self.ancho, alto=self.alto)
      else:
        self.controller = MouseController()
    except RuntimeError as exc:
      self.error_menu = str(exc)
      self.en_menu = True
      return False

    self.error_menu = ""
    self.en_menu = False
    self.reiniciar()
    self.control = self.controller.actualizar([])
    return True

  def volver_al_menu(self) -> None:
    """Libera el controlador actual y regresa al menu de seleccion."""
    if self.controller is not None:
      self.controller.liberar()
      self.controller = None
    self.reiniciar()
    self.en_menu = True
    self.error_menu = ""

  def _iniciar_musica(self) -> None:
    if not self.ruta_musica.exists() or not pygame.mixer.get_init():
      return
    try:
      pygame.mixer.music.load(str(self.ruta_musica))
      pygame.mixer.music.set_volume(VOLUMEN_MUSICA)
      pygame.mixer.music.play(-1)
    except pygame.error:
      pass

  def _salir(self) -> None:
    if pygame.mixer.get_init():
      pygame.mixer.music.stop()
    if self.controller is not None:
      self.controller.liberar()
    pygame.quit()
    sys.exit(0)

  def gestionar_eventos(self) -> None:
    # pygame.event.get vacia la cola. El controlador recibe una copia para
    # poder interpretar acciones propias o adicionales.
    eventos = pygame.event.get()
    for evento in eventos:
      if evento.type == pygame.QUIT:
        self._salir()
      if evento.type == pygame.KEYDOWN:
        if evento.key == pygame.K_ESCAPE:
          self._salir()
        if not self.en_menu and self.game_over:
          if evento.key == pygame.K_r:
            self.reiniciar()
          elif evento.key == pygame.K_m:
            self.volver_al_menu()
            return

    if self.en_menu:
      eleccion = self.menu.gestionar_eventos(eventos, pygame.mouse.get_pos())
      if eleccion is not None:
        self.seleccionar_controlador(eleccion)
      return

    # El controlador entrega ControlState al metodo actualizar.
    if self.controller is not None:
      self.control = self.controller.actualizar(eventos)

  def _actualizar_particulas(self, dt: float) -> None:
    vivas = []
    for p in self.particulas:
      p["x"] += p["vx"] * dt
      p["y"] += p["vy"] * dt
      p["vida"] -= dt
      if p["vida"] > 0.0:
        vivas.append(p)
    self.particulas = vivas

  def _aplicar_laser(self, dt: float) -> None:
    """Aplica 4 hits/s sobre los asteroides y Boss alcanzados por el haz laser."""
    if TipoPowerUp.LASER not in self.nave.efectos_activos:
      self.tiempo_proximo_hit_laser = 0.0
      return

    self.tiempo_proximo_hit_laser -= dt
    if self.tiempo_proximo_hit_laser > 0.0:
      return

    self.tiempo_proximo_hit_laser += 1.0 / LASER_HITS_POR_SEGUNDO
    inicio, fin = self.nave.obtener_rayo_laser()
    impactos = self.space.segment_query(
      inicio,
      fin,
      LASER_RADIO,
      pymunk.ShapeFilter(mask=CAT_ASTEROIDE),
    )
    alcanzados = set()
    for info in impactos:
      entidad = getattr(info.shape, "ref", None)
      if entidad is None or id(entidad) in alcanzados or not getattr(entidad, "viva", False):
        continue
      alcanzados.add(id(entidad))
      if self.sfx_hitmarker is not None:
        self.sfx_hitmarker.play()
      if entidad.recibir_impacto(1):
        self._registrar_eliminacion(entidad)
      else:
        self._crear_particulas(
          tuple(info.point),
          cantidad=4,
          colores=((255, 85, 130), (255, 220, 235)),
          velocidad_max=120.0,
          vida_max=0.18,
        )

  def actualizar(self) -> None:
    # Early return: en menu o Game Over no se mueve la nave ni se crea fisica nueva.
    if self.en_menu or self.game_over:
      return

    proyectiles_extra = self.proyectiles_extra_actuales()
    nuevos_proyectiles = self.nave.actualizar(
      self.control,
      DT,
      proyectiles_extra=proyectiles_extra,
    )
    if nuevos_proyectiles:
      self.disparos_totales += len(nuevos_proyectiles)
    self.proyectiles.extend(nuevos_proyectiles)
    self.tiempo_final += DT

    factor_tiempo = (
      FACTOR_RALENTIZAR
      if TipoPowerUp.RALENTIZAR in self.nave.efectos_activos
      else 1.0
    )
    dt_mundo = DT * factor_tiempo

    nuevo = self.spawner.actualizar(
      self.space,
      self.ancho,
      self.alto,
      self.tiempo_final,
      assets=self.assets,
    )
    if nuevo is not None:
      self.asteroides.append(nuevo)

    hay_boss = any(getattr(a, "es_boss", False) for a in self.asteroides)
    nuevo_boss = self.spawner.actualizar_boss(
      self.space,
      self.ancho,
      self.alto,
      dt_mundo,
      hay_boss_activo=hay_boss,
      assets=self.assets,
    )
    if nuevo_boss is not None:
      self.asteroides.append(nuevo_boss)

    nuevo_powerup = self.spawner.actualizar_powerup(
      self.space,
      self.ancho,
      self.alto,
      hay_powerup=bool(self.powerups),
    )
    if nuevo_powerup is not None:
      self.powerups.append(nuevo_powerup)

    objetivo_nave = tuple(self.nave.body.position)
    for asteroide in self.asteroides:
      nuevas_bolas = asteroide.actualizar(dt_mundo, objetivo_nave, self.ancho, self.alto)
      if nuevas_bolas:
        self.bolas_fuego.extend(nuevas_bolas)
    for powerup in self.powerups:
      powerup.actualizar(DT)
    self._actualizar_particulas(DT)
    self._aplicar_laser(DT)

    # step avanza el tiempo de Pymunk; se ralentiza a 0.5x con el poder RALENTIZAR.
    self.space.step(dt_mundo)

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
    for bola in list(self.bolas_fuego):
      if not bola.viva or bola.esta_fuera(self.ancho, self.alto):
        bola.eliminar(self.space)
        self.bolas_fuego.remove(bola)
    for powerup in list(self.powerups):
      if not powerup.viva:
        powerup.eliminar(self.space)
        self.powerups.remove(powerup)

  def _dibujar_fondo(self) -> None:
    self.screen.fill((8, 12, 28))
    for x, y, radio, color in self.estrellas:
      pygame.draw.circle(self.screen, color, (x, y), radio)

  def _dibujar_particulas(self) -> None:
    for p in self.particulas:
      factor = max(0.0, p["vida"] / p["vida_max"])
      radio = max(1, int(round(p["radio"] * factor)))
      color = tuple(int(c * factor) for c in p["color"])
      pygame.draw.circle(self.screen, color, (int(p["x"]), int(p["y"])), radio)

  def _dibujar_laser(self) -> None:
    if TipoPowerUp.LASER not in self.nave.efectos_activos:
      return
    inicio, fin = self.nave.obtener_rayo_laser()
    p1 = (int(inicio[0]), int(inicio[1]))
    p2 = (int(fin[0]), int(fin[1]))
    pygame.draw.line(self.screen, (180, 30, 80), p1, p2, 14)
    pygame.draw.line(self.screen, (255, 85, 135), p1, p2, 8)
    pygame.draw.line(self.screen, (255, 240, 245), p1, p2, 3)
    pygame.draw.circle(self.screen, (255, 190, 210), p1, 7)

  def _dibujar_vista_camara(self) -> None:
    if self.controller is None or not hasattr(self.controller, "obtener_vista_previa"):
      return
    miniatura = self.controller.obtener_vista_previa(160, 120)
    if miniatura is None:
      return
    x = self.ancho - miniatura.get_width() - 12
    y = self.alto - miniatura.get_height() - 12
    self.screen.blit(miniatura, (x, y))
    if self.control.accion:
      color_borde = (255, 90, 90)
    elif self.control.mano_detectada:
      color_borde = (110, 245, 195)
    else:
      color_borde = (130, 145, 170)
    pygame.draw.rect(
      self.screen,
      color_borde,
      (x - 2, y - 2, miniatura.get_width() + 4, miniatura.get_height() + 4),
      2,
    )
    # Mira en pantalla para facilitar el apuntado con la mano.
    mx, my = int(self.control.posicion[0]), int(self.control.posicion[1])
    pygame.draw.circle(self.screen, color_borde, (mx, my), 10, 2)
    pygame.draw.circle(self.screen, color_borde, (mx, my), 2)

  def dibujar(self) -> None:
    self._dibujar_fondo()
    if self.en_menu:
      self.menu.dibujar(self.screen, pygame.mouse.get_pos(), self.error_menu)
    elif not self.game_over:
      if TipoPowerUp.RALENTIZAR in self.nave.efectos_activos:
        pygame.draw.rect(self.screen, (130, 105, 235), (0, 0, self.ancho, self.alto), 4)
      for powerup in self.powerups:
        powerup.dibujar(self.screen)
      for asteroide in self.asteroides:
        asteroide.dibujar(self.screen)
      for proyectil in self.proyectiles:
        proyectil.dibujar(self.screen)
      for bola in self.bolas_fuego:
        bola.dibujar(self.screen)
      self._dibujar_laser()
      self.nave.dibujar(self.screen)
      self._dibujar_particulas()
      self._dibujar_vista_camara()

      hay_boss = any(getattr(a, "es_boss", False) for a in self.asteroides)
      self.hud.dibujar(
        self.screen,
        self.tiempo_final,
        self.nave.efectos_activos,
        puntuacion=self.puntuacion,
        tiempo_hasta_boss=self.spawner.tiempo_hasta_boss,
        hay_boss=hay_boss,
        escudo_activo=self.nave.escudo_activo,
        porcentaje_acierto=self.porcentaje_acierto(),
        nivel_disparo=1 + self.proyectiles_extra_actuales(),
      )
    else:
      titulo = self.fuente_grande.render("GAME OVER", True, (255, 90, 90))
      puntos = self.fuente.render(
        f"Puntos: {self.puntuacion}   |   Récord: {self.mejor_puntuacion}",
        True,
        (255, 220, 95),
      )
      tiempo = self.fuente.render(
        f"Tiempo: {self.tiempo_final:.1f}s   |   Acierto: {self.porcentaje_acierto():.0f}%",
        True,
        (235, 245, 255),
      )
      reinicio = self.fuente.render(
        "Pulsa R para reiniciar   |   M para menú",
        True,
        (140, 220, 255),
      )
      cx = self.ancho // 2
      self.screen.blit(titulo, titulo.get_rect(center=(cx, 210)))
      self.screen.blit(puntos, puntos.get_rect(center=(cx, 270)))
      self.screen.blit(tiempo, tiempo.get_rect(center=(cx, 310)))
      self.screen.blit(reinicio, reinicio.get_rect(center=(cx, 365)))

    pygame.display.flip()

  def ejecutar(self) -> None:
    self._iniciar_musica()
    if not self.en_menu and self.controller is not None:
      self.control = self.controller.actualizar([])
    while True:
      self.gestionar_eventos()
      self.actualizar()
      self.dibujar()
      self.clock.tick(FPS)
