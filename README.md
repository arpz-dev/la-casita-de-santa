<div align="center">

# 🎄 Santa's Little House · La Casita de Santa

**Un juego navideño en 3D en el pueblo de Santa, en el Polo Norte.**

[![Jugar ahora](https://img.shields.io/badge/▶_Jugar_ahora-en_el_navegador-C8102E?style=for-the-badge)](https://arpz-dev.github.io/santas-little-house/)
[![Versión web](https://img.shields.io/github/actions/workflow/status/arpz-dev/santas-little-house/pages.yml?branch=main&style=for-the-badge&label=web&logo=githubactions&logoColor=white)](https://github.com/arpz-dev/santas-little-house/actions/workflows/pages.yml)

![Python](https://img.shields.io/badge/Python-3.12+-3776AB?style=flat-square&logo=python&logoColor=white)
![pygame](https://img.shields.io/badge/pygame-2.6-2E8B57?style=flat-square)
![pygame-ce](https://img.shields.io/badge/pygame--ce-2.5-3CB371?style=flat-square)
![NumPy](https://img.shields.io/badge/NumPy-2.x-013243?style=flat-square&logo=numpy&logoColor=white)
![Ursina](https://img.shields.io/badge/Ursina-8.3-8A2BE2?style=flat-square)
![Panda3D](https://img.shields.io/badge/Panda3D-1.10-E8541E?style=flat-square)
![OpenGL](https://img.shields.io/badge/OpenGL-GLSL_150-5586A4?style=flat-square&logo=opengl&logoColor=white)
![WebAssembly](https://img.shields.io/badge/WebAssembly-pygbag-654FF0?style=flat-square&logo=webassembly&logoColor=white)
![GitHub Pages](https://img.shields.io/badge/GitHub_Pages-publicado-222222?style=flat-square&logo=githubpages&logoColor=white)

![Windows](https://img.shields.io/badge/Windows-✓-0078D6?style=flat-square)
![macOS](https://img.shields.io/badge/macOS-✓-999999?style=flat-square&logo=apple&logoColor=white)
![Linux](https://img.shields.io/badge/Linux-✓-FCC624?style=flat-square&logo=linux&logoColor=black)
![Android](https://img.shields.io/badge/Android-navegador-3DDC84?style=flat-square&logo=android&logoColor=white)
![iPhone · iPad](https://img.shields.io/badge/iPhone_·_iPad-navegador-000000?style=flat-square&logo=safari&logoColor=white)

</div>

---

## 🎅 De qué va

Eres **Elfi**, del equipo de ayudantes de Papá Noel. Es Nochebuena en el pueblo del Polo Norte y hay mucho que hacer:

- 🎁 **Regalos bajo el árbol**: encuentra los regalos perdidos por el pueblo y llévalos al gran árbol de la plaza.
- 🚂 **Reparto desde el tren**: sube al tren y entrega los regalos a las casas al pasar.
- ✉️ **Cartas para el pueblo**: ayuda a Ramón el cartero a repartir el correo de Navidad.
- 🦌 **El reno perdido**: encuentra a Trueno; después podrás montarlo y volar en el trineo.
- ⛄ **Guerra de bolas de nieve**: nadie se libra.

Al terminar llega la mañana del **25 de diciembre**: los vecinos salen a la calle, se abren los regalos y te espera una postal muy especial.

Hay día y noche, nieve, luces en las ventanas, fuegos artificiales, un mapa del pueblo y vista en primera o tercera persona.

## 🎮 Versiones

| | Versión | Para qué | Archivo |
|:-:|---|---|---|
| 🌐 | **Web** | Móvil, tablet u ordenador, sin instalar nada. La calidad gráfica se ajusta sola a la potencia del dispositivo. | [`web/`](web/) |
| 🖥️ | **3D** | La más bonita: usa la tarjeta gráfica, con luces, sombras suaves y antialiasing. | [`pueblo_ursina.py`](pueblo_ursina.py) |
| 💻 | **2D→3D** | La más ligera: un motor 3D propio dibujado con pygame. La versión 3D reutiliza su lógica. | [`casita_navidena.py`](casita_navidena.py) |

## 🌐 Jugar en el navegador

### **▶ https://arpz-dev.github.io/santas-little-house/**

- Funciona en **Chrome, Safari, Edge y Firefox**, en el ordenador, el móvil o la tablet.
- En pantallas táctiles salen controles en pantalla. En el móvil, ponlo **en horizontal**.
- La primera carga tarda unos segundos; después toca la pantalla o haz clic para empezar.
- **Calidad automática**: el juego mide cuántas imágenes por segundo consigue y ajusta la distancia de dibujo, la nieve y los efectos (calidad *mínima*, *baja*, *media* o *alta*). Así va fluido en equipos poco potentes y se ve mejor en los rápidos.
- Si añades `?fps` a la dirección, se ven las imágenes por segundo y la calidad elegida, y el juego empieza sin música.

## 🖥️ Jugar en el ordenador (Windows, macOS o Linux)

1. Instala **Python 3.12 o más nuevo** desde [python.org](https://www.python.org/downloads/). En Windows, marca *“Add python.exe to PATH”*.
2. Descarga el proyecto (botón verde **Code → Download ZIP**) y descomprímelo.
3. Abre una terminal en esa carpeta y ejecuta:

```bash
python jugar.py
```

La primera vez lo prepara todo: crea su propio entorno en `.venv-juego` e instala lo necesario. Tarda un par de minutos y necesita internet. Las siguientes veces arranca enseguida.

> En macOS y Linux puede que el comando se llame `python3` en vez de `python`. En Windows también vale `py jugar.py`.

| Opción | Qué hace |
|---|---|
| `--2d` | Abre la versión 2D→3D, más ligera |
| `--ventana` | Juega en una ventana en vez de a pantalla completa |
| `--manana` | Empieza directamente en la mañana del 25 de diciembre |
| `--sin-musica` | Sin música (los efectos de sonido siguen) |
| `--test` | Partida automática de prueba, sin ventana ni sonido |

<details>
<summary><b>Instalación manual con pip</b></summary>

```bash
python -m venv .venv
# Windows:        .venv\Scripts\activate
# macOS / Linux:  source .venv/bin/activate
pip install -r requirements.txt
python pueblo_ursina.py        # 3D
python casita_navidena.py      # 2D→3D
```

Con Python 3.14 se instala `pygame-ce` en lugar de `pygame`; el juego funciona igual con los dos.

</details>

## ⌨️ Controles

<table>
<tr><th>Teclado y ratón</th><th>Pantalla táctil</th></tr>
<tr valign="top"><td>

| Tecla | Acción |
|---|---|
| `W` `A` `S` `D` / flechas | Moverse |
| Ratón | Mirar |
| `Shift` | Correr |
| `E` | Hablar / usar |
| `Espacio` | Saltar |
| Clic / `F` | Lanzar bola de nieve |
| `V` / `F5` | Primera o tercera persona |
| `TAB` | Lista de misiones |
| `M` | Mapa |
| `L` | Ver la postal |
| `N` | Día / noche |
| `Esc` | Menú |

</td><td>

| Gesto | Acción |
|---|---|
| Joystick (abajo a la izq.) | Moverse; a tope, correr |
| Arrastrar el dedo | Mirar |
| Tocar | Lanzar / pasar diálogo |
| **E** | Hablar / usar |
| **Saltar** | Saltar |
| **Bajar** | Bajar del trineo |
| **Menú** · **Mapa** | Menú y mapa |
| **Vista** · **Lista** | Cámara y misiones |

</td></tr>
</table>

## 🛠️ Tecnologías

| | Tecnología | Uso |
|:-:|---|---|
| 🐍 | **Python 3.12+** | Todo el juego |
| 🎨 | **pygame / pygame-ce** | Ventana, sonido, texto y el motor 2D→3D por software |
| 🔢 | **NumPy** | Geometría 3D, proyección, iluminación y la música, generada por código |
| 🧊 | **Ursina + Panda3D** | Versión 3D con tarjeta gráfica |
| ✨ | **GLSL 150** | Shaders propios para sombras suaves, interfaz y viñeta (compatibles con OpenGL *core*, como en macOS) |
| 🕸️ | **pygbag + WebAssembly** | Versión para el navegador |
| 🤖 | **GitHub Actions + Pages** | Construye y publica la versión web en cada cambio de `main` |

No usa imágenes ni sonidos externos: modelos, colores, efectos y música se crean con código al arrancar.

## 📁 Estructura

```text
santas-little-house/
├── jugar.py                 # lanzador para Windows, macOS y Linux
├── pueblo_ursina.py         # versión 3D (Ursina / Panda3D)
├── casita_navidena.py       # versión 2D→3D (pygame) y lógica del juego
├── requirements.txt
├── fuentes/                 # tipografías incluidas y sus licencias
├── web/
│   ├── hacer_web.py         # adapta el juego al navegador
│   ├── tactil.py            # controles táctiles
│   ├── retocar_pagina.py    # pantalla de carga en español
│   └── servir_en_red.py     # probar en el móvil desde tu ordenador
└── .github/workflows/
    └── pages.yml            # publicación automática en GitHub Pages
```

## 🧪 Desarrollo

Partidas automáticas de prueba:

```bash
python casita_navidena.py --test
python pueblo_ursina.py --test
python pueblo_ursina.py --test --core      # como en macOS (OpenGL core)
```

Probar la versión web en el móvil antes de subir cambios (mismo Wi-Fi):

```bash
python web/hacer_web.py
pip install pygbag==0.9.3
python -m pygbag --build --title "La Casita de Santa" web/juego
python web/retocar_pagina.py
python web/servir_en_red.py
```

## 🔤 Fuentes

En [`fuentes/`](fuentes/): **Lato** (SIL Open Font License) y **Z003** de URW (AGPL con excepción para fuentes). Sus licencias están en la misma carpeta.

<div align="center">

---

Hecho con ❤️ y mucha nieve · **¡Feliz Navidad!** 🎁

</div>
