<div align="center">

# 🎄 Santa's Little House

**A 3D Christmas game set in Santa's village at the North Pole.**

[![Play now](https://img.shields.io/badge/▶_Play_now-in_your_browser-C8102E?style=for-the-badge)](https://arpz-dev.github.io/santas-little-house/)
[![Web build](https://img.shields.io/github/actions/workflow/status/arpz-dev/santas-little-house/pages.yml?branch=main&style=for-the-badge&label=web&logo=githubactions&logoColor=white)](https://github.com/arpz-dev/santas-little-house/actions/workflows/pages.yml)

![Python](https://img.shields.io/badge/Python-3.12+-3776AB?style=flat-square&logo=python&logoColor=white)
![pygame](https://img.shields.io/badge/pygame-2.6-2E8B57?style=flat-square)
![pygame-ce](https://img.shields.io/badge/pygame--ce-2.5-3CB371?style=flat-square)
![NumPy](https://img.shields.io/badge/NumPy-2.x-013243?style=flat-square&logo=numpy&logoColor=white)
![Ursina](https://img.shields.io/badge/Ursina-8.3-8A2BE2?style=flat-square)
![Panda3D](https://img.shields.io/badge/Panda3D-1.10-E8541E?style=flat-square)
![OpenGL](https://img.shields.io/badge/OpenGL-GLSL_150-5586A4?style=flat-square&logo=opengl&logoColor=white)
![WebAssembly](https://img.shields.io/badge/WebAssembly-pygbag-654FF0?style=flat-square&logo=webassembly&logoColor=white)
![GitHub Pages](https://img.shields.io/badge/GitHub_Pages-live-222222?style=flat-square&logo=githubpages&logoColor=white)

![Windows](https://img.shields.io/badge/Windows-✓-0078D6?style=flat-square)
![macOS](https://img.shields.io/badge/macOS-✓-999999?style=flat-square&logo=apple&logoColor=white)
![Linux](https://img.shields.io/badge/Linux-✓-FCC624?style=flat-square&logo=linux&logoColor=black)
![Android](https://img.shields.io/badge/Android-browser-3DDC84?style=flat-square&logo=android&logoColor=white)
![iPhone · iPad](https://img.shields.io/badge/iPhone_·_iPad-browser-000000?style=flat-square&logo=safari&logoColor=white)
![Language](https://img.shields.io/badge/in--game_text-Español-F1BF00?style=flat-square)

</div>

---

## 🎅 What it's about

You are **Elfi**, one of Santa's helpers. It's Christmas Eve in the North Pole village and there's a lot to do:

- 🎁 **Presents under the tree**: find the presents lost around the village and bring them to the big tree in the square.
- 🚂 **Train delivery**: hop on the train and deliver presents to the houses as you ride past.
- ✉️ **Letters for the village**: help Ramón the postman deliver the Christmas mail.
- 🦌 **The lost reindeer**: find Trueno; afterwards you can ride him and fly the sleigh.
- ⛄ **Snowball fight**: nobody gets away.

When you're done, the morning of **December 25th** arrives: the neighbours come out into the street, presents are opened and a very special postcard is waiting for you.

There's a day and night cycle, snow, lit windows, fireworks, a village map, and first- or third-person view.

> The in-game text is in Spanish.

## 🎮 Versions

| | Version | Best for | File |
|:-:|---|---|---|
| 🌐 | **Web** | Phone, tablet or computer, nothing to install. Graphics quality adjusts itself to the device's power. | [`web/`](web/) |
| 🖥️ | **3D** | The prettiest: uses the graphics card, with lights, soft shadows and antialiasing. | [`pueblo_ursina.py`](pueblo_ursina.py) |
| 💻 | **2D→3D** | The lightest: a custom 3D engine drawn with pygame. The 3D version reuses its game logic. | [`casita_navidena.py`](casita_navidena.py) |

## 🌐 Play in the browser

### **▶ https://arpz-dev.github.io/santas-little-house/**

- Works in **Chrome, Safari, Edge and Firefox**, on computers, phones and tablets.
- On touch screens, on-screen controls appear. On a phone, hold it **in landscape**.
- The first load takes a few seconds; then tap the screen or click to start.
- **Automatic quality**: the game measures its frame rate and adjusts draw distance, snow and effects (*minimum*, *low*, *medium* or *high* quality). It stays smooth on modest hardware and looks better on fast machines.
- Add `?fps` to the address to see the frame rate and chosen quality; the game also starts without music.

## 🖥️ Play on your computer (Windows, macOS or Linux)

1. Install **Python 3.12 or newer** from [python.org](https://www.python.org/downloads/). On Windows, tick *“Add python.exe to PATH”*.
2. Download the project (green **Code → Download ZIP** button) and unzip it.
3. Open a terminal in that folder and run:

```bash
python jugar.py
```

The first time, it sets everything up: it creates its own environment in `.venv-juego` and installs what it needs. This takes a couple of minutes and needs an internet connection. After that it starts right away.

> On macOS and Linux the command may be `python3` instead of `python`. On Windows, `py jugar.py` also works.

| Option | What it does |
|---|---|
| `--2d` | Opens the lighter 2D→3D version |
| `--ventana` | Plays in a window instead of full screen |
| `--manana` | Starts straight on the morning of December 25th |
| `--sin-musica` | No music (sound effects still play) |
| `--test` | Automatic test run, with no window or sound |

<details>
<summary><b>Manual install with pip</b></summary>

```bash
python -m venv .venv
# Windows:        .venv\Scripts\activate
# macOS / Linux:  source .venv/bin/activate
pip install -r requirements.txt
python pueblo_ursina.py        # 3D
python casita_navidena.py      # 2D→3D
```

On Python 3.14, `pygame-ce` is installed instead of `pygame`; the game works the same with either.

</details>

## ⌨️ Controls

<table>
<tr><th>Keyboard and mouse</th><th>Touch screen</th></tr>
<tr valign="top"><td>

| Key | Action |
|---|---|
| `W` `A` `S` `D` / arrows | Move |
| Mouse | Look around |
| `Shift` | Run |
| `E` | Talk / use |
| `Space` | Jump |
| Click / `F` | Throw a snowball |
| `V` / `F5` | First or third person |
| `TAB` | Mission list |
| `M` | Map |
| `L` | View the postcard |
| `N` | Day / night |
| `Esc` | Menu |

</td><td>

| Gesture | Action |
|---|---|
| Joystick (bottom left) | Move; push all the way to run |
| Drag your finger | Look around |
| Tap | Throw / skip dialogue |
| **E** | Talk / use |
| **Saltar** | Jump |
| **Bajar** | Get off the sleigh |
| **Menú** · **Mapa** | Menu and map |
| **Vista** · **Lista** | Camera and missions |

</td></tr>
</table>

## 🛠️ Technologies

| | Technology | Used for |
|:-:|---|---|
| 🐍 | **Python 3.12+** | The whole game |
| 🎨 | **pygame / pygame-ce** | Window, sound, text and the software 2D→3D engine |
| 🔢 | **NumPy** | 3D geometry, projection, lighting and the procedurally generated music |
| 🧊 | **Ursina + Panda3D** | GPU-accelerated 3D version |
| ✨ | **GLSL 150** | Custom shaders for soft shadows, UI and vignette (OpenGL *core* compatible, as on macOS) |
| 🕸️ | **pygbag + WebAssembly** | Browser version |
| 🤖 | **GitHub Actions + Pages** | Builds and publishes the web version on every push to `main` |

No external images or sounds: models, colours, effects and music are all generated by code at startup.

## 📁 Project structure

```text
santas-little-house/
├── jugar.py                 # launcher for Windows, macOS and Linux
├── pueblo_ursina.py         # 3D version (Ursina / Panda3D)
├── casita_navidena.py       # 2D→3D version (pygame) and game logic
├── requirements.txt
├── fuentes/                 # bundled fonts and their licences
├── web/
│   ├── hacer_web.py         # adapts the game for the browser
│   ├── tactil.py            # touch controls
│   ├── retocar_pagina.py    # custom loading screen
│   └── servir_en_red.py     # test on your phone from your computer
└── .github/workflows/
    └── pages.yml            # automatic publishing to GitHub Pages
```

## 🧪 Development

Automatic test runs:

```bash
python casita_navidena.py --test
python pueblo_ursina.py --test
python pueblo_ursina.py --test --core      # like macOS (OpenGL core)
```

Test the web version on your phone before pushing changes (same Wi-Fi network):

```bash
python web/hacer_web.py
pip install pygbag==0.9.3
python -m pygbag --build --title "La Casita de Santa" web/juego
python web/retocar_pagina.py
python web/servir_en_red.py
```

## 🔤 Fonts

In [`fuentes/`](fuentes/): **Lato** (SIL Open Font License) and **Z003** by URW (AGPL with font exception). Their licences are in the same folder.

<div align="center">

---

Made with ❤️ and lots of snow · **Merry Christmas!** 🎁

</div>
