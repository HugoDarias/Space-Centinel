"""Controlador de entrada por camara usando MediaPipe Tasks y OpenCV.

Mapea la mano detectada en la webcam a ControlState:
  - Centro de la palma (landmark 9): apunta la nave hacia esa coordenada.
  - Pinza (pulgar + indice) o mano cerrada (puno): dispara (accion=True).
  - Teclas W/A/S/D: mueven la nave con vector normalizado.
"""

import math
from pathlib import Path
import time

import pygame

from config import ALTO, ANCHO
from .base_controller import InputController
from .control_state import ControlState


class HandController(InputController):
  MODEL_REL_PATH = Path("models") / "hand_landmarker.task"
  MARGEN_ACTIVO = 0.12
  SUAVIZADO = 0.45
  UMBRAL_PINZA = 0.065

  def __init__(
    self,
    camera_index: int = 0,
    model_path: Path | str | None = None,
    ancho: int = ANCHO,
    alto: int = ALTO,
  ):
    self.ancho = ancho
    self.alto = alto
    self.ultima_posicion = (ancho / 2.0, alto / 2.0)
    self.mano_detectada = False
    self.disparando = False
    self._ultimo_frame_rgb = None
    self._ultimo_timestamp_ms = 0
    self._cap = None
    self._landmarker = None

    try:
      import cv2
      import mediapipe as mp
      from mediapipe.tasks.python import BaseOptions
      from mediapipe.tasks.python.vision import (
        HandLandmarker,
        HandLandmarkerOptions,
        RunningMode,
      )
    except ImportError as exc:
      raise RuntimeError(
        "Faltan mediapipe u opencv-python para usar HandController."
      ) from exc

    self._cv2 = cv2
    self._mp = mp

    if model_path is None:
      ruta_modelo = Path(__file__).resolve().parent.parent / self.MODEL_REL_PATH
    else:
      ruta_modelo = Path(model_path)

    if not ruta_modelo.exists():
      raise RuntimeError(
        f"No se encontro el modelo de MediaPipe en: {ruta_modelo}"
      )

    # En Windows CAP_DSHOW evita bloqueos largos al abrir la webcam.
    cap = cv2.VideoCapture(camera_index, cv2.CAP_DSHOW)
    if not cap.isOpened():
      cap.release()
      cap = cv2.VideoCapture(camera_index)
    if not cap.isOpened():
      cap.release()
      raise RuntimeError("No se pudo abrir la camara web.")

    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    self._cap = cap

    opciones = HandLandmarkerOptions(
      base_options=BaseOptions(model_asset_path=str(ruta_modelo)),
      running_mode=RunningMode.VIDEO,
      num_hands=1,
      min_hand_detection_confidence=0.5,
      min_hand_presence_confidence=0.5,
      min_tracking_confidence=0.5,
    )
    self._landmarker = HandLandmarker.create_from_options(opciones)

  @classmethod
  def extraer_posicion(
    cls,
    landmarks,
    ancho: int = ANCHO,
    alto: int = ALTO,
  ) -> tuple[float, float]:
    """Convierte el centro de la palma (landmark 9) en coordenadas de ventana."""
    palma = landmarks[9]
    margen = cls.MARGEN_ACTIVO
    rango = max(0.01, 1.0 - 2.0 * margen)
    nx = max(0.0, min(1.0, (palma.x - margen) / rango))
    ny = max(0.0, min(1.0, (palma.y - margen) / rango))
    return (nx * ancho, ny * alto)

  @classmethod
  def detectar_disparo(cls, landmarks) -> bool:
    """Detecta pinza (pulgar + indice) o puno cerrado (>=3 dedos doblados)."""
    pulgar = landmarks[4]
    indice = landmarks[8]
    dist_pinza = math.hypot(pulgar.x - indice.x, pulgar.y - indice.y)
    if dist_pinza < cls.UMBRAL_PINZA:
      return True

    muneca = landmarks[0]
    dedos_doblados = 0
    for punta_idx, pip_idx in ((8, 6), (12, 10), (16, 14), (20, 18)):
      punta = landmarks[punta_idx]
      pip = landmarks[pip_idx]
      dist_punta = math.hypot(punta.x - muneca.x, punta.y - muneca.y)
      dist_pip = math.hypot(pip.x - muneca.x, pip.y - muneca.y)
      if dist_punta < dist_pip:
        dedos_doblados += 1
    return dedos_doblados >= 3

  @staticmethod
  def _leer_movimiento_wasd() -> tuple[float, float]:
    teclas = pygame.key.get_pressed()
    mov_x = 0.0
    mov_y = 0.0
    if teclas[pygame.K_a]:
      mov_x -= 1.0
    if teclas[pygame.K_d]:
      mov_x += 1.0
    if teclas[pygame.K_w]:
      mov_y -= 1.0
    if teclas[pygame.K_s]:
      mov_y += 1.0
    longitud = math.hypot(mov_x, mov_y)
    if longitud > 0.0:
      mov_x /= longitud
      mov_y /= longitud
    return (mov_x, mov_y)

  def actualizar(self, eventos: list) -> ControlState:
    movimiento = self._leer_movimiento_wasd()
    if self._cap is None or self._landmarker is None:
      return ControlState(
        posicion=self.ultima_posicion,
        accion=False,
        mano_detectada=False,
        movimiento=movimiento,
      )

    ok, frame = self._cap.read()
    if not ok or frame is None:
      return ControlState(
        posicion=self.ultima_posicion,
        accion=False,
        mano_detectada=False,
        movimiento=movimiento,
      )

    # Efecto espejo para que mover la mano a la derecha apunte a la derecha.
    frame = self._cv2.flip(frame, 1)
    frame_rgb = self._cv2.cvtColor(frame, self._cv2.COLOR_BGR2RGB)
    self._ultimo_frame_rgb = frame_rgb

    timestamp_ms = int(time.monotonic() * 1000)
    if timestamp_ms <= self._ultimo_timestamp_ms:
      timestamp_ms = self._ultimo_timestamp_ms + 1
    self._ultimo_timestamp_ms = timestamp_ms

    mp_img = self._mp.Image(
      image_format=self._mp.ImageFormat.SRGB,
      data=frame_rgb,
    )
    resultado = self._landmarker.detect_for_video(mp_img, timestamp_ms)

    if resultado.hand_landmarks:
      landmarks = resultado.hand_landmarks[0]
      objetivo_x, objetivo_y = self.extraer_posicion(
        landmarks,
        self.ancho,
        self.alto,
      )
      px = self.ultima_posicion[0] + (objetivo_x - self.ultima_posicion[0]) * self.SUAVIZADO
      py = self.ultima_posicion[1] + (objetivo_y - self.ultima_posicion[1]) * self.SUAVIZADO
      self.ultima_posicion = (px, py)
      self.mano_detectada = True
      self.disparando = self.detectar_disparo(landmarks)
    else:
      self.mano_detectada = False
      self.disparando = False

    return ControlState(
      posicion=self.ultima_posicion,
      accion=self.disparando,
      mano_detectada=self.mano_detectada,
      movimiento=movimiento,
    )

  def obtener_vista_previa(
    self,
    ancho: int = 160,
    alto: int = 120,
  ) -> pygame.Surface | None:
    """Devuelve una miniatura Pygame del ultimo frame de la webcam."""
    if self._ultimo_frame_rgb is None:
      return None
    peq = self._cv2.resize(self._ultimo_frame_rgb, (ancho, alto))
    return pygame.image.frombuffer(peq.tobytes(), (ancho, alto), "RGB").convert()

  def liberar(self) -> None:
    if self._landmarker is not None:
      try:
        self._landmarker.close()
      except Exception:
        pass
      self._landmarker = None
    if self._cap is not None:
      try:
        self._cap.release()
      except Exception:
        pass
      self._cap = None
