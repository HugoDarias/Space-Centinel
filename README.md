# Space Centinel

Juego arcade 2D desarrollado con Pygame para
ventana, eventos y dibujo, y Pymunk para movimiento y colisiones.

## Reutilizacion del prototipo

El codigo conserva patrones utiles de `prueba2.py`:

- cuerpo cinematico para el jugador;
- cuerpos dinamicos para los asteroides;
- aparicion desde fuera de los bordes;
- direccion hacia el interior calculada con `math.atan2`;
- universo sin gravedad;
- callbacks de colision;
- borrado diferido despues de `space.step`;
- cronometro y reinicio de partida.

La base se separo en modulos para que el control por raton pueda reemplazarse
posteriormente por MediaPipe sin reescribir el motor.

## Requisitos

- Python 3.12;
- Pygame 2.6.1;
- Pymunk 7.3.1.

Instalacion de dependencias:

```powershell
python -m pip install -r requirements.txt
```

## Ejecucion

Desde esta carpeta:

```powershell
python main.py
```

Para ejecutar las pruebas de controles y poderes:

```powershell
python -m unittest discover -s tests
```

Controles:

- **Menú inicial:** elige entre **[1] Control por Ratón + WASD** o **[2] Control por Mano (Cámara)** con clic, teclas `1`/`2` o flechas + `Enter`.
- **W/A/S/D:** mueve la nave arriba, izquierda, abajo y derecha (en ambos modos);
- **Modo Ratón:** apunta con el cursor y dispara con clic izquierdo (suelta para recargar);
- **Modo Mano (Cámara):** apunta con el centro de la palma y dispara cerrando la mano o haciendo pinza (pulgar + índice); abre la mano para recargar;
- **R:** reinicia despues de una colision;
- **M (en Game Over):** vuelve al menú inicial para cambiar de controlador;
- **Escape:** sale del juego.

## Arquitectura

```text
main.py               Arranca Juego (que abre el menú inicial de control).
config.py             Constantes de ventana, FPS, puntuacion, Boss, audio y colisiones.
input/                Entrada normalizada: ControlState, MouseController y HandController.
entities/             Nave, asteroides, AsteroideBoss, BolaFuego, proyectiles y poderes.
core/assets.py        Carga unica, limpieza de transparencia y cache de sprites.
core/game.py          Bucle, Pymunk, puntuacion, musica MP3, SFX, particulas y renderizado.
core/spawner.py       Aparicion progresiva de asteroides, Boss cada 15s y poderes.
models/               Modelo MediaPipe Tasks (hand_landmarker.task) para HandController.
ui/hud.py             Puntuacion, porcentaje de acierto, cronometro, Boss y poderes.
ui/menu.py            Menu inicial para elegir entre Raton o Mano (Camara).
```

## Flujo de una partida

1. `main.py` crea `MouseController` y `Juego`.
2. `Juego` inicializa `AssetManager`, que carga y limpia `nave.jpg`, `asteroide.jpg`,
   `asteroide_boss.png` y `bolas_fuego.jpg` una sola vez.
3. `Juego.ejecutar()` controla el bucle a 60 FPS.
4. `MouseController.actualizar()` convierte el cursor en `ControlState`.
5. `Nave.actualizar()` mueve el cuerpo cinematico con WASD y apunta al raton.
6. `Spawner.actualizar()` crea asteroides segun el tiempo transcurrido y
   `Spawner.actualizar_boss()` genera un `AsteroideBoss` cada 15 segundos cuando no hay uno activo.
7. El disparo crea proyectiles; el Boss dispara bolas de fuego rojas hacia la nave;
   los poderes aparecen ocasionalmente.
8. `space.step(DT)` aplica la fisica y ejecuta los callbacks de colision.
9. Las recogidas se aplican y las entidades pendientes se eliminan fuera de los callbacks.
10. `Juego.dibujar()` pinta el fondo estelar, los sprites, las particulas y el HUD.

## Puntuacion y Asteroide Boss

- **Asteroides normales:** eliminar un asteroide suma **+1 punto**.
- **Asteroide Boss (cada 15 s):** aparece un asteroide de mayor tamaño con barra de
  vida y aura roja, que patrulla dentro de la pantalla hasta ser destruido.
  - Empieza con **10 impactos** (`VIDA_BOSS = 10`) y en cada nueva aparición **multiplica por 1.5 su vida y su frecuencia de disparo** de bolas de fuego rojas (`bolas_fuego.jpg`).
  - Otorga **+10 puntos**, una **mejora permanente de +1 proyectil por disparo** durante la partida y reproduce una explosión suave al derrotarlo.
- **Mejora de disparo por puntos y Boss:** cada **100 puntos** y cada **Boss eliminado** la nave suma **+1 proyectil adicional** por disparo en abanico.
- **Poderes disponibles:**
  - **I - Invencible (5 s):** destruye asteroides al tocarlos sin perder.
  - **D - Mini + doble tiro (8 s):** reduce la hitbox de la nave y suma un proyectil extra por disparo.
  - **R - Rebote x3 (10 s):** los disparos pueden rebotar hasta tres veces en asteroides o bordes.
  - **E - Escudo (1 hit):** otorga una vida extra de 1 impacto con aro protector y sonido de explosión al romperse.
  - **T - Tiempo lento (6 s):** ralentiza el movimiento y ataques enemigos a **×0.5**.
  - **L - Láser (4 s):** emite un rayo continuo desde la nave que inflige **4 hits por segundo** a los asteroides y Boss que atraviesa.
- En la pantalla de **Game Over** se muestra la puntuación obtenida, el **récord de la sesión**
  y el tiempo sobrevivido.

## Poderes

Los poderes aparecen de uno en uno cada 10-15 segundos en un punto aleatorio
y desaparecen si no se recogen en 12 segundos. Toca el icono para recogerlo;
cada icono tiene una letra identificadora:

- **I - Invencible (5 s):** la nave destruye asteroides al tocarlos sin perder.
- **D - Mini + doble tiro (8 s):** reduce la hitbox de la nave y dispara dos
  proyectiles en abanico.
- **R - Rebote x3 (10 s):** los disparos pueden rebotar hasta tres veces en
  asteroides o en los bordes de la ventana.

Los efectos se muestran en el HUD. Recoger de nuevo el mismo poder reinicia su
temporizador; los efectos diferentes pueden estar activos simultáneamente.

## Explicacion de `return`

- `return None` desde `Spawner.actualizar()` indica "todavia no toca crear".
  El llamador comprueba explicitamente si el resultado es distinto de `None`.
- `return True` en `al_chocar()` devuelve a Pymunk la decision de procesar el
  choque. No es un resultado para Pygame.
- `return` sin valor dentro de `actualizar()` es un **early return**: abandona
  ese fotograma inmediatamente mientras el juego esta en Game Over.
- Los metodos que usan `return valor` entregan el dato a quien hizo la llamada;
  por ejemplo, `MouseController` entrega un `ControlState` y
  `esta_fuera()` entrega un booleano.

## Regla importante de Pymunk

No eliminar entidades dentro de un callback de colision. Pymunk esta ejecutando
`space.step()` y el espacio queda protegido. Por eso los callbacks marcan el
estado y `Juego.actualizar()` elimina las entidades justo despues del step.

## Próximas ampliaciones

El control por cámara con `HandController`, MediaPipe y OpenCV queda para una
fase posterior.
