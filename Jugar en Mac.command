#!/bin/bash
# La Casita de Santa · doble clic para jugar en un Mac
# La primera vez prepara el juego (tarda un par de minutos y necesita internet).
cd "$(dirname "$0")" || exit 1

PY=""
for c in python3.12 python3.13 python3.14 python3 /Library/Frameworks/Python.framework/Versions/Current/bin/python3; do
    if command -v "$c" >/dev/null 2>&1 && "$c" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 12) else 1)' 2>/dev/null; then
        PY="$c"; break
    fi
done
if [ -z "$PY" ]; then
    osascript -e 'display dialog "Para jugar hace falta Python 3.12 o más nuevo.\n\nSe abrirá python.org: descarga el instalador para macOS, instálalo y vuelve a hacer doble clic en «Jugar en Mac»." buttons {"Vale"} default button 1 with title "La Casita de Santa"'
    open "https://www.python.org/downloads/macos/"
    exit 1
fi

if [ ! -x ".venv-mac/bin/python" ] || [ requirements.txt -nt ".venv-mac/listo" ]; then
    echo "Preparando el juego por primera vez (un par de minutos)..."
    "$PY" -m venv .venv-mac || exit 1
    .venv-mac/bin/python -m pip install --upgrade pip >/dev/null
    .venv-mac/bin/python -m pip install -r requirements.txt || { echo "No se pudo instalar. ¿Hay internet?"; read -r -p "Pulsa Intro para cerrar"; exit 1; }
    touch .venv-mac/listo
fi

if [ "$1" = "--2d" ]; then
    exec .venv-mac/bin/python casita_navidena.py
fi
exec .venv-mac/bin/python pueblo_ursina.py "$@"
