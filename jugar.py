#!/usr/bin/env python3
"""La Casita de Santa · lanzador para Windows, macOS y Linux.

    python jugar.py            -> versión 3D
    python jugar.py --2d       -> versión 2D (más ligera)
    python jugar.py --ventana  -> cualquier opción del juego se pasa tal cual

La primera vez crea un entorno propio (.venv-juego) e instala lo necesario;
tarda un par de minutos y necesita internet. Las siguientes veces arranca enseguida.
"""
import os
import subprocess
import sys
import venv

AQUI = os.path.dirname(os.path.abspath(__file__))
ENTORNO = os.path.join(AQUI, ".venv-juego")
REQUISITOS = os.path.join(AQUI, "requirements.txt")
LISTO = os.path.join(ENTORNO, "listo")


def salir(msg, codigo=1):
    print(msg)
    if os.name == "nt":            # con doble clic en Windows la ventana se cerraría sin dejar leer
        input("Pulsa Intro para cerrar")
    sys.exit(codigo)


def python_del_entorno():
    if os.name == "nt":
        return os.path.join(ENTORNO, "Scripts", "python.exe")
    return os.path.join(ENTORNO, "bin", "python")


def preparar():
    py = python_del_entorno()
    if os.path.exists(py) and os.path.exists(LISTO) and os.path.getmtime(LISTO) >= os.path.getmtime(REQUISITOS):
        return py
    print("Preparando el juego por primera vez (un par de minutos)...")
    venv.create(ENTORNO, with_pip=True, clear=os.path.exists(ENTORNO))
    pip = [py, "-m", "pip", "install", "--disable-pip-version-check"]
    if subprocess.call(pip + ["--upgrade", "pip"], stdout=subprocess.DEVNULL) != 0 or \
            subprocess.call(pip + ["-r", REQUISITOS]) != 0:
        salir("No se pudo instalar lo necesario. ¿Hay conexión a internet?")
    open(LISTO, "w").close()
    return py


def main():
    if sys.version_info < (3, 12):
        salir("Para jugar hace falta Python 3.12 o más nuevo: https://www.python.org/downloads/")
    args = sys.argv[1:]
    juego = "pueblo_ursina.py"
    if "--2d" in args:
        args.remove("--2d")
        juego = "casita_navidena.py"
    py = preparar()
    codigo = subprocess.call([py, os.path.join(AQUI, juego)] + args, cwd=AQUI)
    if codigo != 0:
        salir(f"El juego se cerró con un error (código {codigo}).", codigo)


if __name__ == "__main__":
    main()
