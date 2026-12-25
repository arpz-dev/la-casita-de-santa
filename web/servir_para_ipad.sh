#!/bin/bash
# Sirve la versión web en la red de casa para abrirla desde el iPad (mismo Wi-Fi).
# Uso:  bash web/servir_para_ipad.sh      (Ctrl-C para pararlo)
cd "$(dirname "$0")/.." || exit 1
if [ ! -f web/juego/build/web/index.html ]; then
    echo "Falta construir la versión web: python web/hacer_web.py && python -m pygbag --build web/juego"
    exit 1
fi
IP=$(hostname -I 2>/dev/null | awk '{print $1}')
echo ""
echo "  En el iPad, abre Safari y escribe:   http://$IP:8080"
echo "  (el iPad tiene que estar en el mismo Wi-Fi y con internet)"
echo ""
exec .venv/bin/python -m http.server 8080 --bind 0.0.0.0 --directory web/juego/build/web
