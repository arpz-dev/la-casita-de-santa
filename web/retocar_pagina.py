"""Retoca la página que genera pygbag: fondo navideño oscuro y avisos de carga en español.

    python web/retocar_pagina.py          (después de: python -m pygbag --build web/juego)
"""
import os
import sys

PAGINA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "juego", "build", "web", "index.html")
FONDO = "#0e1634"

CAMBIOS = [
    ('platform.document.body.style.background = "#7f7f7f"', f'platform.document.body.style.background = "{FONDO}"'),
    ("background-color:powderblue;", f"background-color:{FONDO};"),
    ("""            background: green;
            color: blue;
            font-weight: bold;
            padding: 12px 24px;""",
     """            background: rgba(30, 42, 90, 0.92);
            color: #ffe18c;
            font-weight: bold;
            font-size: 20px;
            padding: 16px 30px;
            border: 2px solid #f0d278;
            border-radius: 14px;"""),
    ('<div id="infobox">Loading, please wait ...</div>', '<div id="infobox">Cargando el pueblo… ❄</div>'),
    ('msg  = "Ready to start ! Please click/touch page"', 'msg  = "¡Listo! Toca la pantalla o haz clic para empezar"'),
    ('f"installing {pkg}"', 'f"Preparando {pkg}…"'),
    ('<meta name="mobile-web-app-capable" content="yes">',
     f'<meta name="mobile-web-app-capable" content="yes">\n    <meta name="theme-color" content="{FONDO}">'),
]


def main():
    html = open(PAGINA, encoding="utf-8").read()
    for viejo, nuevo in CAMBIOS:
        if html.count(viejo) != 1:
            sys.exit(f"retocar_pagina: no encuentro una sola vez {viejo[:60]!r}")
        html = html.replace(viejo, nuevo)
    open(PAGINA, "w", encoding="utf-8").write(html)
    print("página retocada")


if __name__ == "__main__":
    main()
