# Estructura del Proyecto — Space Centinel (`sipc`)

Este documento describe la función de cada carpeta y fichero del repositorio.

## Archivos en la raíz

| Fichero | Función |
| :--- | :--- |
| `main.py` | Punto de entrada del juego. Instancia `Juego()` y abre el menú inicial para elegir entre ratón o cámara. |
| `config.py` | Centraliza todas las constantes globales: tamaño de ventana (`ANCHO`, `ALTO`), `FPS`, `DT`, velocidades, radios, duraciones de poderes, parámetros de puntuación, escalado del Boss (`×1.5`), volumen de audio y categorías/tipos de colisión de Pymunk. |
| `requirements.txt` | Lista las dependencias del proyecto (`pygame==2.6.1`, `pymunk==7.3.1`). |
| `README.md` | Documentación principal con requisitos, comandos de ejecución, controles, poderes y reglas técnicas de Pymunk. |
| `estructura.md` | Este documento: guía rápida del propósito de cada archivo del proyecto. |

## Recursos multimedia (imágenes y audio)

| Fichero | Función |
| :--- | :--- |
| `nave.jpg` | Imagen base del transbordador del jugador (procesada por `AssetManager` para quitar el fondo de damero y orientarla hacia la derecha). |
| `asteroide.jpg` | Imagen base de los asteroides normales (limpiada de fondo blanco y escalada según el radio). |
| `asteroide_boss.png` | Imagen base del Asteroide Boss (limpiada de fondo blanco y con versión *hit-flash* al recibir impactos). |
| `bolas_fuego.jpg` | Imagen base de las bolas de fuego rojas que dispara el Boss, normalizada para alinearse con su dirección de vuelo. |
| `Main_Theme_from_Star_Wars.mp3` | Música de fondo reproducida en bucle a volumen bajo mediante `pygame.mixer.music`. |

## `core/` — Núcleo del motor

| Fichero | Función |
| :--- | :--- |
| `core/__init__.py` | Exporta las clases principales del paquete (`AssetManager`, `Juego`, `Spawner`). |
| `core/assets.py` | `AssetManager`: carga una sola vez las 4 imágenes, elimina fondos blancos y damero falso con flood-fill desde los bordes, recorta al contenido útil, normaliza rotaciones y cachea versiones escaladas. |
| `core/game.py` | `Juego`: coordina Pygame, el espacio físico de Pymunk, el bucle a 60 FPS, callbacks de colisión, borrado diferido, puntuación, porcentaje de acierto, música MP3, sonidos cortos de *hitmarker* y explosión suave, láser, ralentización de tiempo, partículas, fondo estelar y pantalla de Game Over. |
| `core/spawner.py` | `Spawner`: controla la aparición progresiva de asteroides según el tiempo, genera un `AsteroideBoss` cada 15 s (escalando vida y cadencia de disparo ×1.5 en cada aparición) y crea power-ups cada 10–15 s. |

## `entities/` — Entidades del juego

| Fichero | Función |
| :--- | :--- |
| `entities/__init__.py` | Exporta todas las entidades (`Nave`, `Asteroide`, `AsteroideBoss`, `BolaFuego`, `Proyectil`, `PowerUp`, `TipoPowerUp`). |
| `entities/nave.py` | `Nave`: cuerpo cinemático del jugador controlado con WASD y ratón. Gestiona el disparo (incluyendo +1 proyectil extra cada 100 puntos y abanico simétrico), los poderes temporizados, el escudo de 1 hit (`ESCUDO`), el cambio dinámico de hitbox (*Mini + doble tiro*), el rayo del láser y el renderizado del sprite rotado. |
| `entities/asteroide.py` | `Asteroide`: cuerpo dinámico que entra desde fuera de la pantalla hacia el interior con rotación visual, vida configurable (`recibir_impacto`) y sprite cacheado. |
| `entities/asteroide_boss.py` | `AsteroideBoss`: subclase de `Asteroide` con vida aumentada (10 hits base, ×1.5 en cada aparición), rebote suave dentro de la pantalla para mantener el combate activo, aura roja pulsante, barra de vida flotante y disparo periódico de `BolaFuego` hacia la nave. |
| `entities/bola_fuego.py` | `BolaFuego`: proyectil enemigo disparado por el Boss con colisión filtrada hacia la nave (`CAT_BOLA_FUEGO` → `CAT_NAVE`) y sprite de `bolas_fuego.jpg` rotado según su velocidad. |
| `entities/proyectil.py` | `Proyectil`: disparo del jugador con soporte opcional de rebotes (*Rebote x3*) contra asteroides y paredes, y registro de si acertó (`acerto`) para el porcentaje de precisión. |
| `entities/powerup.py` | `TipoPowerUp` y `PowerUp`: sensores coleccionables temporizados con color e inicial identificadora (`I` Invencible, `D` Mini + doble tiro, `R` Rebote x3, `E` Escudo 1 hit, `T` Tiempo lento ×0.5, `L` Láser 4 s). |

## `input/` — Capa de entrada desacoplada

| Fichero | Función |
| :--- | :--- |
| `input/__init__.py` | Exporta los tipos del paquete de entrada (`InputController`, `ControlState`, `MouseController`, `HandController`). |
| `input/control_state.py` | `ControlState`: dataclass normalizado con posición de apuntado, acción de disparo, detección de mano y vector de movimiento normalizado. |
| `input/base_controller.py` | `InputController`: clase base abstracta (patrón Strategy) con `actualizar()` y `liberar()` para intercambiar ratón por cámara sin tocar `Juego`. |
| `input/mouse_controller.py` | `MouseController`: traduce teclado (WASD normalizado en diagonales) y ratón (posición + clic izquierdo) en `ControlState`. |
| `input/hand_controller.py` | `HandController`: usa OpenCV y MediaPipe Tasks (`HandLandmarker`) para apuntar con la palma, disparar cerrando la mano o haciendo pinza, mover con WASD y ofrecer miniatura de cámara en tiempo real. |

## `models/` — Modelos de visión artificial

| Fichero | Función |
| :--- | :--- |
| `models/hand_landmarker.task` | Modelo oficial de MediaPipe Tasks utilizado por `HandController` para detectar los 21 puntos de la mano en tiempo real. |

## `ui/` — Interfaz en pantalla

| Fichero | Función |
| :--- | :--- |
| `ui/__init__.py` | Inicializador del paquete de interfaz. |
| `ui/menu.py` | `MenuInicio`: pantalla de inicio interactiva para elegir entre control por Ratón + WASD o control por Mano (Cámara), con soporte de clic/teclado y aviso de error si no hay cámara. |
| `ui/hud.py` | `HUD`: dibuja puntuación, nivel de disparo (`Tiro xN` por cada 100 pts y cada Boss derrotado), cronómetro, porcentaje de acierto, estado del escudo de 1 hit, temporizadores de poderes activos y aviso/cuenta atrás del Boss. |

## `tests/` — Pruebas automatizadas

| Fichero | Función |
| :--- | :--- |
| `tests/test_gameplay.py` | Suite `unittest` ejecutable en modo *headless* (`SDL_VIDEODRIVER=dummy`, `SDL_AUDIODRIVER=dummy`). Valida movimiento, disparo, poderes, escudo, tiempo lento, láser, escalado del Boss, bolas de fuego, puntuación, porcentaje de acierto, sprites y disparadores de SFX. |
