# Santa's Little House · La Casita de Santa 🎄

Un juego navideño en el pueblo de Santa, en el Polo Norte. Juegas como Elfi, ayudas a los vecinos, recoges regalos, montas en el reno Trueno y en el trineo, y el 25 de diciembre por la mañana abres los regalos y lees una postal muy especial.

## Versiones

| Archivo | Qué es |
|---|---|
| `pueblo_ursina.py` | Versión **3D** con tarjeta gráfica (Ursina / Panda3D): luces, sombras, antialiasing. La recomendada. |
| `casita_navidena.py` | Versión **2D→3D** clásica con pygame (más ligera). La versión 3D reutiliza su lógica. |
| `web/` | Versión **web** para iPad / navegador (pygbag), con controles táctiles. |

## Jugar en Linux

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python pueblo_ursina.py        # 3D
.venv/bin/python casita_navidena.py      # 2D
```

Opciones: `--ventana` (sin pantalla completa), `--manana` (empezar el 25 por la mañana), `--test` (partida automática de prueba).

## Jugar en Mac

Instala Python 3.12 o más nuevo desde [python.org](https://www.python.org/downloads/macos/) y haz doble clic en **`Jugar en Mac.command`**. Más detalles en [`LEEME-Mac.txt`](LEEME-Mac.txt).

## Jugar en iPad (navegador)

**▶ Jugar ahora: https://arpz-dev.github.io/santas-little-house/**  (ábrelo en Safari; la primera carga tarda unos segundos)

La página se vuelve a construir sola cada vez que se sube un cambio a `main`. Para probar cambios antes de subirlos, servida desde tu ordenador en el Wi-Fi de casa:

```bash
.venv/bin/python web/hacer_web.py                     # crea web/juego a partir de casita_navidena.py
pip install pygbag && python -m pygbag --build web/juego
bash web/servir_para_ipad.sh                          # muestra la dirección para abrir en Safari
```

El iPad tiene que estar en el mismo Wi-Fi y con internet. Va más lento que en el ordenador (≈ 6–13 imágenes por segundo en un portátil).

Controles táctiles: joystick abajo a la izquierda, arrastrar para mirar, tocar para lanzar / pasar diálogos, y botones E, Saltar, Bajar, Menú, Mapa, Vista y Lista.

## Teclas

WASD o flechas = moverse · ratón = mirar · Shift = correr · E = interactuar · Espacio = saltar · Clic / F = lanzar bola de nieve · V o F5 = primera / tercera persona · TAB = lista · M = mapa · L = ver la postal · N = día / noche · ESC = menú

## Fuentes

En `fuentes/`: Lato (SIL Open Font License) y Z003 de URW (AGPL con excepción para fuentes). Sus licencias están en la misma carpeta.
