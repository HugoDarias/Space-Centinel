import os
import unittest
from unittest.mock import patch

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame
import pymunk

from config import (
  CADENCIA_DISPARO_BOSS,
  ESCALA_BOSS,
  INTERVALO_BOSS,
  PARED,
  PUNTOS_ASTEROIDE,
  PUNTOS_BOSS,
  VIDA_BOSS,
)
from core.assets import AssetManager
from core.game import Juego
from core.spawner import Spawner
from entities.asteroide import Asteroide
from entities.asteroide_boss import AsteroideBoss
from entities.bola_fuego import BolaFuego
from entities.nave import Nave
from entities.powerup import PowerUp, TipoPowerUp
from entities.proyectil import Proyectil
from input.control_state import ControlState
from input.hand_controller import HandController
from input.mouse_controller import MouseController


class FakeKeys:
  def __init__(self, pressed):
    self.pressed = pressed

  def __getitem__(self, key):
    return key in self.pressed


class FakeArbiter:
  def __init__(self, *shapes):
    self.shapes = shapes


class GameplayTests(unittest.TestCase):
  @classmethod
  def setUpClass(cls):
    pygame.init()
    pygame.display.set_mode((800, 600))

  @classmethod
  def tearDownClass(cls):
    pygame.quit()

  def test_wasd_movement_is_normalized_and_mouse_remains_aim(self):
    pressed = {pygame.K_w, pygame.K_d}
    with (
      patch("pygame.mouse.get_pos", return_value=(650, 200)),
      patch("pygame.mouse.get_pressed", return_value=(False, False, False)),
      patch("pygame.key.get_pressed", return_value=FakeKeys(pressed)),
    ):
      control = MouseController().actualizar([])

    self.assertEqual(control.posicion, (650, 200))
    self.assertAlmostEqual(control.movimiento[0], 2 ** -0.5)
    self.assertAlmostEqual(control.movimiento[1], -(2 ** -0.5))

    nave = Nave(pymunk.Space())
    nave.actualizar(control, 0.1)
    self.assertGreater(nave.body.position.x, 400)
    self.assertLess(nave.body.position.y, 300)
    self.assertNotEqual(nave.angulo, 0)

  def test_left_click_fires_once_until_released(self):
    nave = Nave(pymunk.Space())
    control = ControlState(posicion=(700, 300), accion=True)

    self.assertEqual(len(nave.actualizar(control, 1 / 60)), 1)
    self.assertEqual(len(nave.actualizar(control, 1 / 60)), 0)
    nave.actualizar(ControlState(posicion=(700, 300)), 1 / 60)
    self.assertEqual(len(nave.actualizar(control, 1 / 60)), 1)

  def test_powerups_change_ship_and_projectile_behavior_then_expire(self):
    nave = Nave(pymunk.Space())
    nave.activar_poder(TipoPowerUp.MINI_DOBLE)
    nave.activar_poder(TipoPowerUp.REBOTE_3)
    self.assertEqual(nave.radio, 11)
    self.assertEqual(nave.efectos_activos[TipoPowerUp.MINI_DOBLE], 8.0)
    self.assertEqual(nave.efectos_activos[TipoPowerUp.REBOTE_3], 10.0)

    control = ControlState(posicion=(700, 300), accion=True)
    disparos = nave.actualizar(control, 1 / 60)
    self.assertEqual(len(disparos), 2)
    self.assertTrue(all(disparo.rebotes_restantes == 3 for disparo in disparos))

    nave._actualizar_efectos(8.1)
    self.assertEqual(nave.radio, 22)
    self.assertNotIn(TipoPowerUp.MINI_DOBLE, nave.efectos_activos)
    self.assertIn(TipoPowerUp.REBOTE_3, nave.efectos_activos)
    nave._actualizar_efectos(2.0)
    self.assertFalse(nave.efectos_activos)

  def test_spawner_creates_powerup_only_when_none_is_active(self):
    spawner = Spawner()
    spawner.contador_powerup = 2
    space = pymunk.Space()

    self.assertIsNone(spawner.actualizar_powerup(space, 800, 600, True))
    self.assertEqual(spawner.contador_powerup, 2)

    spawner.contador_powerup = 1
    with (
      patch("core.spawner.random.randint", side_effect=(600, 400, 300)),
      patch("core.spawner.random.choice", return_value=TipoPowerUp.REBOTE_3),
    ):
      powerup = spawner.actualizar_powerup(space, 800, 600, False)

    self.assertIsInstance(powerup, PowerUp)
    self.assertEqual(powerup.tipo, TipoPowerUp.REBOTE_3)
    self.assertEqual(tuple(powerup.body.position), (400, 300))
    self.assertEqual(spawner.contador_powerup, 600)

  def test_collecting_powerup_activates_it_after_physics_step(self):
    juego = Juego(MouseController())
    pickup = PowerUp(
      juego.space,
      tipo=TipoPowerUp.MINI_DOBLE,
      posicion=(400, 300),
    )
    juego.powerups.append(pickup)
    juego.control = ControlState(posicion=(700, 300))
    juego.actualizar()

    self.assertEqual(juego.nave.radio, 11)
    self.assertIn(TipoPowerUp.MINI_DOBLE, juego.nave.efectos_activos)
    self.assertFalse(juego.powerups)

  def test_projectile_consumes_bounces_on_wall(self):
    juego = Juego(MouseController())
    proyectil = Proyectil(juego.space, (400, 300), 0, rebotes=2)
    pared = next(shape for shape in juego.paredes if shape.collision_type == PARED)

    should_bounce = juego.al_rebotar_pared(
      FakeArbiter(proyectil.shape, pared),
      juego.space,
      None,
    )

    self.assertTrue(should_bounce)
    self.assertEqual(proyectil.rebotes_restantes, 1)

  def test_invincibility_destroys_asteroids_without_game_over(self):
    juego = Juego(MouseController())
    asteroide = Asteroide(juego.space, 800, 600)
    juego.asteroides.append(asteroide)
    juego.nave.activar_poder(TipoPowerUp.INVENCIBLE)

    should_process = juego.al_chocar(
      FakeArbiter(juego.nave.shape, asteroide.shape),
      juego.space,
      None,
    )

    self.assertFalse(should_process)
    self.assertFalse(asteroide.viva)
    self.assertFalse(juego.game_over)

  def test_restart_clears_active_powerups_and_restores_ship(self):
    juego = Juego(MouseController())
    juego.nave.activar_poder(TipoPowerUp.MINI_DOBLE)
    juego.nave.activar_poder(TipoPowerUp.INVENCIBLE)
    juego.powerups.append(
      PowerUp(
        juego.space,
        tipo=TipoPowerUp.REBOTE_3,
        posicion=(100, 100),
      )
    )
    juego.game_over = True

    juego.reiniciar()

    self.assertFalse(juego.nave.efectos_activos)
    self.assertEqual(juego.nave.radio, 22)
    self.assertFalse(juego.powerups)
    self.assertFalse(juego.game_over)

  def test_projectile_destroys_asteroid_and_uses_one_bounce(self):
    juego = Juego(MouseController())
    proyectil = Proyectil(juego.space, (400, 300), 0, rebotes=2)
    asteroide = Asteroide(juego.space, 800, 600)

    should_bounce = juego.al_disparar_asteroide(
      FakeArbiter(proyectil.shape, asteroide.shape),
      juego.space,
      None,
    )

    self.assertTrue(should_bounce)
    self.assertFalse(asteroide.viva)
    self.assertEqual(proyectil.rebotes_restantes, 1)
    self.assertEqual(juego.puntuacion, PUNTOS_ASTEROIDE)

  def test_asset_manager_loads_sprites_with_transparent_background(self):
    assets = AssetManager()
    for nombre in ("nave", "asteroide", "boss", "bola_fuego"):
      sprite = assets.obtener_base(nombre)
      self.assertIsNotNone(sprite, f"Falta el sprite base: {nombre}")
      w, h = sprite.get_size()
      self.assertGreater(w, 10)
      self.assertGreater(h, 10)
      # Las esquinas deben ser transparentes tras limpiar fondo/damero.
      self.assertEqual(sprite.get_at((0, 0)).a, 0, f"Esquina opaca en {nombre}")
      self.assertGreater(
        sprite.get_at((w // 2, h // 2)).a,
        0,
        f"Centro transparente en {nombre}",
      )

    self.assertIs(assets.obtener_nave(22), assets.obtener_nave(22))
    self.assertIs(assets.obtener_boss(46), assets.obtener_boss(46))

  def test_score_increments_once_per_asteroid_and_resets_keeping_best(self):
    juego = Juego(MouseController())
    asteroide = Asteroide(juego.space, 800, 600)
    proy1 = Proyectil(juego.space, (400, 300), 0)
    proy2 = Proyectil(juego.space, (400, 300), 0)

    juego.al_disparar_asteroide(
      FakeArbiter(proy1.shape, asteroide.shape),
      juego.space,
      None,
    )
    # Un segundo impacto en el mismo frame no debe duplicar puntos.
    juego.al_disparar_asteroide(
      FakeArbiter(proy2.shape, asteroide.shape),
      juego.space,
      None,
    )
    self.assertEqual(juego.puntuacion, PUNTOS_ASTEROIDE)
    self.assertEqual(juego.mejor_puntuacion, PUNTOS_ASTEROIDE)

    juego.reiniciar()
    self.assertEqual(juego.puntuacion, 0)
    self.assertEqual(juego.mejor_puntuacion, PUNTOS_ASTEROIDE)

  def test_boss_spawns_every_15_seconds_when_none_is_active(self):
    spawner = Spawner()
    space = pymunk.Space()

    self.assertIsNone(spawner.actualizar_boss(space, 800, 600, 14.9, False))
    boss = spawner.actualizar_boss(space, 800, 600, 0.2, False)
    self.assertIsInstance(boss, AsteroideBoss)
    self.assertEqual(boss.vida, VIDA_BOSS)
    self.assertEqual(spawner.tiempo_hasta_boss, INTERVALO_BOSS)

    # Mientras el Boss sigue activo no aparece otro.
    self.assertIsNone(spawner.actualizar_boss(space, 800, 600, 20.0, True))
    self.assertEqual(spawner.tiempo_hasta_boss, INTERVALO_BOSS)

  def test_boss_requires_10_hits_and_awards_points_on_defeat(self):
    juego = Juego(MouseController())
    boss = AsteroideBoss(juego.space, 800, 600, posicion=(300, 250))
    juego.asteroides.append(boss)

    for intento in range(VIDA_BOSS - 1):
      proyectil = Proyectil(juego.space, (300, 250), 0)
      juego.al_disparar_asteroide(
        FakeArbiter(proyectil.shape, boss.shape),
        juego.space,
        None,
      )
      self.assertTrue(boss.viva, f"Boss murio demasiado pronto en hit {intento + 1}")
      self.assertEqual(boss.vida, VIDA_BOSS - (intento + 1))
      self.assertEqual(juego.puntuacion, 0)

    ultimo = Proyectil(juego.space, (300, 250), 0)
    juego.al_disparar_asteroide(
      FakeArbiter(ultimo.shape, boss.shape),
      juego.space,
      None,
    )
    self.assertFalse(boss.viva)
    self.assertEqual(boss.vida, 0)
    self.assertEqual(juego.puntuacion, PUNTOS_BOSS)

  def test_boss_fires_fireball_and_collision_respects_invincibility(self):
    juego = Juego(MouseController())
    boss = AsteroideBoss(
      juego.space,
      800,
      600,
      posicion=(200, 200),
      cadencia_disparo=1.0,
    )
    boss.tiempo_disparo = 0.05

    bolas = boss.actualizar(0.1, (400, 300), 800, 600)
    self.assertEqual(len(bolas), 1)
    bola = bolas[0]
    self.assertIsInstance(bola, BolaFuego)
    # La bola debe moverse hacia la nave (abajo-derecha desde (200, 200)).
    self.assertGreater(bola.body.velocity.x, 0)
    self.assertGreater(bola.body.velocity.y, 0)

    # Con invencibilidad la bola se destruye sin Game Over.
    juego.nave.activar_poder(TipoPowerUp.INVENCIBLE)
    should_process = juego.al_chocar_bola_fuego(
      FakeArbiter(juego.nave.shape, bola.shape),
      juego.space,
      None,
    )
    self.assertFalse(should_process)
    self.assertFalse(bola.viva)
    self.assertFalse(juego.game_over)

    # Sin invencibilidad provoca Game Over.
    juego.nave.efectos_activos.clear()
    bola2 = BolaFuego(juego.space, (400, 300), 0)
    should_process = juego.al_chocar_bola_fuego(
      FakeArbiter(juego.nave.shape, bola2.shape),
      juego.space,
      None,
    )
    self.assertTrue(should_process)
    self.assertTrue(juego.game_over)

  def test_invincibility_vs_boss_protects_ship_and_deals_one_hit(self):
    juego = Juego(MouseController())
    boss = AsteroideBoss(juego.space, 800, 600, posicion=(400, 300))
    juego.nave.activar_poder(TipoPowerUp.INVENCIBLE)

    should_process = juego.al_chocar(
      FakeArbiter(juego.nave.shape, boss.shape),
      juego.space,
      None,
    )
    self.assertFalse(should_process)
    self.assertFalse(juego.game_over)
    self.assertTrue(boss.viva)
    self.assertEqual(boss.vida, VIDA_BOSS - 1)
    self.assertGreater(boss.cooldown_contacto, 0.0)

  def test_hitmarker_and_boss_explosion_trigger_on_combat_events(self):
    juego = Juego(MouseController())
    self.assertTrue(juego.ruta_musica.exists())
    self.assertIsNotNone(juego.sfx_hitmarker)
    self.assertIsNotNone(juego.sfx_explosion_boss)

    boss = AsteroideBoss(juego.space, 800, 600, posicion=(300, 250))
    boss.vida = 2
    juego.asteroides.append(boss)

    with (
      patch.object(juego, "sfx_hitmarker") as mock_hit,
      patch.object(juego, "sfx_explosion_boss") as mock_boom,
    ):
      p1 = Proyectil(juego.space, (300, 250), 0)
      juego.al_disparar_asteroide(
        FakeArbiter(p1.shape, boss.shape),
        juego.space,
        None,
      )
      self.assertEqual(mock_hit.play.call_count, 1)
      self.assertEqual(mock_boom.play.call_count, 0)

      p2 = Proyectil(juego.space, (300, 250), 0)
      juego.al_disparar_asteroide(
        FakeArbiter(p2.shape, boss.shape),
        juego.space,
        None,
      )
      self.assertEqual(mock_hit.play.call_count, 2)
      self.assertEqual(mock_boom.play.call_count, 1)

  def test_shield_blocks_one_hit_plays_explosion_and_second_hit_causes_game_over(self):
    juego = Juego(MouseController())
    juego.nave.activar_poder(TipoPowerUp.ESCUDO)
    self.assertTrue(juego.nave.escudo_activo)

    asteroide1 = Asteroide(juego.space, 800, 600, posicion=(400, 300))
    with patch.object(juego, "sfx_explosion_boss") as mock_boom:
      should_process = juego.al_chocar(
        FakeArbiter(juego.nave.shape, asteroide1.shape),
        juego.space,
        None,
      )
      self.assertFalse(should_process)
      self.assertFalse(juego.game_over)
      self.assertFalse(juego.nave.escudo_activo)
      self.assertFalse(asteroide1.viva)
      self.assertEqual(mock_boom.play.call_count, 1)

    # Tras agotarse la breve inmunidad post-escudo, el siguiente impacto mata.
    juego.nave.tiempo_inmune_escudo = 0.0
    bola = BolaFuego(juego.space, (400, 300), 0)
    should_process = juego.al_chocar_bola_fuego(
      FakeArbiter(juego.nave.shape, bola.shape),
      juego.space,
      None,
    )
    self.assertTrue(should_process)
    self.assertTrue(juego.game_over)

  def test_boss_scales_health_and_fire_rate_by_1_5x_each_spawn(self):
    spawner = Spawner()
    space = pymunk.Space()

    boss1 = spawner.actualizar_boss(space, 800, 600, INTERVALO_BOSS, False)
    boss2 = spawner.actualizar_boss(space, 800, 600, INTERVALO_BOSS, False)
    boss3 = spawner.actualizar_boss(space, 800, 600, INTERVALO_BOSS, False)

    self.assertEqual(boss1.vida, VIDA_BOSS)
    self.assertAlmostEqual(boss1.cadencia_disparo, CADENCIA_DISPARO_BOSS)
    self.assertEqual(boss2.vida, round(VIDA_BOSS * ESCALA_BOSS))
    self.assertAlmostEqual(boss2.cadencia_disparo, CADENCIA_DISPARO_BOSS / ESCALA_BOSS)
    self.assertEqual(boss3.vida, round(VIDA_BOSS * (ESCALA_BOSS ** 2)))
    self.assertAlmostEqual(
      boss3.cadencia_disparo,
      CADENCIA_DISPARO_BOSS / (ESCALA_BOSS ** 2),
    )

  def test_time_slow_halves_world_physics_step(self):
    juego_normal = Juego(MouseController())
    juego_lento = Juego(MouseController())
    juego_lento.nave.activar_poder(TipoPowerUp.RALENTIZAR)

    ast_normal = Asteroide(juego_normal.space, 800, 600, posicion=(200, 200))
    ast_lento = Asteroide(juego_lento.space, 800, 600, posicion=(200, 200))
    ast_normal.body.velocity = (120.0, 0.0)
    ast_lento.body.velocity = (120.0, 0.0)
    juego_normal.asteroides.append(ast_normal)
    juego_lento.asteroides.append(ast_lento)
    juego_normal.control = ControlState(posicion=(700, 300))
    juego_lento.control = ControlState(posicion=(700, 300))

    juego_normal.actualizar()
    juego_lento.actualizar()

    dx_normal = ast_normal.body.position.x - 200.0
    dx_lento = ast_lento.body.position.x - 200.0
    self.assertAlmostEqual(dx_lento, dx_normal * 0.5, places=3)

  def test_laser_lasts_4_seconds_and_deals_4_hits_per_second(self):
    juego = Juego(MouseController())
    juego.nave.activar_poder(TipoPowerUp.LASER)
    self.assertAlmostEqual(juego.nave.efectos_activos[TipoPowerUp.LASER], 4.0)

    boss = AsteroideBoss(juego.space, 800, 600, posicion=(600, 300), vida=20)
    boss.body.velocity = (0.0, 0.0)
    juego.asteroides.append(boss)
    juego.control = ControlState(posicion=(600, 300))

    # 60 frames = 1.0 segundo -> exactamente 4 hits al Boss.
    for _ in range(60):
      juego.actualizar()

    self.assertEqual(boss.vida, 16)
    self.assertAlmostEqual(juego.nave.efectos_activos[TipoPowerUp.LASER], 3.0, places=2)

  def test_every_100_points_adds_one_extra_projectile_per_shot(self):
    juego = Juego(MouseController())
    juego.control = ControlState(posicion=(700, 300), accion=True)

    juego.puntuacion = 0
    juego.actualizar()
    self.assertEqual(len(juego.proyectiles), 1)

    # Soltar y volver a disparar con 100 pts -> 2 proyectiles.
    juego.proyectiles.clear()
    juego.control = ControlState(posicion=(700, 300), accion=False)
    juego.actualizar()
    juego.puntuacion = 100
    juego.control = ControlState(posicion=(700, 300), accion=True)
    juego.actualizar()
    self.assertEqual(len(juego.proyectiles), 2)

    # Soltar y volver a disparar con 250 pts -> 3 proyectiles.
    juego.proyectiles.clear()
    juego.control = ControlState(posicion=(700, 300), accion=False)
    juego.actualizar()
    juego.puntuacion = 250
    juego.control = ControlState(posicion=(700, 300), accion=True)
    juego.actualizar()
    self.assertEqual(len(juego.proyectiles), 3)

  def test_shot_accuracy_percentage_tracks_hits_without_exceeding_100(self):
    juego = Juego(MouseController())
    self.assertEqual(juego.porcentaje_acierto(), 0.0)

    # Dispara 2 veces en total (una con rebote).
    juego.control = ControlState(posicion=(700, 300), accion=True)
    juego.actualizar()
    juego.control = ControlState(posicion=(700, 300), accion=False)
    juego.actualizar()
    juego.control = ControlState(posicion=(700, 300), accion=True)
    juego.actualizar()
    self.assertEqual(juego.disparos_totales, 2)

    # El primer proyectil acierta dos asteroides (por rebote): cuenta como 1 tiro acertado -> 50%.
    proy = juego.proyectiles[0]
    proy.rebotes_restantes = 2
    ast1 = Asteroide(juego.space, 800, 600, posicion=(500, 300))
    ast2 = Asteroide(juego.space, 800, 600, posicion=(550, 300))
    juego.al_disparar_asteroide(FakeArbiter(proy.shape, ast1.shape), juego.space, None)
    juego.al_disparar_asteroide(FakeArbiter(proy.shape, ast2.shape), juego.space, None)
    self.assertAlmostEqual(juego.porcentaje_acierto(), 50.0)

    juego.reiniciar()
    self.assertEqual(juego.disparos_totales, 0)
    self.assertEqual(juego.impactos_acertados, 0)
    self.assertEqual(juego.porcentaje_acierto(), 0.0)

  def test_defeating_boss_grants_plus_one_projectile_per_shot(self):
    juego = Juego(MouseController())
    boss = AsteroideBoss(juego.space, 800, 600, posicion=(300, 250), vida=1)
    juego.asteroides.append(boss)

    proy = Proyectil(juego.space, (300, 250), 0)
    juego.al_disparar_asteroide(FakeArbiter(proy.shape, boss.shape), juego.space, None)
    self.assertFalse(boss.viva)
    self.assertEqual(juego.bosses_derrotados, 1)
    self.assertEqual(juego.proyectiles_extra_actuales(), 1)

    juego.control = ControlState(posicion=(700, 300), accion=True)
    juego.actualizar()
    self.assertEqual(len(juego.proyectiles), 2)

    juego.reiniciar()
    self.assertEqual(juego.bosses_derrotados, 0)
    self.assertEqual(juego.proyectiles_extra_actuales(), 0)

  def test_hand_controller_landmark_aim_and_gestures(self):
    class Punto:
      def __init__(self, x, y):
        self.x = x
        self.y = y

    # Mano abierta centrada (puntas lejos de la muneca y pulgar separado del indice).
    abierta = [Punto(0.5, 0.8)] * 21
    abierta[0] = Punto(0.5, 0.85)  # muneca
    abierta[4] = Punto(0.30, 0.55)  # pulgar
    abierta[9] = Punto(0.50, 0.50)  # centro de palma
    for punta, pip in ((8, 6), (12, 10), (16, 14), (20, 18)):
      abierta[pip] = Punto(0.5, 0.55)
      abierta[punta] = Punto(0.5, 0.25)

    pos = HandController.extraer_posicion(abierta, 800, 600)
    self.assertAlmostEqual(pos[0], 400.0, places=1)
    self.assertAlmostEqual(pos[1], 300.0, places=1)
    self.assertFalse(HandController.detectar_disparo(abierta))

    # Pinza (pulgar junto al indice) dispara.
    pinza = list(abierta)
    pinza[4] = Punto(0.50, 0.27)
    pinza[8] = Punto(0.51, 0.26)
    self.assertTrue(HandController.detectar_disparo(pinza))

    # Puno cerrado (puntas mas cerca de la muneca que los PIP) dispara.
    puno = list(abierta)
    for punta, pip in ((8, 6), (12, 10), (16, 14), (20, 18)):
      puno[pip] = Punto(0.5, 0.50)
      puno[punta] = Punto(0.5, 0.70)
    self.assertTrue(HandController.detectar_disparo(puno))

  def test_start_menu_selects_mouse_or_handles_missing_camera_gracefully(self):
    juego = Juego()
    self.assertTrue(juego.en_menu)
    self.assertIsNone(juego.controller)

    # Error al abrir camara mantiene el menu abierto y muestra mensaje.
    with patch("core.game.HandController", side_effect=RuntimeError("Sin cámara")):
      ok = juego.seleccionar_controlador("mano")
    self.assertFalse(ok)
    self.assertTrue(juego.en_menu)
    self.assertIn("Sin cámara", juego.error_menu)

    # Elegir raton arranca la partida con MouseController.
    with (
      patch("pygame.mouse.get_pos", return_value=(400, 300)),
      patch("pygame.mouse.get_pressed", return_value=(False, False, False)),
      patch("pygame.key.get_pressed", return_value=FakeKeys(set())),
    ):
      ok_raton = juego.seleccionar_controlador("raton")
    self.assertTrue(ok_raton)
    self.assertFalse(juego.en_menu)
    self.assertIsInstance(juego.controller, MouseController)


if __name__ == "__main__":
  unittest.main()
