"""Genera la versión web (para iPad / navegador) a partir de casita_navidena.py.

    python web/hacer_web.py          -> crea web/juego/ (main.py + tactil.py + fuentes)

Luego pygbag la empaqueta:  python -m pygbag --build web/juego
El juego original no se toca: aquí solo se copia y se adapta al navegador
(bucles con await, controles táctiles).
"""
import os
import re
import shutil
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
DEST = os.path.join(AQUI, "juego")


def cambia(src, viejo, nuevo, veces=1):
    n = src.count(viejo)
    if n != veces:
        sys.exit(f"hacer_web: esperaba {veces} vez/veces {viejo!r}, hay {n}")
    return src.replace(viejo, nuevo)


def main():
    src = open(os.path.join(RAIZ, "casita_navidena.py"), encoding="utf-8").read()

    cabecera = (
        "# /// script\n"
        "# dependencies = [\"numpy\"]\n"
        "# ///\n"
        "import asyncio\n"
        "import sys as _sys\n"
        "_sys.argv = [_sys.argv[0] if _sys.argv else 'main.py', '--ventana'] + [a for a in _sys.argv[1:] if a == '--test']\n"
    )
    src = cabecera + src

    src = cambia(src, "import pygame\n\nW, H =", "import pygame\nimport tactil as _tactil\n\nW, H =")
    src = cambia(src, "clock = pygame.time.Clock()\n", "clock = pygame.time.Clock()\n_tactil.setup(W, H)\n")
    src = cambia(src, "os.path.dirname(os.path.abspath(__file__))", "os.path.dirname(os.path.abspath(globals().get('__file__', 'main.py')))")
    src = cambia(src, "def mouse_hud():\n    return pygame.mouse.get_pos()", "def mouse_hud():\n    return _tactil.mouse_pos()")
    src = cambia(src, "    evs = pygame.event.get()\n", "    evs = _tactil.filter_events(pygame.event.get())\n")
    src = cambia(src, "keys = pygame.key.get_pressed()", "keys = _tactil.get_pressed()")
    src = cambia(src, "VIEW_K = 1.0 ", "VIEW_K = 0.6 ")

    # bucles -> corrutinas: el navegador necesita que el juego le devuelva el control en cada fotograma
    src = cambia(src, "\ndef letter_scene(audio, bg):", "\nasync def letter_scene(audio, bg):")
    src = cambia(src, "\ndef game(audio):", "\nasync def game(audio):")
    src = cambia(src, "letter_scene(audio, screen.copy())", "await letter_scene(audio, screen.copy())")
    src = cambia(src, "\ndef main():", "\nasync def main():")
    src = cambia(src, "        game(audio)\n", "        await game(audio)\n")
    src = cambia(src, "if __name__ == \"__main__\":\n    main()", "asyncio.run(main())")
    src, n = re.subn(r"^(\s*)pygame\.display\.flip\(\)\n",
                     lambda m: f"{m.group(1)}_tactil.draw(screen)\n{m.group(1)}pygame.display.flip()\n{m.group(1)}await asyncio.sleep(0)\n",
                     src, flags=re.M)
    if n != 3:
        sys.exit(f"hacer_web: esperaba 3 pygame.display.flip(), hay {n}")

    if os.path.isdir(DEST):
        shutil.rmtree(DEST)
    os.makedirs(DEST)
    open(os.path.join(DEST, "main.py"), "w", encoding="utf-8").write(src)
    shutil.copy(os.path.join(AQUI, "tactil.py"), DEST)
    shutil.copytree(os.path.join(RAIZ, "fuentes"), os.path.join(DEST, "fuentes"),
                    ignore=shutil.ignore_patterns("LICENCIA*"))
    for f in os.listdir(os.path.join(RAIZ, "fuentes")):
        if f.startswith("LICENCIA"):
            shutil.copy(os.path.join(RAIZ, "fuentes", f), os.path.join(DEST, "fuentes"))
    print("web/juego listo")


if __name__ == "__main__":
    main()
