import os
import unittest
from unittest.mock import patch

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame
import pymunk

from config import PARED
from core.game import Juego
from entities.asteroide import Asteroide
from entities.nave import Nave
from entities.powerup import PowerUp, TipoPowerUp
from entities.proyectil import Proyectil
from input.control_state import ControlState
from input.mouse_controller import MouseController
from core.spawner import Spawner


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


if __name__ == "__main__":
  unittest.main()
