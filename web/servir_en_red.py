"""Sirve la versión web en la red de casa, para probarla en el móvil o la tablet (mismo Wi-Fi).

    python web/servir_en_red.py        (Ctrl-C para pararlo)

Antes hay que construirla:
    python web/hacer_web.py
    python -m pygbag --build web/juego
    python web/retocar_pagina.py
"""
import functools
import http.server
import os
import socket
import sys

WEB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "juego", "build", "web")
PUERTO = 8080


def ip_local():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("192.0.2.1", 80))        # no envía nada: solo sirve para saber qué IP usa este ordenador
        return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        s.close()


def main():
    if not os.path.exists(os.path.join(WEB, "index.html")):
        sys.exit("Falta construir la versión web (mira las instrucciones al principio de este archivo).")
    print(f"\n  En el móvil o la tablet abre:   http://{ip_local()}:{PUERTO}\n"
          "  (tiene que estar en el mismo Wi-Fi y con internet)\n")
    manejador = functools.partial(http.server.SimpleHTTPRequestHandler, directory=WEB)
    with http.server.ThreadingHTTPServer(("0.0.0.0", PUERTO), manejador) as srv:
        try:
            srv.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
