"""Carga, limpieza de transparencia y cache de sprites del juego.

Las imagenes originales no incluyen canal alfa real (fondos blancos opacos o
damero falso en JPEG). Este modulo elimina el fondo conectado a los bordes
una unica vez durante la carga, recorta al contenido util, normaliza la
orientacion base hacia la derecha (0 grados) y cachea las versiones escaladas.
"""

from collections import deque
from pathlib import Path

import pygame


class AssetManager:
  """Gestiona la carga unica y cacheado de sprites con transparencia limpia."""

  _CACHE_BASE_GLOBAL: dict[Path, dict[str, pygame.Surface | None]] = {}

  def __init__(self, base_dir: Path | str | None = None):
    if base_dir is None:
      self.base_dir = Path(__file__).resolve().parent.parent
    else:
      self.base_dir = Path(base_dir).resolve()

    self._cache_escala: dict[tuple[str, int], pygame.Surface] = {}
    self._cache_flash: dict[tuple[str, int], pygame.Surface] = {}

    if self.base_dir in self._CACHE_BASE_GLOBAL:
      self._base_sprites = self._CACHE_BASE_GLOBAL[self.base_dir]
    else:
      self._base_sprites: dict[str, pygame.Surface | None] = {}
      self._cargar_todos()
      self._CACHE_BASE_GLOBAL[self.base_dir] = self._base_sprites

  def _cargar_todos(self) -> None:
    self._base_sprites["nave"] = self._cargar_sprite(
      "nave.jpg",
      modo="damero",
      rotacion_base=-90.0,
      max_dim=400,
    )
    self._base_sprites["asteroide"] = self._cargar_sprite(
      "asteroide.jpg",
      modo="blanco",
      max_dim=256,
    )
    self._base_sprites["boss"] = self._cargar_sprite(
      "asteroide_boss.png",
      modo="blanco",
      max_dim=256,
    )
    self._base_sprites["bola_fuego"] = self._cargar_sprite(
      "bolas_fuego.jpg",
      modo="blanco",
      rotacion_base=45.0,
      max_dim=256,
      tinte_rojo=True,
    )

  def _cargar_sprite(
    self,
    nombre_archivo: str,
    modo: str = "blanco",
    rotacion_base: float = 0.0,
    max_dim: int = 400,
    tinte_rojo: bool = False,
  ) -> pygame.Surface | None:
    ruta = self.base_dir / nombre_archivo
    if not ruta.exists():
      return None

    superficie = pygame.image.load(str(ruta)).convert_alpha()
    ancho, alto = superficie.get_size()
    if max(ancho, alto) > max_dim:
      escala = max_dim / max(ancho, alto)
      superficie = pygame.transform.smoothscale(
        superficie,
        (max(1, int(ancho * escala)), max(1, int(alto * escala))),
      )

    limpia = self._quitar_fondo_borde(superficie, modo=modo)
    recorte = limpia.get_bounding_rect(min_alpha=24)
    if recorte.width > 0 and recorte.height > 0:
      limpia = limpia.subsurface(recorte).copy()

    if rotacion_base != 0.0:
      limpia = pygame.transform.rotate(limpia, rotacion_base)
      recorte_rot = limpia.get_bounding_rect(min_alpha=24)
      if recorte_rot.width > 0 and recorte_rot.height > 0:
        limpia = limpia.subsurface(recorte_rot).copy()

    if tinte_rojo:
      limpia = self._reforzar_rojo(limpia)

    return limpia

  @staticmethod
  def _quitar_fondo_borde(
    superficie: pygame.Surface,
    modo: str = "blanco",
  ) -> pygame.Surface:
    """Elimina el fondo conectado al perimetro mediante BFS (flood-fill)."""
    ancho, alto = superficie.get_size()
    datos = bytearray(pygame.image.tobytes(superficie, "RGBA"))
    visitado = bytearray(ancho * alto)
    es_fondo = bytearray(ancho * alto)
    cola: deque[int] = deque()

    # Precalcular clasificacion de tono por pixel para acelerar modo damero.
    estados_damero: list[int] | None = None
    if modo == "damero":
      estados_damero = [0] * (ancho * alto)
      for i in range(ancho * alto):
        off = i * 4
        r, g, b = datos[off], datos[off + 1], datos[off + 2]
        mx = max(r, g, b)
        mn = min(r, g, b)
        if (mx - mn) <= 24 and mn >= 165:
          if nmn := mn:
            if nmn >= 228:
              estados_damero[i] = 1
            elif mx <= 212:
              estados_damero[i] = -1
            else:
              estados_damero[i] = 2

    def _es_damero_2d(idx: int) -> bool:
      assert estados_damero is not None
      if datos[idx * 4 + 3] < 20:
        return True
      if estados_damero[idx] == 0:
        return False
      x = idx % ancho
      y = idx // ancho
      if x < 6 or x >= ancho - 6 or y < 6 or y >= alto - 6:
        return True

      def cuenta_alternancias_fila(ry: int) -> int:
        ultimo = 0
        cambios = 0
        inicio = ry * ancho + x
        for pos in range(inicio - 5, inicio + 6):
          est = estados_damero[pos]
          if est == 1 or est == -1:
            if ultimo != 0 and est != ultimo:
              cambios += 1
            ultimo = est
        return cambios

      def cuenta_alternancias_col(cx: int) -> int:
        ultimo = 0
        cambios = 0
        pos = (y - 5) * ancho + cx
        for _ in range(11):
          est = estados_damero[pos]
          if est == 1 or est == -1:
            if ultimo != 0 and est != ultimo:
              cambios += 1
            ultimo = est
          pos += ancho
        return cambios

      alt_x = max(
        cuenta_alternancias_fila(y),
        cuenta_alternancias_fila(y - 2),
        cuenta_alternancias_fila(y + 2),
      )
      if alt_x < 2:
        return False
      alt_y = max(
        cuenta_alternancias_col(x),
        cuenta_alternancias_col(x - 2),
        cuenta_alternancias_col(x + 2),
      )
      return alt_y >= 2

    def coincide_fondo(idx: int) -> bool:
      if modo == "damero":
        return _es_damero_2d(idx)
      off = idx * 4
      r = datos[off]
      g = datos[off + 1]
      b = datos[off + 2]
      a = datos[off + 3]
      if a < 20:
        return True
      mx = max(r, g, b)
      mn = min(r, g, b)
      # Fondo blanco con tolerancia para compresion JPEG.
      return mn >= 225 and (mx - mn) <= 28

    # Sembrar desde los 4 bordes de la imagen.
    for x in range(ancho):
      for idx in (x, (alto - 1) * ancho + x):
        if not visitado[idx] and coincide_fondo(idx):
          visitado[idx] = 1
          cola.append(idx)
    for y in range(1, alto - 1):
      for idx in (y * ancho, y * ancho + (ancho - 1)):
        if not visitado[idx] and coincide_fondo(idx):
          visitado[idx] = 1
          cola.append(idx)

    while cola:
      idx = cola.popleft()
      es_fondo[idx] = 1
      off = idx * 4
      datos[off + 3] = 0
      x = idx % ancho
      y = idx // ancho

      if x > 0:
        n = idx - 1
        if not visitado[n] and coincide_fondo(n):
          visitado[n] = 1
          cola.append(n)
      if x + 1 < ancho:
        n = idx + 1
        if not visitado[n] and coincide_fondo(n):
          visitado[n] = 1
          cola.append(n)
      if y > 0:
        n = idx - ancho
        if not visitado[n] and coincide_fondo(n):
          visitado[n] = 1
          cola.append(n)
      if y + 1 < alto:
        n = idx + ancho
        if not visitado[n] and coincide_fondo(n):
          visitado[n] = 1
          cola.append(n)

    # Limpieza suave de 1 px de halo blanquecino/gris claro en el contorno JPEG.
    for y in range(alto):
      fila = y * ancho
      for x in range(ancho):
        idx = fila + x
        if es_fondo[idx]:
          continue
        adyacente_fondo = (
          (x > 0 and es_fondo[idx - 1])
          or (x + 1 < ancho and es_fondo[idx + 1])
          or (y > 0 and es_fondo[idx - ancho])
          or (y + 1 < alto and es_fondo[idx + ancho])
        )
        if not adyacente_fondo:
          continue
        off = idx * 4
        r, g, b = datos[off], datos[off + 1], datos[off + 2]
        mx = max(r, g, b)
        mn = min(r, g, b)
        if modo == "damero":
          if (mx - mn) <= 26 and mn >= 150:
            datos[off + 3] = 0
        else:
          if mn >= 195 and (mx - mn) <= 35:
            datos[off + 3] = 0

    return pygame.image.frombytes(bytes(datos), (ancho, alto), "RGBA").convert_alpha()

  @staticmethod
  def _reforzar_rojo(superficie: pygame.Surface) -> pygame.Surface:
    """Realza el matiz rojo/naranja en las bolas de fuego manteniendo el alfa."""
    copia = superficie.copy()
    tinte = pygame.Surface(copia.get_size(), pygame.SRCALPHA)
    tinte.fill((255, 165, 130, 255))
    copia.blit(tinte, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
    return copia

  def obtener_base(self, nombre: str) -> pygame.Surface | None:
    return self._base_sprites.get(nombre)

  def _obtener_escalado_proporcional(
    self,
    nombre: str,
    tamano_max: int,
  ) -> pygame.Surface | None:
    tamano_max = max(4, int(tamano_max))
    clave = (nombre, tamano_max)
    if clave in self._cache_escala:
      return self._cache_escala[clave]

    base = self._base_sprites.get(nombre)
    if base is None:
      return None

    w, h = base.get_size()
    escala = tamano_max / max(w, h)
    nuevo_w = max(2, int(round(w * escala)))
    nuevo_h = max(2, int(round(h * escala)))
    escalado = pygame.transform.smoothscale(base, (nuevo_w, nuevo_h))
    self._cache_escala[clave] = escalado
    return escalado

  def obtener_nave(self, radio: int) -> pygame.Surface | None:
    # La longitud del transbordador es ligeramente mayor que el diametro de la hitbox.
    return self._obtener_escalado_proporcional("nave", int(radio * 2.5))

  def obtener_asteroide(self, radio: int) -> pygame.Surface | None:
    return self._obtener_escalado_proporcional("asteroide", int(radio * 2.15))

  def obtener_boss(self, radio: int) -> pygame.Surface | None:
    return self._obtener_escalado_proporcional("boss", int(radio * 2.2))

  def obtener_boss_flash(self, radio: int) -> pygame.Surface | None:
    tamano = max(4, int(radio * 2.2))
    clave = ("boss", tamano)
    if clave in self._cache_flash:
      return self._cache_flash[clave]
    sprite = self.obtener_boss(radio)
    if sprite is None:
      return None
    flash = sprite.copy()
    superposicion = pygame.Surface(flash.get_size(), pygame.SRCALPHA)
    superposicion.fill((255, 110, 90, 0))
    flash.blit(superposicion, (0, 0), special_flags=pygame.BLEND_RGB_ADD)
    self._cache_flash[clave] = flash
    return flash

  def obtener_bola_fuego(self, radio: int) -> pygame.Surface | None:
    # La estela alargada hace que la longitud total sea ~3.6 veces el radio de impacto.
    return self._obtener_escalado_proporcional("bola_fuego", int(radio * 3.6))
