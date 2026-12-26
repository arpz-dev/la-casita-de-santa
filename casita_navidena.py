#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
LA CASITA DE SANTA  -  El Pueblo del Polo Norte (todo en 3D)
=============================================================
Paseas en primera persona por un pueblo navideño nevado: el Taller de Santa,
la panadería de la Sra. Claus, Correos, la estación con su tren de vapor que
da vueltas al pueblo (¡puedes subirte!), un lago helado para patinar, un fuerte
de nieve, el establo de los renos y un bosque alrededor.

Entra en las casas, prueba los puestos de comida, busca los regalos de la
lista de Santa, monta en Trueno el reno, conduce el trineo de Santa, cambia
entre el día y la noche... Eres Elfi: habla con Chispa y luego con Papá Noel, recupera
todos los regalos perdidos, déjalos bajo el gran árbol de la plaza ¡y abre el
sobre que te guarda Chispa! Al final, el trineo de Santa es tuyo para volar.

Requisitos:  pip install pygame numpy
Ejecutar:    python casita_navidena.py            (pantalla completa)
             python casita_navidena.py --ventana  (en una ventana)

Controles: WASD / flechas = moverse · ratón = mirar (clic para capturarlo)
           E = hablar / entrar / montar · clic o F = lanzar bola de nieve
           Shift = correr · ESPACIO = saltar (a pie o con el reno) / subir con el trineo
           C = bajar con el trineo · TAB = lista de Santa · N = día / noche
           V o F5 = primera / tercera persona
           L = volver a ver la postal · M = mapa de misiones · ESC = menú (música, noche,
           pantalla completa... con interruptores)
"""
import math
import os
import random
import sys

TEST = "--test" in sys.argv
SIN_MUSICA = TEST or "--sin-musica" in sys.argv or os.environ.get("CASITA_SIN_MUSICA") == "1"   # pruebas: nunca suena la música
if TEST:
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

os.environ.setdefault("SDL_RENDER_SCALE_QUALITY", "1")   # ampliación suave en pantalla completa
import numpy as np
import pygame

W, H = int(os.environ.get("CASITA_W", "1100")), 680
HW, HH = W / 2, H / 2
FPS = 60

pygame.init()
FULLSCREEN = not TEST and "--ventana" not in sys.argv
if TEST:
    screen = pygame.display.set_mode((W, H))
else:
    try:
        # SCALED: el juego se dibuja a 1100x680 y pygame lo amplía a toda la pantalla
        screen = pygame.display.set_mode((W, H), pygame.SCALED | (pygame.FULLSCREEN if FULLSCREEN else 0))
    except pygame.error:
        FULLSCREEN = False
        screen = pygame.display.set_mode((W, H))
pygame.display.set_caption("La Casita de Santa - ¡Feliz Navidad!")
clock = pygame.time.Clock()


# =============================================================================
#  Utilidades generales
# =============================================================================
class QuitGame(Exception):
    pass


# opciones que se cambian con los interruptores del menú de pausa
OPTS = {"nieve": True, "nombres": True, "sombras": True, "luces": True, "_manana": False}
GPU = False          # la versión con tarjeta gráfica (pueblo_ursina.py) lo pone a True


def mouse_hud():
    return pygame.mouse.get_pos()


def is_fullscreen():
    try:
        return bool(pygame.display.get_surface().get_flags() & pygame.FULLSCREEN)
    except Exception:
        return False


def toggle_fullscreen():
    try:
        pygame.display.toggle_fullscreen()
    except pygame.error:
        pass


def draw_snowflake(surf, x, y, r, col=(255, 255, 255), outline=(20, 30, 60)):
    """Copo de nieve de seis brazos (puntero y mirilla)."""
    x, y = float(x), float(y)
    for pas, c, wid in ((0, outline, max(3, int(r * 0.34))), (1, col, max(1, int(r * 0.17)))):
        for a in range(6):
            an = a * math.pi / 3 - math.pi / 2
            ex, ey = x + math.cos(an) * r, y + math.sin(an) * r
            pygame.draw.line(surf, c, (x, y), (ex, ey), wid)
            for k_ in (0.55, 0.8):
                bx, by = x + math.cos(an) * r * k_, y + math.sin(an) * r * k_
                for sd in (-1, 1):
                    a2 = an + sd * 0.75
                    L = r * (0.32 if k_ < 0.7 else 0.2)
                    pygame.draw.line(surf, c, (bx, by), (bx + math.cos(a2) * L, by + math.sin(a2) * L), wid)
        pygame.draw.circle(surf, c, (int(x), int(y)), max(1, int(r * (0.22 if pas == 0 else 0.13))))


def snow_cursor_surface(r=8):
    s = pygame.Surface((2 * r + 6, 2 * r + 6), pygame.SRCALPHA)
    draw_snowflake(s, r + 3, r + 3, r, (255, 255, 255), (30, 50, 110))
    return s


def set_snow_cursor():
    """En la versión pygame, el puntero del sistema pasa a ser un copo de nieve."""
    try:
        cs = snow_cursor_surface()
        pygame.mouse.set_cursor(pygame.cursors.Cursor((cs.get_width() // 2, cs.get_height() // 2), cs))
    except Exception:
        pass


def draw_switch(surf, x, y, on, hover=False):
    """Interruptor tipo móvil: verde encendido, gris apagado."""
    r = pygame.Rect(int(x), int(y - 15), 62, 30)
    pygame.draw.rect(surf, (10, 12, 25), r.move(0, 2), border_radius=15)
    pygame.draw.rect(surf, (70, 185, 95) if on else (85, 88, 110), r, border_radius=15)
    pygame.draw.rect(surf, (255, 240, 190) if hover else (200, 205, 225), r, 2, border_radius=15)
    kx = r.right - 15 if on else r.x + 15
    pygame.draw.circle(surf, (20, 20, 30), (kx, r.centery + 2), 11)
    pygame.draw.circle(surf, (255, 255, 255), (kx, r.centery), 11)
    text(surf, "SÍ" if on else "NO", 13, (255, 255, 255), (r.x + 20 if on else r.right - 20, r.centery), shadow=False, bold=True)


def draw_button(surf, rect, label, col, hover=False):
    c = tuple(min(255, int(v * (1.25 if hover else 1.0))) for v in col)
    panel(surf, rect, c, 240, (255, 235, 170) if hover else (230, 200, 130), radius=rect.h // 2)
    text(surf, label, 24, (255, 255, 255), rect.center, bold=True)


_hl = {}


def highlight(surf, rect):
    k = rect.size
    if k not in _hl:
        _hl[k] = pygame.Surface(k, pygame.SRCALPHA)
        pygame.draw.rect(_hl[k], (255, 255, 255, 26), _hl[k].get_rect(), border_radius=12)
    surf.blit(_hl[k], rect.topleft)


# =============================================================================
#  Mapa del pueblo (tecla M)
# =============================================================================
_map_cache = {}
MAP_SKIP = {"12:00", "¡Feliz Navidad!", "Andén - sube al tren", "POLO NORTE"}


def _map_base(world, size):
    k = (id(world), size)
    if k in _map_cache:
        return _map_cache[k]
    S = size
    sc = S / 112.0          # se ve el pueblo y el anillo del tren
    surf = pygame.Surface((S, S))
    surf.fill((226, 234, 246))

    def P(x, z):          # mismo giro que la vista inicial: el Taller queda arriba
        return (S / 2 - x * sc, S / 2 + (z - TRACK_C[1]) * sc)
    rng = random.Random(3)
    for _ in range(900):
        x, y = rng.uniform(0, S), rng.uniform(0, S)
        pygame.draw.circle(surf, (238, 243, 252), (int(x), int(y)), rng.randint(2, 6))
    # calle principal
    a, b = P(4, -8), P(-4, 56)
    pygame.draw.rect(surf, (196, 204, 222), pygame.Rect(int(a[0]), int(a[1]), int(b[0] - a[0]), int(b[1] - a[1])), border_radius=4)
    # vías del tren
    c = P(TRACK_C[0], TRACK_C[1])
    pygame.draw.circle(surf, (120, 95, 75), (int(c[0]), int(c[1])), int(TRACK_R * sc) + 3, 7)
    for i in range(72):
        an = i / 72 * 2 * math.pi
        x0, z0 = track_point(an, TRACK_R - 1.0)
        x1, z1 = track_point(an, TRACK_R + 1.0)
        pygame.draw.line(surf, (90, 70, 55), P(x0, z0), P(x1, z1), 2)
    pygame.draw.circle(surf, (70, 70, 80), (int(c[0]), int(c[1])), int(TRACK_R * sc) + 3, 1)
    # plaza
    pc = P(PLAZA[0], PLAZA[1])
    pygame.draw.circle(surf, (205, 200, 210), (int(pc[0]), int(pc[1])), int(PLAZA[2] * sc))
    pygame.draw.circle(surf, (170, 160, 175), (int(pc[0]), int(pc[1])), int(PLAZA[2] * sc), 2)
    # árboles del bosque
    for (x, z, s_) in getattr(world, "tree_pos", []):
        q = P(x, z)
        r_ = max(4, int(s_ * sc * 1.1))
        pygame.draw.polygon(surf, (40, 110, 70), [(q[0], q[1] - r_ * 1.3), (q[0] - r_, q[1] + r_ * 0.6), (q[0] + r_, q[1] + r_ * 0.6)])
        pygame.draw.polygon(surf, (250, 252, 255), [(q[0], q[1] - r_ * 1.3), (q[0] - r_ * 0.35, q[1] - r_ * 0.6), (q[0] + r_ * 0.35, q[1] - r_ * 0.6)])
    # edificios, lago...
    for m in world.map_rects:
        if m[0] == "track":
            continue
        if m[0] == "circle":
            _, lx, lz, lr, col = m
            q = P(lx, lz)
            pygame.draw.circle(surf, col, (int(q[0]), int(q[1])), int(lr * sc))
            pygame.draw.circle(surf, (110, 160, 210), (int(q[0]), int(q[1])), int(lr * sc), 2)
            continue
        x0, z0, x1, z1, col = m
        q0, q1 = P(x1, z0), P(x0, z1)
        rr = pygame.Rect(int(q0[0]), int(q0[1]), max(3, int(q1[0] - q0[0])), max(3, int(q1[1] - q0[1])))
        pygame.draw.rect(surf, (90, 80, 90), rr.move(2, 2), border_radius=3)
        pygame.draw.rect(surf, col, rr, border_radius=3)
        pygame.draw.rect(surf, tuple(int(v * 0.6) for v in col), rr, 2, border_radius=3)
    # árbol grande de la plaza
    pygame.draw.polygon(surf, (30, 120, 60), [(pc[0], pc[1] - 16), (pc[0] - 11, pc[1] + 8), (pc[0] + 11, pc[1] + 8)])
    draw_star(surf, pc[0], pc[1] - 17, 6)
    # nombres de los sitios
    seen = set()
    for lb in world.labels:
        if lb["where"] != "out" or lb["size"] < 22 or lb["text"] in MAP_SKIP or lb["text"] in seen:
            continue
        seen.add(lb["text"])
        q = P(lb["pos"][0], lb["pos"][2])
        img = text_img(lb["text"], 13 if lb["size"] <= 22 else 15, (40, 30, 45), True)
        r = img.get_rect(center=(int(q[0]), int(q[1]) - 14))
        bg = pygame.Surface(r.inflate(10, 4).size, pygame.SRCALPHA)
        pygame.draw.rect(bg, (255, 255, 255, 190), bg.get_rect(), border_radius=8)
        surf.blit(bg, r.inflate(10, 4).topleft)
        surf.blit(img, r)
    _map_cache.clear()
    _map_cache[k] = (surf, P)
    return surf, P


def draw_map(surf, world, ppos, yaw, marks, t):
    S = min(H - 96, 600)
    base, P = _map_base(world, S)
    frame = pygame.Rect(0, 0, S + 300, S + 64)
    frame.center = (W // 2, H // 2 + 4)
    panel(surf, frame, (60, 36, 26), 248, radius=22)
    mr = pygame.Rect(frame.x + 22, frame.y + 42, S, S)
    surf.blit(base, mr.topleft)
    pygame.draw.rect(surf, (240, 210, 130), mr, 3, border_radius=4)
    text(surf, "Mapa del Pueblo del Polo Norte", 26, (255, 230, 150), (mr.centerx, frame.y + 22), bold=True)

    def Q(x, z):
        a, b = P(x, z)
        return mr.x + a, mr.y + b
    # misiones
    for (x, z), label, kind in marks:
        q = Q(x, z)
        bob = math.sin(t * 4 + x) * 3
        if kind == "!":
            pygame.draw.circle(surf, (60, 40, 10), (int(q[0]), int(q[1] + 2)), 13)
            pygame.draw.circle(surf, (255, 205, 60), (int(q[0]), int(q[1] + bob)), 12)
            text(surf, "!", 20, (90, 40, 10), (q[0], q[1] + bob), shadow=False, bold=True)
        elif kind == "carta":
            draw_marker(surf, q[0], q[1] + bob, 20, "carta")
        elif kind == "arbol":
            r_ = 15 + 3 * math.sin(t * 3)
            pygame.draw.circle(surf, (255, 225, 120), (int(q[0]), int(q[1])), int(r_ + 6), 3)
        elif kind == "?":
            pygame.draw.circle(surf, (80, 140, 230), (int(q[0]), int(q[1])), int(30 + 4 * math.sin(t * 2)), 3)
            text(surf, "?", 22, (40, 90, 200), (q[0], q[1]), shadow=False, bold=True)
        elif kind == "saco":
            pygame.draw.circle(surf, (200, 40, 50), (int(q[0]), int(q[1])), 6)
            pygame.draw.circle(surf, (255, 220, 120), (int(q[0]), int(q[1])), 6, 2)
            continue
        else:
            pts = [(q[0], q[1] - 10 + bob), (q[0] + 9, q[1] + bob), (q[0], q[1] + 10 + bob), (q[0] - 9, q[1] + bob)]
            pygame.draw.polygon(surf, (220, 50, 60), pts)
            pygame.draw.polygon(surf, (255, 235, 180), pts, 2)
        if label:
            pill(surf, label, 14, (q[0], q[1] - 24 + bob), fg=(255, 245, 220), bg=(70, 30, 30), alpha=215)
    # tú
    q = Q(*ppos)
    fx, fz = math.sin(yaw), math.cos(yaw)
    dx, dy = -fx, fz
    nx, ny = -dy, dx
    tip = (q[0] + dx * 14, q[1] + dy * 14)
    pts = [tip, (q[0] - dx * 8 + nx * 9, q[1] - dy * 8 + ny * 9), (q[0] - dx * 4, q[1] - dy * 4), (q[0] - dx * 8 - nx * 9, q[1] - dy * 8 - ny * 9)]
    pulse = 18 + 5 * math.sin(t * 5)
    pygame.draw.circle(surf, (40, 160, 80), (int(q[0]), int(q[1])), int(pulse), 2)
    pygame.draw.polygon(surf, (20, 20, 30), [(a + 1, b + 2) for a, b in pts])
    pygame.draw.polygon(surf, (40, 170, 80), pts)
    pygame.draw.polygon(surf, (255, 255, 255), pts, 2)
    # leyenda
    lx, ly = mr.right + 24, mr.y + 8
    text(surf, "LEYENDA", 18, (255, 225, 160), (lx, ly + 10), anchor="midleft", bold=True)
    rows = [("tu", "Tú (Elfi)"), ("!", "Misión nueva: habla aquí"), ("obj", "Objetivo de una misión"),
            ("carta", "Entrega una carta"), ("arbol", "Árbol para los regalos"), ("?", "Zona donde buscar"), ("saco", "Elfo esperando su saco")]
    for i, (kd, lab) in enumerate(rows):
        y = ly + 48 + i * 38
        cx_ = lx + 14
        if kd == "tu":
            pygame.draw.polygon(surf, (40, 170, 80), [(cx_, y - 10), (cx_ + 8, y + 8), (cx_, y + 4), (cx_ - 8, y + 8)])
        elif kd == "!":
            pygame.draw.circle(surf, (255, 205, 60), (cx_, y), 11)
            text(surf, "!", 18, (90, 40, 10), (cx_, y), shadow=False, bold=True)
        elif kd == "obj":
            pygame.draw.polygon(surf, (220, 50, 60), [(cx_, y - 10), (cx_ + 9, y), (cx_, y + 10), (cx_ - 9, y)])
        elif kd == "carta":
            draw_marker(surf, cx_, y, 18, "carta")
        elif kd == "arbol":
            pygame.draw.polygon(surf, (30, 120, 60), [(cx_, y - 11), (cx_ - 9, y + 8), (cx_ + 9, y + 8)])
            pygame.draw.circle(surf, (255, 225, 120), (cx_, y), 13, 2)
        elif kd == "?":
            pygame.draw.circle(surf, (80, 140, 230), (cx_, y), 12, 3)
        else:
            pygame.draw.circle(surf, (200, 40, 50), (cx_, y), 6)
        text(surf, lab, 16, (245, 240, 255), (lx + 34, y), anchor="midleft")
    n_obj = sum(1 for m in marks if m[2] != "saco")
    text(surf, "Pendiente: " + (f"{n_obj} sitios" if n_obj else "¡nada! Todo hecho"), 16, (255, 225, 160), (lx, mr.bottom - 64), anchor="midleft", bold=True)
    keycap(surf, "M", lx, mr.bottom - 24, 26)
    text(surf, "cerrar el mapa", 17, (240, 240, 255), (lx + 38, mr.bottom - 24), anchor="midleft")


_test_counter = [0]


def events():
    """Devuelve los eventos; en modo test inyecta pulsaciones al azar."""
    if TEST:
        _test_counter[0] += 1
        if _test_counter[0] % 7 == 0:
            pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE, mod=0, unicode=" ", scancode=0))
        if _test_counter[0] % 5 == 0:
            pos = (random.randint(0, W - 1), random.randint(0, H - 1))
            pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=pos, button=1))
    evs = pygame.event.get()
    for e in evs:
        if e.type == pygame.QUIT:
            raise QuitGame
        if e.type == pygame.KEYDOWN and e.key == pygame.K_F11 and not TEST:
            try:
                pygame.display.toggle_fullscreen()
            except pygame.error:
                pass
    return evs


DT_MAX = 1 / 20      # paso máximo por fotograma (la web lo sube un poco para no ir a cámara lenta)


def tick():
    if TEST:
        clock.tick(0)
        return 1 / 60
    ms = clock.tick(FPS)
    if AUTO_Q:
        quality_update(ms)
    return min(ms / 1000.0, DT_MAX)


def R(x, y, w, h):
    return pygame.Rect(int(x), int(y), int(max(0, w)), int(max(0, h)))


def clamp(v, a, b):
    return a if v < a else b if v > b else v


def lerp(a, b, t):
    return a + (b - a) * t


def lerpc(c1, c2, t):
    a, b, c = c1[0], c1[1], c1[2]
    return (int(a + (c2[0] - a) * t), int(b + (c2[1] - b) * t), int(c + (c2[2] - c) * t))


def ease(t):
    t = clamp(t, 0, 1)
    return t * t * (3 - 2 * t)


def angle_lerp(a, b, t):
    d = (b - a + math.pi) % (2 * math.pi) - math.pi
    return a + d * t


def _find_font(files, sysname=None, bold=False, italic=False):
    for f in files:
        if os.path.exists(f):
            return f
    if sysname:
        try:
            return pygame.font.match_font(sysname, bold=bold, italic=italic)
        except Exception:
            return None
    return None


# fuentes: primero la carpeta "fuentes" junto al juego (así se ve igual en Windows, Mac, Linux y web)
_HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fuentes") + os.sep
_LATO = "/usr/share/fonts/truetype/lato/"
_MS = "/usr/share/fonts/truetype/msttcorefonts/"
_MAC = "/System/Library/Fonts/Supplemental/"
_WIN = os.path.join(os.environ.get("WINDIR", "C:\\Windows"), "Fonts") + os.sep
FONT_REG = _find_font([_HERE + "Lato-Semibold.ttf", _LATO + "Lato-Semibold.ttf", _LATO + "Lato-Regular.ttf"], "dejavusans,helvetica,arial")
FONT_BOLD = _find_font([_HERE + "Lato-Black.ttf", _LATO + "Lato-Black.ttf", _LATO + "Lato-Bold.ttf"], "dejavusans,helvetica,arial", bold=True)
FONT_LETTER = _find_font([_MS + "Georgia_Bold_Italic.ttf", _MS + "georgiaz.ttf", _MAC + "Georgia Bold Italic.ttf", _WIN + "georgiaz.ttf"],
                         "georgia,dejavuserif,timesnewroman", bold=True, italic=True)
FONT_SCRIPT = _find_font([_HERE + "Z003-MediumItalic.otf", "/usr/share/fonts/opentype/urw-base35/Z003-MediumItalic.otf",
                          _MAC + "SnellRoundhand.ttc", _MAC + "Apple Chancery.ttf"], "z003,urwchancery", italic=True)
_fonts = {}


def F(size, bold=False, face=None):
    k = (size, bold, face)
    if k not in _fonts:
        path = face if face else (FONT_BOLD if bold else FONT_REG)
        if path:
            scale = 0.95 if (face and face == FONT_SCRIPT) else (0.9 if (face and face == FONT_LETTER) else 0.72)
            f = pygame.font.Font(path, max(8, int(size * scale)))
        else:
            f = pygame.font.Font(None, size)
            f.set_bold(bold)
        _fonts[k] = f
    return _fonts[k]


_txt_cache = {}


def text_img(s, size, color, bold=False, face=None):
    k = (s, size, color, bold, face)
    img = _txt_cache.get(k)
    if img is None:
        img = F(size, bold, face).render(s, True, color)
        if len(_txt_cache) > 900:
            _txt_cache.clear()
        _txt_cache[k] = img
    return img


def text(surf, s, size, color, pos, anchor="center", shadow=True, bold=False, face=None):
    img = text_img(s, size, color, bold, face)
    r = img.get_rect()
    setattr(r, anchor, (int(pos[0]), int(pos[1])))
    if shadow:
        sh = text_img(s, size, (8, 6, 18), bold, face)
        surf.blit(sh, r.move(1, 2))
    surf.blit(img, r)
    return r


def wrap(s, size, maxw):
    words, lines, cur = s.split(" "), [], ""
    f = F(size)
    for w_ in words:
        t = (cur + " " + w_).strip()
        if f.size(t)[0] > maxw and cur:
            lines.append(cur)
            cur = w_
        else:
            cur = t
    if cur:
        lines.append(cur)
    return lines


def vgrad(w, h, stops):
    s = pygame.Surface((w, h))
    for y in range(h):
        t = y / max(1, h - 1)
        c = stops[-1][1]
        for i in range(len(stops) - 1):
            if stops[i][0] <= t <= stops[i + 1][0]:
                k = (t - stops[i][0]) / max(1e-6, stops[i + 1][0] - stops[i][0])
                c = lerpc(stops[i][1], stops[i + 1][1], k)
                break
        pygame.draw.line(s, c, (0, y), (w, y))
    return s


_glows = {}


def glow(surf, cx, cy, r, color):
    """Halo de luz aditivo."""
    r = max(4, int(r) // 4 * 4)
    k = (r, color)
    g = _glows.get(k)
    if g is None:
        g = pygame.Surface((2 * r, 2 * r))
        g.fill((0, 0, 0))
        for i in range(r, 0, -2):
            q = (1 - i / r) ** 2
            pygame.draw.circle(g, (int(color[0] * q), int(color[1] * q), int(color[2] * q)), (r, r), i)
        if len(_glows) > 300:
            _glows.clear()
        _glows[k] = g
    surf.blit(g, (int(cx - r), int(cy - r)), special_flags=pygame.BLEND_ADD)


_panels = {}


def panel(surf, rect, color=(10, 15, 35), alpha=200, border=(240, 210, 120), radius=16, shadow=True):
    """Panel con degradado, brillo interior, borde dorado y sombra suave (se cachea)."""
    w, h = int(rect.w), int(rect.h)
    if w < 4 or h < 4:
        return
    color = tuple(int(c) for c in color)
    border = tuple(int(c) for c in border) if border else None
    k = (w, h, color, alpha, border, radius, shadow)
    img = _panels.get(k)
    pad = 10 if shadow else 0
    if img is None:
        img = pygame.Surface((w + pad * 2, h + pad * 2), pygame.SRCALPHA)
        if shadow:
            for i in range(5):
                pygame.draw.rect(img, (0, 0, 0, 22), pygame.Rect(pad - 5 + i, pad - 1 + i + 3, w + 10 - 2 * i, h + 10 - 2 * i), border_radius=radius + 5 - i)
        top = tuple(min(255, int(c * 1.7 + 18)) for c in color)
        grad = pygame.Surface((w, h), pygame.SRCALPHA)
        for y in range(h):
            q = y / max(1, h - 1)
            c = lerpc(top, color, min(1.0, q * 1.6))
            pygame.draw.line(grad, c + (alpha,), (0, y), (w, y))
        mask = pygame.Surface((w, h), pygame.SRCALPHA)
        pygame.draw.rect(mask, (255, 255, 255, 255), mask.get_rect(), border_radius=radius)
        grad.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
        img.blit(grad, (pad, pad))
        pygame.draw.rect(img, (255, 255, 255, 34), pygame.Rect(pad + 3, pad + 3, w - 6, h - 6), 1, border_radius=max(2, radius - 3))
        if border:
            pygame.draw.rect(img, border + (235,), pygame.Rect(pad, pad, w, h), 2, border_radius=radius)
        if len(_panels) > 220:
            _panels.clear()
        _panels[k] = img
    surf.blit(img, (int(rect.x) - pad, int(rect.y) - pad))


def keycap(surf, label, x, y, h=26):
    """Dibuja una tecla (estilo tecla de teclado) con su texto. Devuelve el ancho."""
    img = text_img(label, int(h * 0.9), (60, 40, 25), True)
    w = max(h, img.get_width() + 14)
    r = pygame.Rect(int(x), int(y - h / 2), w, h)
    pygame.draw.rect(surf, (120, 85, 45), r.move(0, 3), border_radius=7)
    pygame.draw.rect(surf, (252, 244, 222), r, border_radius=7)
    pygame.draw.rect(surf, (215, 180, 110), r, 2, border_radius=7)
    surf.blit(img, img.get_rect(center=(r.centerx, r.centery)))
    return w


def keys_row(surf, items, cx, y, size=20):
    """Fila centrada de [tecla] texto."""
    parts = []
    total = 0
    for key, lab in items:
        kw = max(24, text_img(key, int(24 * 0.9), (0, 0, 0), True).get_width() + 14)
        lw = text_img(lab, size, (255, 255, 255)).get_width()
        parts.append((key, lab, kw, lw))
        total += kw + 6 + lw + 18
    x = cx - total / 2
    for key, lab, kw, lw in parts:
        keycap(surf, key, x, y, 24)
        text(surf, lab, size, (240, 240, 255), (x + kw + 6, y), anchor="midleft")
        x += kw + 6 + lw + 18


def pill(surf, s, size, pos, fg=(255, 255, 255), bg=(15, 20, 40), alpha=170, bold=True):
    img = text_img(s, size, fg, bold)
    r = img.get_rect(center=(int(pos[0]), int(pos[1]))).inflate(16, 6)
    bgs = pygame.Surface(r.size, pygame.SRCALPHA)
    pygame.draw.rect(bgs, bg + (alpha,), bgs.get_rect(), border_radius=r.h // 2)
    surf.blit(bgs, r.topleft)
    surf.blit(img, img.get_rect(center=r.center))
    return r


_hearts = {}


def draw_heart(surf, cx, cy, s, col):
    """Corazón con bordes suaves (se dibuja a 4x y se reduce)."""
    k = (int(s * 2) / 2, tuple(col))
    img = _hearts.get(k)
    if img is None:
        q = 4
        S = k[0] * q
        big = pygame.Surface((int(S * 2.4) + 4, int(S * 2.4) + 4), pygame.SRCALPHA)
        c0, c1 = big.get_width() / 2, S * 0.95
        pygame.draw.circle(big, col, (int(c0 - S * 0.5), int(c1 - S * 0.2)), max(1, int(S * 0.56)))
        pygame.draw.circle(big, col, (int(c0 + S * 0.5), int(c1 - S * 0.2)), max(1, int(S * 0.56)))
        pygame.draw.polygon(big, col, [(c0 - S * 1.03, c1 - S * 0.05), (c0 + S * 1.03, c1 - S * 0.05), (c0, c1 + S * 1.15)])
        img = pygame.transform.smoothscale(big, (big.get_width() // q, big.get_height() // q))
        if len(_hearts) > 200:
            _hearts.clear()
        _hearts[k] = (img, c0 / q, c1 / q)
        img = _hearts[k]
    im, ox, oy = img
    surf.blit(im, (int(cx - ox), int(cy - oy)))


def draw_sun(surf, cx, cy, r, col=(255, 210, 80)):
    for i in range(8):
        a = i / 8 * 2 * math.pi
        pygame.draw.line(surf, col, (cx + math.cos(a) * r * 1.25, cy + math.sin(a) * r * 1.25), (cx + math.cos(a) * r * 1.7, cy + math.sin(a) * r * 1.7), max(2, int(r * 0.25)))
    pygame.draw.circle(surf, col, (int(cx), int(cy)), int(r))


def draw_moon(surf, cx, cy, r, bg):
    pygame.draw.circle(surf, (245, 240, 205), (int(cx), int(cy)), int(r))
    pygame.draw.circle(surf, bg, (int(cx + r * 0.45), int(cy - r * 0.3)), int(r * 0.85))


def make_vignette():
    """Bordes oscuros. Es una imagen opaca que se multiplica sobre la pantalla:
    se ve igual que una capa negra semitransparente y en el navegador cuesta mucho menos."""
    yy, xx = np.mgrid[0:H, 0:W]
    d = np.sqrt(((xx - HW) / HW) ** 2 + ((yy - HH) / HH) ** 2)
    k = (255 - np.clip((d - 0.62) / 0.75, 0, 1) ** 1.7 * 150).astype(np.uint8)
    v = pygame.Surface((W, H))
    px = pygame.surfarray.pixels3d(v)
    px[:] = k.T[:, :, None]
    del px
    return v


def set_grab(on):
    try:
        pygame.event.set_grab(on)
        pygame.mouse.set_visible(not on)
        pygame.mouse.get_rel()
    except pygame.error:
        pass


# =============================================================================
#  Audio sintetizado (sin archivos externos)
# =============================================================================
NOTE = {"C4": 261.63, "D4": 293.66, "E4": 329.63, "F4": 349.23, "G4": 392.0, "A4": 440.0,
        "B4": 493.88, "C5": 523.25, "D5": 587.33, "E5": 659.25, "G5": 783.99, "C6": 1046.5}


class Audio:
    def __init__(self):
        self.ok = False
        self.music_on = not SIN_MUSICA
        self.sfx = {}
        try:
            pygame.mixer.init(22050, -16, 2, 512)
            info = pygame.mixer.get_init()
            if not info:
                return
            self.sr, _, self.ch = info
            self.ok = True
            self._build()
        except Exception:
            self.ok = False

    def _wave(self, freq, dur, vol=0.4, kind="bell"):
        n = int(self.sr * dur)
        t = np.arange(n) / self.sr
        if kind == "bell":
            w = (np.sin(2 * np.pi * freq * t) * np.exp(-t * 3.5)
                 + 0.45 * np.sin(2 * np.pi * freq * 2 * t) * np.exp(-t * 6)
                 + 0.2 * np.sin(2 * np.pi * freq * 3.01 * t) * np.exp(-t * 9))
        elif kind == "square":
            w = np.sign(np.sin(2 * np.pi * freq * t)) * np.exp(-t * 5) * 0.5
        elif kind == "noise":
            w = np.random.uniform(-1, 1, n) * np.exp(-t * 25)
        elif kind == "slide":
            f = np.linspace(freq, freq * 0.4, n)
            w = np.sin(2 * np.pi * np.cumsum(f) / self.sr) * np.exp(-t * 4)
        elif kind == "whistle":
            vib = 1 + 0.01 * np.sin(2 * np.pi * 6 * t)
            env = np.minimum(1, t / 0.08) * np.clip((dur - t) / 0.25, 0, 1)
            w = (np.sin(2 * np.pi * 466 * vib * t) + np.sin(2 * np.pi * 587 * vib * t) + np.sin(2 * np.pi * 698 * vib * t)) / 3 * env
            w = w + np.random.uniform(-0.15, 0.15, n) * env
        else:
            w = np.sin(2 * np.pi * freq * t) * np.exp(-t * 5)
        att = min(n, int(self.sr * 0.004))
        w[:att] *= np.linspace(0, 1, att)
        return w * vol

    def _snd(self, w):
        w = np.clip(w, -1, 1)
        a = (w * 30000).astype(np.int16)
        if self.ch == 2:
            a = np.ascontiguousarray(np.column_stack([a, a]))
        return pygame.sndarray.make_sound(a)

    def _ambient(self):
        """Música ambiente relajada: acordes suaves de fondo y una cajita de música lejana (bucle sin cortes)."""
        sr = self.sr
        hz = lambda m: 440.0 * 2 ** ((m - 69) / 12)
        chords = [(48, [60, 64, 67, 71]), (45, [57, 60, 64, 67]), (41, [57, 60, 64, 65]), (43, [55, 59, 62, 67]),
                  (48, [60, 64, 67, 72]), (45, [57, 60, 64, 69]), (41, [53, 57, 60, 64]), (43, [55, 59, 62, 65])]
        bar = 4.6
        L = int(sr * bar * len(chords))
        buf = np.zeros(L)
        rr = np.random.RandomState(7)
        for ci, (bass, notes) in enumerate(chords):
            st = int(ci * bar * sr)
            n = int((bar + 2.4) * sr)
            t = np.arange(n) / sr
            env = np.minimum(1, t / 1.6) * np.clip((bar + 2.4 - t) / 2.2, 0, 1)
            env = env * env * (3 - 2 * env)
            w = 0.5 * np.sin(2 * np.pi * hz(bass - 12) * t)
            for m in notes:
                f = hz(m)
                w += 0.32 * (np.sin(2 * np.pi * f * t) + np.sin(2 * np.pi * f * 1.003 * t + 1.0)) * 0.5
                w += 0.05 * np.sin(2 * np.pi * f * 2 * t)
            w *= env * (1 + 0.12 * np.sin(2 * np.pi * 0.25 * t))
            idx = (st + np.arange(n)) % L
            np.add.at(buf, idx, w * 0.09)
            # cajita de música: unas pocas notas sueltas y lejanas
            k_t = rr.uniform(0.3, 1.0)
            while k_t < bar - 0.3:
                m = rr.choice(notes) + 12 * rr.choice([1, 1, 2])
                d = 2.4
                tb = np.arange(int(sr * d)) / sr
                b = (np.sin(2 * np.pi * hz(m) * tb) + 0.25 * np.sin(2 * np.pi * hz(m) * 2.01 * tb) * np.exp(-tb * 3)) * np.exp(-tb * 1.6)
                b[:int(sr * 0.006)] *= np.linspace(0, 1, int(sr * 0.006))
                i0 = st + int(k_t * sr)
                np.add.at(buf, (i0 + np.arange(len(b))) % L, b * 0.045)
                k_t += rr.choice([0.6, 0.9, 1.2, 1.5])
        # filtro paso bajo suave (sonido cálido, sin agudos chillones)
        k_ = np.hanning(9)
        k_ /= k_.sum()
        ext = np.concatenate([buf[-8:], buf, buf[:8]])
        buf = np.convolve(ext, k_, mode="same")[8:-8]
        return buf / max(1e-6, np.abs(buf).max()) * 0.55

    def _build(self):
        self.music = self._snd(self._ambient())
        self.sfx["catch"] = self._snd(self._wave(NOTE["E5"] * 2, 0.35, 0.35))
        self.sfx["star"] = self._snd(self._wave(NOTE["G5"] * 2, 0.5, 0.35) + np.pad(self._wave(NOTE["C6"] * 2, 0.4, 0.3), (int(self.sr * .1), 0))[:int(self.sr * .5)])
        self.sfx["bad"] = self._snd(self._wave(110, 0.35, 0.35, "square"))
        self.sfx["flip"] = self._snd(self._wave(900, 0.06, 0.25, "noise"))
        self.sfx["throw"] = self._snd(self._wave(0, 0.18, 0.2, "noise"))
        self.sfx["hit"] = self._snd(self._wave(500, 0.25, 0.35, "slide"))
        self.sfx["door"] = self._snd(self._wave(120, 0.5, 0.45, "sine") + self._wave(0, 0.5, 0.1, "noise"))
        self.sfx["talk"] = self._snd(self._wave(NOTE["C5"] * 2, 0.08, 0.15, "sine"))
        self.sfx["whistle"] = self._snd(self._wave(0, 1.3, 0.35, "whistle"))
        self.sfx["pop"] = self._snd(self._wave(700, 0.12, 0.3, "slide"))
        self.sfx["ding"] = self._snd(self._wave(NOTE["G5"] * 2, 0.3, 0.14))
        arp = np.zeros(int(self.sr * 1.4))
        for i, nm in enumerate(["C5", "E5", "G5", "C6"]):
            w = self._wave(NOTE[nm], 0.9, 0.3)
            st = int(i * 0.12 * self.sr)
            arp[st:st + len(w)] += w[:len(arp) - st]
        self.sfx["win"] = self._snd(arp)
        self.sfx["boom"] = self._snd(self._wave(60, 0.6, 0.5, "sine") + self._wave(0, 0.6, 0.25, "noise"))

    def start_music(self):
        if self.ok and self.music_on:
            self.music.set_volume(0.22)
            self.music.play(loops=-1)

    def toggle(self):
        if not self.ok:
            return
        self.music_on = not self.music_on
        if self.music_on:
            self.start_music()
        else:
            self.music.stop()

    def play(self, name):
        if self.ok and name in self.sfx:
            self.sfx[name].play()


# =============================================================================
#  Dibujos 2D (retratos, iconos y recreativas)
# =============================================================================
GIFT_COLS = [(220, 40, 50), (40, 160, 70), (50, 110, 220), (230, 180, 40), (170, 60, 200), (240, 240, 245)]


def star_pts(cx, cy, r, inner=0.45, n=5, rot=-math.pi / 2):
    return [(cx + math.cos(rot + i * math.pi / n) * (r if i % 2 == 0 else r * inner),
             cy + math.sin(rot + i * math.pi / n) * (r if i % 2 == 0 else r * inner)) for i in range(n * 2)]


def draw_star(surf, cx, cy, r, color=(255, 215, 60), outline=(150, 100, 20), rot=-math.pi / 2):
    pts = star_pts(cx, cy, r, rot=rot)
    pygame.draw.polygon(surf, color, pts)
    if outline:
        pygame.draw.polygon(surf, outline, pts, 2)


def draw_gift(surf, x, y, w, h, col, rib=(250, 220, 80)):
    pygame.draw.rect(surf, col, R(x, y, w, h), border_radius=3)
    dark = tuple(max(0, c - 60) for c in col)
    pygame.draw.rect(surf, dark, R(x, y, w, h), 2, border_radius=3)
    rw = max(3, int(w / 6))
    pygame.draw.rect(surf, rib, R(x + w / 2 - rw / 2, y, rw, h))
    pygame.draw.rect(surf, rib, R(x, y + h / 2 - rw / 2, w, rw))
    bx, by = x + w / 2, y
    pygame.draw.ellipse(surf, rib, R(bx - w * 0.36, by - h * 0.26, w * 0.34, h * 0.3))
    pygame.draw.ellipse(surf, rib, R(bx + w * 0.02, by - h * 0.26, w * 0.34, h * 0.3))
    pygame.draw.circle(surf, dark if rib == col else rib, (int(bx), int(by)), max(2, rw // 2 + 1))


def draw_tree2d(surf, cx, base, s, col=(25, 110, 55), snow=True):
    pygame.draw.rect(surf, (95, 58, 30), R(cx - s * 0.1, base - s * 0.22, s * 0.2, s * 0.24))
    for w_, y0, y1 in [(1.0, 0.18, 0.72), (0.8, 0.5, 1.05), (0.58, 0.82, 1.38)]:
        L = (cx - s * w_ / 2, base - s * y0)
        Rr = (cx + s * w_ / 2, base - s * y0)
        A = (cx, base - s * y1)
        pygame.draw.polygon(surf, col, [L, Rr, A])
        pygame.draw.polygon(surf, tuple(max(0, c - 25) for c in col), [L, (cx, base - s * y0), A])
        if snow:
            k = 0.3
            pygame.draw.polygon(surf, (240, 245, 255), [A, (A[0] + (L[0] - A[0]) * k, A[1] + (L[1] - A[1]) * k),
                                                         (cx, A[1] + (L[1] - A[1]) * k * 0.75),
                                                         (A[0] + (Rr[0] - A[0]) * k, A[1] + (Rr[1] - A[1]) * k)])
            pygame.draw.line(surf, (240, 245, 255), L, Rr, max(2, int(s * 0.04)))


def draw_bell(surf, cx, cy, s, col=(240, 190, 40)):
    pts = [(cx - s * 0.42, cy + s * 0.32), (cx - s * 0.32, cy + s * 0.05), (cx - s * 0.28, cy - s * 0.2),
           (cx - s * 0.15, cy - s * 0.36), (cx, cy - s * 0.4), (cx + s * 0.15, cy - s * 0.36),
           (cx + s * 0.28, cy - s * 0.2), (cx + s * 0.32, cy + s * 0.05), (cx + s * 0.42, cy + s * 0.32)]
    pygame.draw.polygon(surf, col, pts)
    pygame.draw.polygon(surf, (160, 110, 20), pts, 2)
    pygame.draw.circle(surf, (160, 110, 20), (int(cx), int(cy + s * 0.38)), int(s * 0.09))
    pygame.draw.circle(surf, (200, 30, 40), (int(cx), int(cy - s * 0.44)), int(s * 0.07))


def draw_candy(surf, cx, cy, s):
    pts = [(cx - s * 0.05, cy + s * 0.45 - i * s * 0.045) for i in range(14)]
    for i in range(12):
        a = math.pi - i * math.pi / 11
        pts.append((cx + s * 0.13 + math.cos(a) * s * 0.18, cy - s * 0.18 - math.sin(a) * s * 0.18))
    for i, p in enumerate(pts):
        pygame.draw.circle(surf, (220, 30, 40) if (i // 2) % 2 == 0 else (250, 250, 250), (int(p[0]), int(p[1])), int(s * 0.075))


def draw_snowman2d(surf, cx, cy, s):
    for yy, rr in ((0.22, 0.25), (-0.12, 0.18)):
        pygame.draw.circle(surf, (245, 248, 255), (int(cx), int(cy + s * yy)), int(s * rr))
        pygame.draw.circle(surf, (180, 190, 210), (int(cx), int(cy + s * yy)), int(s * rr), 2)
    pygame.draw.rect(surf, (30, 30, 35), R(cx - s * 0.13, cy - s * 0.42, s * 0.26, s * 0.18))
    pygame.draw.rect(surf, (30, 30, 35), R(cx - s * 0.2, cy - s * 0.27, s * 0.4, s * 0.05))
    for dx in (-0.06, 0.06):
        pygame.draw.circle(surf, (20, 20, 20), (int(cx + dx * s), int(cy - s * 0.15)), max(2, int(s * 0.025)))
    pygame.draw.polygon(surf, (250, 130, 30), [(cx, cy - s * 0.1), (cx + s * 0.15, cy - s * 0.07), (cx, cy - s * 0.05)])
    pygame.draw.rect(surf, (200, 30, 40), R(cx - s * 0.17, cy + s * 0.0, s * 0.34, s * 0.06))


def draw_ornament(surf, cx, cy, s, col=(60, 120, 230)):
    pygame.draw.circle(surf, col, (int(cx), int(cy + s * 0.05)), int(s * 0.33))
    pygame.draw.circle(surf, (255, 255, 255), (int(cx - s * 0.1), int(cy - s * 0.07)), int(s * 0.07))
    pygame.draw.rect(surf, (230, 190, 60), R(cx - s * 0.08, cy - s * 0.36, s * 0.16, s * 0.1))
    pygame.draw.arc(surf, (255, 230, 120), R(cx - s * 0.33, cy - s * 0.1, s * 0.66, s * 0.3), math.pi, 2 * math.pi, 3)


def draw_sock(surf, cx, cy, s):
    pts = [(cx - s * 0.18, cy - s * 0.3), (cx + s * 0.12, cy - s * 0.3), (cx + s * 0.12, cy + s * 0.1),
           (cx + s * 0.32, cy + s * 0.22), (cx + s * 0.28, cy + s * 0.4), (cx - s * 0.12, cy + s * 0.36), (cx - s * 0.18, cy + s * 0.2)]
    pygame.draw.polygon(surf, (210, 30, 40), pts)
    pygame.draw.rect(surf, (250, 250, 250), R(cx - s * 0.22, cy - s * 0.42, s * 0.38, s * 0.15), border_radius=4)


def draw_icon(surf, name, cx, cy, s):
    if name == "tree":
        draw_tree2d(surf, cx, cy + s * 0.48, s * 0.72, snow=False)
        draw_star(surf, cx, cy - s * 0.52, s * 0.12)
    elif name == "star":
        draw_star(surf, cx, cy, s * 0.42)
    elif name == "bell":
        draw_bell(surf, cx, cy, s)
    elif name == "candy":
        draw_candy(surf, cx, cy, s)
    elif name == "gift":
        draw_gift(surf, cx - s * 0.3, cy - s * 0.18, s * 0.6, s * 0.5, (40, 150, 70), (220, 40, 50))
    elif name == "snowman":
        draw_snowman2d(surf, cx, cy, s)
    elif name == "ball":
        draw_ornament(surf, cx, cy, s)
    elif name == "sock":
        draw_sock(surf, cx, cy, s)


def draw_face(surf, cx, cy, s, kind="elf", blink=False):
    """Retrato para el cuadro de diálogo."""
    skin = (245, 200, 165)
    if kind == "reno":
        pygame.draw.ellipse(surf, (225, 215, 200), R(cx - s * 0.5, cy - s * 0.5, s, s * 1.1))
        for sx in (-1, 1):
            pygame.draw.line(surf, (210, 180, 130), (cx + sx * s * 0.25, cy - s * 0.45), (cx + sx * s * 0.6, cy - s * 1.0), 5)
            pygame.draw.line(surf, (210, 180, 130), (cx + sx * s * 0.45, cy - s * 0.75), (cx + sx * s * 0.8, cy - s * 0.7), 4)
        pygame.draw.circle(surf, (30, 25, 25), (int(cx), int(cy + s * 0.45)), int(s * 0.14))
        pygame.draw.rect(surf, (200, 30, 40), R(cx - s * 0.5, cy + s * 0.6, s, s * 0.18), border_radius=4)
        for dx in (-0.2, 0.2):
            pygame.draw.circle(surf, (20, 20, 20), (int(cx + dx * s), int(cy - s * 0.05)), int(s * 0.07))
        return
    if kind in ("elf", "elfa", "jefe"):
        pygame.draw.polygon(surf, skin, [(cx - s * 0.45, cy), (cx - s * 0.95, cy - s * 0.35), (cx - s * 0.4, cy + s * 0.25)])
        pygame.draw.polygon(surf, skin, [(cx + s * 0.45, cy), (cx + s * 0.95, cy - s * 0.35), (cx + s * 0.4, cy + s * 0.25)])
    pygame.draw.circle(surf, skin, (int(cx), int(cy + s * 0.1)), int(s * 0.5))
    if kind == "santa":
        pygame.draw.ellipse(surf, (250, 250, 250), R(cx - s * 0.55, cy + s * 0.05, s * 1.1, s * 0.85))
        pygame.draw.ellipse(surf, (250, 250, 250), R(cx - s * 0.4, cy + s * 0.08, s * 0.8, s * 0.2))
    if kind == "claus":
        pygame.draw.ellipse(surf, (240, 240, 245), R(cx - s * 0.55, cy - s * 0.55, s * 1.1, s * 0.6))
        pygame.draw.circle(surf, (240, 240, 245), (int(cx), int(cy - s * 0.6)), int(s * 0.25))
    if kind == "elfa":
        for sx in (-1, 1):
            pygame.draw.ellipse(surf, (235, 195, 90), R(cx + sx * s * 0.45 - s * 0.12, cy - s * 0.1, s * 0.24, s * 0.7))
    if kind in ("santa", "elf", "elfa"):
        hc = (210, 30, 40) if kind == "santa" else (30, 140, 60)
        pygame.draw.polygon(surf, hc, [(cx - s * 0.52, cy - s * 0.2), (cx + s * 0.52, cy - s * 0.2), (cx + s * 0.75, cy - s * 1.1)])
        pygame.draw.rect(surf, (250, 250, 250) if kind == "santa" else (210, 35, 40), R(cx - s * 0.58, cy - s * 0.32, s * 1.16, s * 0.2), border_radius=5)
        pygame.draw.circle(surf, (250, 250, 250), (int(cx + s * 0.78), int(cy - s * 1.12)), int(s * 0.13))
    if kind == "jefe":
        pygame.draw.rect(surf, (30, 50, 120), R(cx - s * 0.5, cy - s * 0.55, s, s * 0.35), border_radius=4)
        pygame.draw.rect(surf, (20, 35, 90), R(cx - s * 0.3, cy - s * 0.25, s * 0.85, s * 0.1))
        pygame.draw.circle(surf, (240, 200, 60), (int(cx), int(cy - s * 0.4)), int(s * 0.08))
    for dx in (-0.18, 0.18):
        if blink:
            pygame.draw.line(surf, (30, 20, 20), (cx + dx * s - s * 0.07, cy + s * 0.02), (cx + dx * s + s * 0.07, cy + s * 0.02), 3)
        else:
            pygame.draw.circle(surf, (30, 20, 20), (int(cx + dx * s), int(cy + s * 0.02)), int(s * 0.07))
        if kind == "claus":
            pygame.draw.circle(surf, (220, 180, 60), (int(cx + dx * s), int(cy + s * 0.02)), int(s * 0.13), 2)
        pygame.draw.circle(surf, (250, 150, 150), (int(cx + dx * s * 1.6), int(cy + s * 0.2)), int(s * 0.08))
    pygame.draw.circle(surf, (235, 160, 130), (int(cx), int(cy + s * 0.15)), int(s * 0.07))
    if kind != "santa":
        pygame.draw.arc(surf, (150, 40, 40), R(cx - s * 0.2, cy + s * 0.1, s * 0.4, s * 0.3), math.pi * 1.1, math.pi * 1.9, 3)


def draw_sleigh2d(surf, x, y, s, t):
    """Trineo 2D (para la recreativa de las chimeneas)."""
    for i in range(4):
        rx = x + s * (90 + i * 55)
        ry_ = y + math.sin(t * 6 + i) * s * 4 - s * 10
        cb = (130, 85, 50)
        pygame.draw.ellipse(surf, cb, R(rx - s * 20, ry_ - s * 8, s * 40, s * 16))
        leg = math.sin(t * 10 + i) * s * 6
        for lx, ph in ((-14, 1), (12, -1)):
            pygame.draw.line(surf, cb, (rx + s * lx, ry_ + s * 5), (rx + s * lx + leg * ph, ry_ + s * 20), max(2, int(s * 3)))
        pygame.draw.line(surf, cb, (rx + s * 16, ry_ - s * 2), (rx + s * 24, ry_ - s * 16), max(2, int(s * 5)))
        pygame.draw.ellipse(surf, cb, R(rx + s * 20, ry_ - s * 22, s * 14, s * 9))
        pygame.draw.line(surf, (200, 170, 120), (rx + s * 24, ry_ - s * 21), (rx + s * 20, ry_ - s * 32), 2)
    pygame.draw.line(surf, (230, 190, 60), (x + s * 60, y - s * 15), (x + s * 255, y - s * 20), 1)
    pygame.draw.circle(surf, (210, 30, 40), (int(x + s * 22), int(y - s * 38)), int(s * 13))
    pygame.draw.circle(surf, (245, 200, 165), (int(x + s * 24), int(y - s * 55)), int(s * 8))
    pygame.draw.circle(surf, (250, 250, 250), (int(x + s * 26), int(y - s * 50)), int(s * 7))
    pygame.draw.polygon(surf, (210, 30, 40), [(x + s * 15, y - s * 60), (x + s * 33, y - s * 60), (x + s * 10, y - s * 74)])
    draw_gift(surf, x - s * 12, y - s * 52, s * 18, s * 16, (40, 150, 70))
    pygame.draw.polygon(surf, (200, 30, 40), [(x - s * 10, y - s * 35), (x + s * 5, y - s * 5), (x + s * 60, y - s * 5), (x + s * 75, y - s * 25), (x + s * 55, y - s * 22), (x + s * 35, y - s * 30)])
    pygame.draw.line(surf, (240, 200, 70), (x - s * 5, y + s * 2), (x + s * 70, y + s * 2), max(2, int(s * 3)))


class Snow2D:
    def __init__(self, n):
        self.p = [[random.uniform(0, W), random.uniform(0, H), random.uniform(1, 3.4), random.uniform(0, 6.3)] for _ in range(n)]

    def update(self, dt, t):
        for f in self.p:
            f[1] += (18 + f[2] * 20) * dt
            f[0] += math.sin(t * 1.3 + f[3]) * 18 * dt
            if f[1] > H + 5:
                f[1] = -5
                f[0] = random.uniform(0, W)

    def draw(self, surf):
        for f in self.p:
            pygame.draw.circle(surf, (245, 248, 255), (int(f[0]), int(f[1])), int(f[2]))


# =============================================================================
#  Motor 3D sencillo (polígonos planos + algoritmo del pintor)
# =============================================================================
FOV = math.radians(74)
FOCAL = HW / math.tan(FOV / 2)
TX = HW / FOCAL * 1.02
TY = HH / FOCAL * 1.02
NEARZ = 0.1
LIGHT = np.array([0.35, 0.85, 0.42])
LIGHT = LIGHT / np.linalg.norm(LIGHT)
AMB = 0.52
FAR_DEFAULT = 85.0
VIEW_K = 1.0         # distancia de dibujo (la versión web la baja para ir más fluida)

# Calidad gráfica. En la web (AUTO_Q) se ajusta sola según los fps del dispositivo.
#   (distancia de dibujo, cantidad de nieve, área mínima de un polígono en px², distancia de los halos)
Q_LEVELS = [(0.40, 0.20, 7.0, 24), (0.52, 0.38, 3.5, 32), (0.70, 0.65, 1.2, 44), (1.0, 1.0, 0.0, 55)]
Q_NAMES = ["mínima", "baja", "media", "alta"]
Q = {"lvl": 3, "snow": 1.0, "minpx": 0.0, "glow_d": 55}
AUTO_Q = False
_QS = {"ema": 0.0, "slow": 0.0, "fast": 0.0, "cool": 3.0, "cap": 3, "up_at": -99.0, "clock": 0.0}


def set_quality(lvl):
    global VIEW_K
    lvl = int(clamp(lvl, 0, len(Q_LEVELS) - 1))
    VIEW_K, Q["snow"], Q["minpx"], Q["glow_d"] = Q_LEVELS[lvl]
    Q["lvl"] = lvl


def quality_update(ms):
    """Baja la calidad si el juego va a trompicones y la sube si va sobrado."""
    f = _QS
    if ms <= 0 or ms > 600:          # pausas, cargas, pestaña oculta: no cuentan
        return
    sec = ms / 1000.0
    f["clock"] += sec
    f["ema"] = ms if f["ema"] <= 0 else f["ema"] * 0.92 + ms * 0.08
    fps = 1000.0 / f["ema"]
    f["cool"] -= sec
    f["slow"] = f["slow"] + sec if fps < 22 else 0.0
    f["fast"] = f["fast"] + sec if fps > 33 else 0.0
    if f["cool"] > 0:
        return
    lvl = Q["lvl"]
    if f["slow"] > 1.2 and lvl > 0:
        if f["clock"] - f["up_at"] < 10:       # acababa de subir y no aguanta: ese es el techo
            f["cap"] = lvl - 1
        set_quality(lvl - 1)
        f["cool"], f["slow"], f["fast"] = 2.0, 0.0, 0.0
    elif f["fast"] > 4.0 and lvl < f["cap"]:
        set_quality(lvl + 1)
        f["up_at"] = f["clock"]
        f["cool"], f["slow"], f["fast"] = 3.0, 0.0, 0.0


class Geo:
    """Acumula polígonos (3 o 4 vértices) antes de compilarlos a arrays numpy."""

    def __init__(self, tint=None):
        self.V, self.N, self.C, self.B, self.E, self.T, self.D = [], [], [], [], [], [], []
        self.tint = None if tint is None else np.asarray(tint, float)

    def poly(self, pts, color, normal=None, ref=None, bias=0.0, emis=False, two=False, jit=0, far=None):
        P = [np.asarray(p, dtype=float) for p in pts]
        if normal is None:
            n = np.cross(P[1] - P[0], P[2] - P[0])
            if np.linalg.norm(n) < 1e-9 and len(P) > 3:
                n = np.cross(P[2] - P[0], P[3] - P[0])
            if np.linalg.norm(n) < 1e-12:
                n = np.array([0.0, 1.0, 0.0])
            n = n / np.linalg.norm(n)
            if ref is not None:
                c = sum(P) / len(P)
                if np.dot(n, c - np.asarray(ref, float)) < 0:
                    n = -n
        else:
            n = np.asarray(normal, float)
            n = n / np.linalg.norm(n)
        if len(P) == 3:
            P.append(P[2])
        col = np.asarray(color, float)
        if jit:
            col = col + np.random.uniform(-jit, jit, 3)
        if self.tint is not None and not emis:
            col = col * self.tint
        self.V.append(P)
        self.N.append(n)
        self.C.append(col)
        self.B.append(bias)
        self.E.append(emis)
        self.T.append(two)
        self.D.append(FAR_DEFAULT if far is None else far)

    def quad_sub(self, p0, p1, p2, p3, color, sub, **kw):
        p0, p1, p2, p3 = (np.asarray(p, float) for p in (p0, p1, p2, p3))
        nu = max(1, int(math.ceil(np.linalg.norm(p1 - p0) / sub)))
        nv = max(1, int(math.ceil(np.linalg.norm(p3 - p0) / sub)))

        def P(u, v):
            return p0 * (1 - u) * (1 - v) + p1 * u * (1 - v) + p2 * u * v + p3 * (1 - u) * v

        for i in range(nu):
            for j in range(nv):
                u0, u1, v0, v1 = i / nu, (i + 1) / nu, j / nv, (j + 1) / nv
                self.poly([P(u0, v0), P(u1, v0), P(u1, v1), P(u0, v1)], color, **kw)

    def box(self, x0, y0, z0, x1, y1, z1, color, sub=None, skip=(), fc=None, **kw):
        faces = {
            "-x": ([(x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0)], (-1, 0, 0)),
            "+x": ([(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)], (1, 0, 0)),
            "-y": ([(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], (0, -1, 0)),
            "+y": ([(x0, y1, z0), (x0, y1, z1), (x1, y1, z1), (x1, y1, z0)], (0, 1, 0)),
            "-z": ([(x0, y0, z0), (x0, y1, z0), (x1, y1, z0), (x1, y0, z0)], (0, 0, -1)),
            "+z": ([(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], (0, 0, 1)),
        }
        for k, (pts, n) in faces.items():
            if k in skip:
                continue
            col = fc.get(k, color) if fc else color
            if sub:
                self.quad_sub(*pts, col, sub, normal=n, **kw)
            else:
                self.poly(pts, col, normal=n, **kw)

    @staticmethod
    def _basis(ax):
        tmp = np.array([0.0, 1.0, 0.0]) if abs(ax[1]) < 0.9 else np.array([1.0, 0.0, 0.0])
        u = np.cross(ax, tmp)
        u /= np.linalg.norm(u)
        return u, np.cross(ax, u)

    def spike(self, base, axis, r, length, color, sides=6, rot=0.0, cap=False, **kw):
        base = np.asarray(base, float)
        ax = np.asarray(axis, float)
        ax = ax / np.linalg.norm(ax)
        u, v = self._basis(ax)
        tip = base + ax * length
        ring = [base + (u * math.cos(rot + 2 * math.pi * i / sides) + v * math.sin(rot + 2 * math.pi * i / sides)) * r for i in range(sides)]
        ref = base + ax * length * 0.25
        for i in range(sides):
            self.poly([ring[i], ring[(i + 1) % sides], tip], color, ref=ref, **kw)
        if cap:
            for i in range(sides):
                self.poly([base, ring[i], ring[(i + 1) % sides]], color, normal=-ax, **kw)

    def cyl(self, a, axis, r, length, color, sides=8, caps=(False, True), rot=0.0, **kw):
        a = np.asarray(a, float)
        ax = np.asarray(axis, float)
        ax = ax / np.linalg.norm(ax)
        u, v = self._basis(ax)
        b = a + ax * length
        offs = [(u * math.cos(rot + 2 * math.pi * i / sides) + v * math.sin(rot + 2 * math.pi * i / sides)) * r for i in range(sides)]
        ctr = a + ax * length / 2
        for i in range(sides):
            j = (i + 1) % sides
            self.poly([a + offs[i], a + offs[j], b + offs[j], b + offs[i]], color, ref=ctr, **kw)
        if caps[0]:
            for i in range(sides):
                self.poly([a, a + offs[i], a + offs[(i + 1) % sides]], color, normal=-ax, **kw)
        if caps[1]:
            for i in range(sides):
                self.poly([b, b + offs[i], b + offs[(i + 1) % sides]], color, normal=ax, **kw)

    def sphere(self, c, r, color, lat=5, lon=7, half=False, **kw):
        c = np.asarray(c, float)

        def P(i, j):
            th = math.pi * i / lat
            ph = 2 * math.pi * j / lon
            return c + r * np.array([math.sin(th) * math.cos(ph), math.cos(th), math.sin(th) * math.sin(ph)])

        for i in range(lat // 2 if half else lat):
            for j in range(lon):
                self.poly([P(i, j), P(i, j + 1), P(i + 1, j + 1), P(i + 1, j)], color, ref=c, **kw)


class XGeo(Geo):
    """Geo con transformación local (giro sobre Y + traslación) que delega en otro Geo."""

    def __init__(self, base, origin, yaw):
        self.base = base
        self.o = np.asarray(origin, float)
        self.c, self.s = math.cos(yaw), math.sin(yaw)

    def x(self, p):
        p = np.asarray(p, float)
        return np.array([p[0] * self.c + p[2] * self.s + self.o[0], p[1] + self.o[1], -p[0] * self.s + p[2] * self.c + self.o[2]])

    def v(self, n):
        n = np.asarray(n, float)
        return np.array([n[0] * self.c + n[2] * self.s, n[1], -n[0] * self.s + n[2] * self.c])

    def poly(self, pts, color, normal=None, ref=None, **kw):
        self.base.poly([self.x(p) for p in pts], color, normal=None if normal is None else self.v(normal),
                       ref=None if ref is None else self.x(ref), **kw)

    def rect(self, x0, z0, x1, z1):
        pts = [self.x((a, 0, b)) for a in (x0, x1) for b in (z0, z1)]
        xs = [p[0] for p in pts]
        zs = [p[2] for p in pts]
        return (min(xs), min(zs), max(xs), max(zs))


class Mesh:
    __slots__ = ("V", "N", "C", "B", "E", "T", "D")

    def __init__(self, V, N, C, B, E, T, D):
        self.V, self.N, self.C, self.B, self.E, self.T, self.D = V, N, C, B, E, T, D

    @classmethod
    def of(cls, g):
        return cls(np.array(g.V, float).reshape(-1, 4, 3), np.array(g.N, float).reshape(-1, 3),
                   np.array(g.C, float).reshape(-1, 3), np.array(g.B, float), np.array(g.E, bool),
                   np.array(g.T, bool), np.array(g.D, float))

    @classmethod
    def cat(cls, ms):
        ms = [m for m in ms if m is not None and len(m.B)]
        return cls(*(np.concatenate([getattr(m, a) for m in ms]) for a in cls.__slots__))

    def transformed(self, yaw, off):
        c, s = math.cos(yaw), math.sin(yaw)
        # una sola multiplicación de matrices (en el navegador cada operación de numpy cuenta)
        R = np.array([[c, 0.0, -s], [0.0, 1.0, 0.0], [s, 0.0, c]])
        V = self.V @ R
        V += (off[0], off[1], off[2])
        N = self.N @ R
        return Mesh(V, N, self.C, self.B, self.E, self.T, self.D)

    def pitched(self, pitch):
        """Inclina el modelo alrededor del eje X local (positivo = morro arriba)."""
        c, s = math.cos(pitch), math.sin(pitch)
        V = self.V.copy()
        y, z = V[..., 1].copy(), V[..., 2].copy()
        V[..., 1] = y * c + z * s
        V[..., 2] = -y * s + z * c
        N = self.N.copy()
        ny, nz = N[:, 1].copy(), N[:, 2].copy()
        N[:, 1] = ny * c + nz * s
        N[:, 2] = -ny * s + nz * c
        return Mesh(V, N, self.C, self.B, self.E, self.T, self.D)


class SpriteSet:
    def __init__(self):
        self.P, self.R, self.C, self.blink = [], [], [], []

    def add(self, p, r, col, blink=-1.0):
        self.P.append(tuple(p))
        self.R.append(r)
        self.C.append(col)
        self.blink.append(blink)

    def compile(self):
        self.P = np.array(self.P, float).reshape(-1, 3)
        self.R = np.array(self.R, float)
        self.C = np.array(self.C, float).reshape(-1, 3)
        self.blink = np.array(self.blink, float)

    def colors(self, t):
        on = np.sin(t * 2.6 + self.blink) > -0.25
        f = np.where(self.blink < 0, 1.0, np.where(on, 1.0, 0.25))
        return self.C * f[:, None]


class Camera:
    def __init__(self):
        self.pos = np.array([0.0, 1.7, 0.0])
        self.yaw = 0.0
        self.pitch = 0.0

    def look_at(self, target):
        d = np.asarray(target, float) - self.pos
        self.yaw = math.atan2(d[0], d[2])
        self.pitch = math.atan2(d[1], math.hypot(d[0], d[2]))


def clip_near(P):
    out = []
    n = len(P)
    for i in range(n):
        a, b = P[i], P[(i + 1) % n]
        ain, bin_ = a[2] > NEARZ, b[2] > NEARZ
        if ain:
            out.append(a)
        if ain != bin_:
            t = (NEARZ - a[2]) / (b[2] - a[2])
            out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, NEARZ + 1e-4))
    return [(HW + x / z * FOCAL, HH - y / z * FOCAL) for x, y, z in out]


def render(surf, cam, mesh, spr, fog_col, fog0, fog1, sprite_far=80.0, light=1.0):
    """spr = (posiciones (M,3), radios (M,), colores (M,3))"""
    V, N, C, B, E, T, D = mesh.V, mesh.N, mesh.C, mesh.B, mesh.E, mesh.T, mesh.D
    p = cam.pos
    cy, sy = math.cos(cam.yaw), math.sin(cam.yaw)
    cp, sp = math.cos(cam.pitch), math.sin(cam.pitch)
    fogc = np.asarray(fog_col, float)
    if VIEW_K != 1.0 and p[1] < 12:      # a ras de suelo; desde el aire (intro, vuelo) se ve todo
        fog0, fog1, sprite_far = fog0 * VIEW_K, fog1 * VIEW_K, sprite_far * VIEW_K
        D = D * VIEW_K
    cen = V.mean(axis=1)
    tc = p - cen
    dist = np.sqrt((tc * tc).sum(1))
    pre = (dist < D) & ((((tc * N).sum(1)) > 0) | T)
    pi_ = np.nonzero(pre)[0]
    Vp = V[pi_]
    d = Vp - p
    xc = d[..., 0] * cy - d[..., 2] * sy
    z0 = d[..., 0] * sy + d[..., 2] * cy
    yc = d[..., 1] * cp - z0 * sp
    zc = d[..., 1] * sp + z0 * cp
    keep = zc.max(1) > NEARZ
    keep &= ~(xc < -zc * TX).all(1)
    keep &= ~(xc > zc * TX).all(1)
    keep &= ~(yc < -zc * TY).all(1)
    keep &= ~(yc > zc * TY).all(1)
    if Q["minpx"] > 0:                   # calidad baja: fuera los polígonos que apenas ocupan unos píxeles
        Zk = np.maximum(zc, NEARZ)
        px_ = xc / Zk
        py_ = yc / Zk
        area = (px_.max(1) - px_.min(1)) * (py_.max(1) - py_.min(1)) * (FOCAL * FOCAL)
        keep &= (area >= Q["minpx"]) | (zc.min(1) <= NEARZ) | E[pi_]
    loc = np.nonzero(keep)[0]
    idx = pi_[loc]
    nf = len(idx)
    key = np.zeros(0)
    if nf:
        lam = np.clip(N[idx] @ LIGHT, 0, 1)
        e = E[idx]
        ny = np.abs(N[idx][:, 1])
        ao = np.where(ny < 0.6, 0.8 + 0.2 * np.clip(cen[idx][:, 1] / 2.2, 0, 1), 1.0)
        shade = np.where(e, 1.0, (AMB + (1 - AMB) * lam) * light * ao)
        ft = np.clip((dist[idx] - fog0) / (fog1 - fog0), 0, 1)
        ft = np.where(e, ft * 0.35, ft)
        col = C[idx] * shade[:, None] * (1 - ft[:, None]) + fogc * ft[:, None]
        cols = np.clip(col, 0, 255).astype(np.int32).tolist()
        X, Y, Z = xc[loc], yc[loc], zc[loc]
        key = Z.mean(1) + B[idx]
        Zs = np.maximum(Z, NEARZ)
        SX = (HW + X / Zs * FOCAL).tolist()
        SY = (HH - Y / Zs * FOCAL).tolist()
        needclip = (Z.min(1) <= NEARZ).tolist()
    skey = np.zeros(0)
    if spr is not None and len(spr[0]):
        SP, SR, SC = spr
        d = SP - p
        sxc = d[:, 0] * cy - d[:, 2] * sy
        z0 = d[:, 0] * sy + d[:, 2] * cy
        syc = d[:, 1] * cp - z0 * sp
        szc = d[:, 1] * sp + z0 * cp
        sd = np.sqrt((d * d).sum(1))
        ok = (szc > 0.15) & (sd < np.maximum(sprite_far, SR * 300)) & (np.abs(sxc) < szc * TX + SR) & (np.abs(syc) < szc * TY + SR)
        sidx = np.nonzero(ok)[0]
        if len(sidx):
            sz = szc[sidx]
            skey = sz - 0.02
            ft = np.clip((sd[sidx] - fog0) / (fog1 - fog0), 0, 1)[:, None] * 0.4
            scol = np.clip(SC[sidx] * (1 - ft) + fogc * ft, 0, 255).astype(np.int32).tolist()
            spx = (HW + sxc[sidx] / sz * FOCAL).astype(np.int32).tolist()
            spy = (HH - syc[sidx] / sz * FOCAL).astype(np.int32).tolist()
            srad = np.minimum(SR[sidx] * FOCAL / sz, 250).tolist()
    allk = np.concatenate([key, skey])
    order = np.argsort(-allk, kind="stable").tolist()
    dpoly = pygame.draw.polygon
    dcirc = pygame.draw.circle
    for o in order:
        if o < nf:
            if needclip[o]:
                i = loc[o]
                pts = clip_near(list(zip(xc[i].tolist(), yc[i].tolist(), zc[i].tolist())))
                if len(pts) >= 3:
                    dpoly(surf, cols[o], pts)
            else:
                dpoly(surf, cols[o], list(zip(SX[o], SY[o])))
        else:
            k = o - nf
            r = srad[k]
            if r < 1.6:
                surf.fill(scol[k], (spx[k], spy[k], 2, 2))
            else:
                dcirc(surf, scol[k], (spx[k], spy[k]), int(r))
    return nf


def project(cam, p):
    d = np.asarray(p, float) - cam.pos
    cy, sy = math.cos(cam.yaw), math.sin(cam.yaw)
    cp, sp = math.cos(cam.pitch), math.sin(cam.pitch)
    x = d[0] * cy - d[2] * sy
    z0 = d[0] * sy + d[2] * cy
    y = d[1] * cp - z0 * sp
    z = d[1] * sp + z0 * cp
    if z < 0.3:
        return None
    return HW + x / z * FOCAL, HH - y / z * FOCAL, z


# =============================================================================
#  Colores, terreno y vías del tren
# =============================================================================
RED = (170, 30, 34)
WOOD = (150, 100, 62)
WHITE = (236, 238, 245)
SNOW = (228, 235, 250)
GOLD = (240, 195, 60)
SKIN = (245, 200, 165)
LIGHT_COLS = [(255, 40, 40), (40, 230, 70), (60, 120, 255), (255, 210, 40), (255, 80, 220)]
FOG = (32, 42, 78)
FOG_DAY = (196, 212, 234)

WH = 3.6     # altura de las paredes del taller
RH = 6.4     # altura de la cumbrera del taller
RK = (RH - WH) / 6.0
TRACK_C = (0.0, 12.0)
TRACK_R = 48.0
PLAT_R0, PLAT_R1, PLAT_A = 44.4, 46.6, 0.22
BOUND = 75.0
LAKE = (-30.0, 24.0, 8.0)
PLAZA = (0.0, 28.0, 9.0)
FORT = (30.0, 34.0)
PEN_HOLES = [(25, 37), (30, 38.5), (35, 37), (27, 41.5), (33, 41.5), (30, 44)]
STABLE_HOME = (26.0, -2.0)
COPITO_SLOT = (27.6, -1.1)
SLEIGH_PARK = (13.0, -3.0, math.pi)
STOPS = (0.0, math.pi)                       # ángulos de las dos estaciones del tren
STOP_NAMES = ("Estación Polo Norte", "Apeadero del Bosque")
ROOM_X = 300.0           # las casas por dentro se construyen lejos del pueblo
ROOM_KINDS = {"Panadería Sra. Claus": "panaderia", "Casa de los elfos": "elfos", "Sastrería élfica": "sastreria", "Juguetería": "jugueteria"}
# vecinos que viven dentro de cada casa: (clave, nombre, x, z, cara, retrato, colores del elfo, frases)
ROOM_PEOPLE = {
    "panaderia": ("galleta", "Galleta la pastelera", 0.0, -1.7, 0.0, "elfa", ((230, 230, 235), (230, 230, 235), (200, 40, 70), True),
                  ["¡Hola, Elfi! Te doy la bienvenida a la panadería. Todo lo que ves lo ha horneado la Sra. Claus... con mi ayuda, claro.",
                   "Prueba los puestos de la calle: el chocolate de Cacao es el mejor del Polo Norte."]),
    "elfos": ("muerdago", "Alabaster Snowball", -1.9, 0.6, math.pi / 2, "elf", ((120, 40, 40), (40, 110, 60), WHITE, False),
              ["¡Ah, Elfi! Soy Alabaster, el que lleva la lista de los niños buenos. Siéntate junto al fuego, que fuera hace un frío que pela.",
               "Cuando yo era joven, Santa repartía los regalos en un trineo tirado por pingüinos. ¡Fue un desastre!"]),
    "sastreria": ("hilo", "Wunorse Openslae", -1.4, 0.9, math.pi / 2, "elf", ((130, 70, 160), (240, 200, 60), WHITE, False),
                  ["¡Pasa, pasa! Soy Wunorse: yo diseñé el trineo de Santa, pero aquí también cosemos los trajes de Santa y los gorros de todos los elfos.",
                   "Este año el traje de Santa lleva un botón más... ¡por las galletas!"]),
    "jugueteria": ("pipo", "Shinny Upatree", 3.0, 0.4, -math.pi / 2, "elf", ((220, 170, 50), (40, 110, 200), (200, 30, 40), False),
                   ["¡Hola, Elfi! Soy Shinny. Te doy la bienvenida a la Juguetería. Cada juguete de esta tienda está hecho a mano.",
                    "Si ves algo que brilla por el suelo, ¡cógelo! Con tanto lío se nos caen las cosas."]),
}
# puestos de comida de la calle
STALLS = [
    {"key": "chocolate", "name": "Chocolate caliente", "pos": (6.9, 16.8), "yaw": -math.pi / 2, "col": (125, 75, 45),
     "vendor": "Cacao el chocolatero", "colors": ((110, 65, 35), (200, 40, 40), WHITE, False),
     "food": "una taza de chocolate caliente con nata", "yum": "¡Mmm! Chocolate calentito: ¡energía navideña!"},
    {"key": "castanas", "name": "Castañas asadas", "pos": (-6.9, 16.8), "yaw": math.pi / 2, "col": (90, 90, 100),
     "vendor": "Castaña la castañera", "colors": ((180, 90, 40), (60, 60, 70), (240, 200, 60), True),
     "food": "un cucurucho de castañas asadas", "yum": "¡Qué ricas! Castañas recién asadas: ¡energía navideña!"},
    {"key": "churros", "name": "Churros y turrón", "pos": (-6.9, 38.0), "yaw": math.pi / 2, "col": (190, 140, 60),
     "vendor": "Azúcar la churrera", "colors": ((240, 150, 180), (200, 40, 70), WHITE, True),
     "food": "unos churros con azúcar y un trocito de turrón", "yum": "¡Crujientes y dulces! Churros: ¡energía navideña!"},
]
# la lista de Santa: (clave, nombre, modelo, lugar)
#   lugar = ("room", tipo_de_casa, x, z, y) · ("stall", clave_puesto) · ("open", x, z, y, dentro_del_taller)
GIFT_ITEMS = [
    ("osito", "Osito de peluche", ("room", "elfos", 0.0, -1.35, 0.52)),
    ("tren", "Tren de juguete", ("room", "jugueteria", -2.9, -1.6, 0.0)),
    ("muneca", "Muñeca de trapo", ("room", "sastreria", 2.2, -1.9, 0.0)),
    ("pelota", "Pelota de colores", ("stall", "chocolate")),
    ("patines", "Patines de hielo", ("open", -30.0, 27.5, 0.0, False)),
    ("guitarra", "Guitarrita", ("open", 9.0, -44.0, None, False)),
]
REINDEER_HOME = (27.6, -6.7, -math.pi / 2)
# sacos de los elfos junto a las vías (ángulo, radio) para el reparto desde el tren
TRAIN_TARGETS = [(0.9, 52.6), (1.8, 43.4), (2.7, 52.6), (3.6, 43.4), (4.5, 52.6), (5.4, 43.4)]


def track_point(a, r):
    return TRACK_C[0] + math.sin(a) * r, TRACK_C[1] + math.cos(a) * r


def ry(x):
    return RH - RK * abs(x)


def track_polar(x, z):
    dx, dz = x - TRACK_C[0], z - TRACK_C[1]
    return math.hypot(dx, dz), math.atan2(dx, dz)


def ground_h(x, z):
    r, _ = track_polar(x, z)
    k = clamp((r - 57) / 8, 0, 1)
    return k * (0.45 * math.sin(x * 0.21) * math.cos(z * 0.19) + 0.35 * math.sin(x * 0.09 + z * 0.13) + 0.5) + max(0, r - 66) * 0.32


def on_platform(x, z):
    r, th = track_polar(x, z)
    if not (PLAT_R0 < r < PLAT_R1):
        return False
    return any(abs((th - a + math.pi) % (2 * math.pi) - math.pi) < PLAT_A for a in STOPS)


def floor_h(x, z):
    if x > ROOM_X - 50:
        return 0.0
    return 0.45 if on_platform(x, z) else ground_h(x, z)


def on_ice(x, z):
    return math.hypot(x - LAKE[0], z - LAKE[1]) < LAKE[2] - 0.3


def lerp3(a, b, t):
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))


# =============================================================================
#  Modelos 3D (gente, animales, tren, trineo...)
# =============================================================================
def decal(geo, c, n, w, h, color, bias, dz=0.02, off=(0, 0), emis=False, far=45):
    c = np.asarray(c, float)
    n = np.asarray(n, float)
    u = np.array([1.0, 0, 0]) if abs(n[2]) > 0.5 else np.array([0, 0, 1.0])
    up = np.array([0, 1.0, 0])
    cc = c + n * dz + u * off[0] + up * off[1]
    geo.poly([cc - u * w / 2 - up * h / 2, cc + u * w / 2 - up * h / 2, cc + u * w / 2 + up * h / 2, cc - u * w / 2 + up * h / 2],
             color, normal=n, bias=bias, emis=emis, far=far)


def window(geo, c, n, w, h, glass, frame=WHITE, shutters=None, emis=True):
    decal(geo, c, n, w + 0.2, h + 0.2, frame, -0.3, 0.02, far=70)
    decal(geo, c, n, w, h, glass, -0.4, 0.03, emis=emis, far=80)
    decal(geo, c, n, 0.07, h, frame, -0.5, 0.04)
    decal(geo, c, n, w, 0.07, frame, -0.5, 0.04)
    decal(geo, c, n, w + 0.4, 0.12, frame, -0.35, 0.05, off=(0, -(h / 2 + 0.14)))
    if shutters:
        decal(geo, c, n, 0.45, h + 0.2, shutters, -0.3, 0.02, off=(-(w / 2 + 0.36), 0))
        decal(geo, c, n, 0.45, h + 0.2, shutters, -0.3, 0.02, off=(w / 2 + 0.36, 0))


def elf_geo(g, tunic=(40, 150, 60), hat=(30, 130, 50), trim=(210, 35, 40), female=False, cap=False, scarf=None, hair=(235, 195, 90),
            part="all"):
    """part: "all", "body" (sin piernas ni brazos), "leg_l", "leg_r", "arm_l", "arm_r"."""
    dark = tuple(int(c * 0.75) for c in tunic)
    for sx in (-1, 1):
        if part not in ("all", "leg_l" if sx < 0 else "leg_r"):
            continue
        xa, xb = sorted((sx * 0.04, sx * 0.2))
        g.box(xa, 0, -0.08, xb, 0.11, 0.24, (150, 30, 40) if female else (35, 90, 35))
        la, lb = sorted((sx * 0.06, sx * 0.17))
        for k in range(3):
            g.box(la, 0.11 + k * 0.13, -0.05, lb, 0.24 + k * 0.13, 0.06, (210, 30, 30) if k % 2 == 0 else (245, 245, 245), skip=("-y", "+y"))
    for sx in (-1, 1):
        if part not in ("all", "arm_l" if sx < 0 else "arm_r"):
            continue
        a, b = sorted((sx * 0.27, sx * 0.38))
        g.box(a, 0.6, -0.07, b, 0.92, 0.07, tunic)
        g.box(a + 0.005, 0.5, -0.06, b - 0.005, 0.6, 0.06, SKIN)
    if part not in ("all", "body"):
        return
    if female:
        g.box(-0.34, 0.42, -0.24, 0.34, 0.64, 0.24, dark)
    else:
        g.box(-0.31, 0.48, -0.2, 0.31, 0.6, 0.2, dark)
    g.box(-0.27, 0.6, -0.17, 0.27, 0.95, 0.17, tunic, skip=("-y",))
    g.box(-0.28, 0.68, -0.18, 0.28, 0.75, 0.18, (40, 25, 15), skip=("-y", "+y"))
    decal(g, (0, 0.715, 0.18), (0, 0, 1), 0.09, 0.07, GOLD, -0.05, 0.005, far=25)
    g.box(-0.24, 0.93, -0.15, 0.24, 0.99, 0.15, trim)
    g.box(-0.17, 0.99, -0.15, 0.17, 1.3, 0.17, SKIN, skip=("-y",))
    for sx in (-1, 1):
        g.poly([(sx * 0.17, 1.1, 0.0), (sx * 0.17, 1.22, 0.03), (sx * 0.34, 1.29, -0.03)], SKIN, two=True)
        decal(g, (sx * 0.07, 1.17, 0.17), (0, 0, 1), 0.05, 0.06, (25, 20, 20), -0.05, 0.004, far=25)
        decal(g, (sx * 0.11, 1.09, 0.17), (0, 0, 1), 0.05, 0.035, (250, 150, 150), -0.05, 0.004, far=18)
    decal(g, (0, 1.05, 0.17), (0, 0, 1), 0.1, 0.022, (150, 40, 40), -0.05, 0.004, far=18)
    g.box(-0.025, 1.1, 0.17, 0.025, 1.14, 0.2, (235, 160, 130), far=25)
    if female:
        g.box(-0.18, 1.24, -0.17, 0.18, 1.31, 0.12, hair)
        for sx in (-1, 1):
            a, b = sorted((sx * 0.17, sx * 0.24))
            g.box(a, 0.92, -0.08, b, 1.26, 0.02, hair)
            g.sphere((sx * 0.205, 0.9, -0.03), 0.045, trim, lat=2, lon=4)
    if cap:
        g.box(-0.19, 1.28, -0.19, 0.19, 1.43, 0.19, hat)
        g.box(-0.15, 1.28, 0.19, 0.15, 1.31, 0.33, tuple(int(c * 0.7) for c in hat))
        decal(g, (0, 1.37, 0.19), (0, 0, 1), 0.09, 0.07, GOLD, -0.05, 0.005, far=25)
    else:
        g.box(-0.21, 1.28, -0.19, 0.21, 1.34, 0.21, trim)
        g.spike((0, 1.33, 0), (0.12, 1, 0), 0.19, 0.45, hat, sides=6)
        g.sphere((0.054, 1.78, 0), 0.05, WHITE, lat=2, lon=4)
    if scarf:
        g.box(-0.25, 0.9, -0.17, 0.25, 1.0, 0.19, scarf)
        g.box(0.08, 0.6, 0.17, 0.18, 0.92, 0.22, scarf)


def santa_geo(g):
    red, black = (200, 25, 35), (25, 25, 28)
    for sx in (-1, 1):
        a, b = sorted((sx * 0.06, sx * 0.3))
        g.box(a, 0, -0.12, b, 0.26, 0.22, black)
        a, b = sorted((sx * 0.07, sx * 0.28))
        g.box(a, 0.26, -0.1, b, 0.62, 0.12, red, skip=("-y",))
    g.box(-0.44, 0.58, -0.32, 0.44, 0.68, 0.34, WHITE)
    g.box(-0.42, 0.68, -0.3, 0.42, 1.3, 0.3, red)
    g.box(-0.36, 0.72, 0.3, 0.36, 1.12, 0.42, red, skip=("-z",))
    g.box(-0.43, 0.86, -0.31, 0.43, 0.96, 0.43, black, skip=("-y", "+y"))
    decal(g, (0, 0.91, 0.43), (0, 0, 1), 0.16, 0.12, GOLD, -0.05, 0.005, far=30)
    decal(g, (0, 1.04, 0.42), (0, 0, 1), 0.1, 0.16, WHITE, -0.05, 0.005, far=30)
    for sx in (-1, 1):
        a, b = sorted((sx * 0.42, sx * 0.56))
        g.box(a, 0.74, -0.1, b, 1.26, 0.1, red)
        g.box(a - 0.01, 0.68, -0.11, b + 0.01, 0.76, 0.11, WHITE)
        g.box(a + 0.01, 0.58, -0.08, b - 0.01, 0.68, 0.08, black)
    g.box(-0.45, 1.24, -0.3, 0.45, 1.32, 0.32, WHITE)
    g.box(-0.18, 1.3, -0.16, 0.18, 1.62, 0.18, SKIN, skip=("-y",))
    g.box(-0.2, 1.1, 0.12, 0.2, 1.42, 0.27, WHITE)
    g.spike((0, 1.12, 0.2), (0, -1, 0.25), 0.19, 0.25, WHITE, sides=6)
    decal(g, (0, 1.43, 0.18), (0, 0, 1), 0.26, 0.06, WHITE, -0.06, 0.005, far=25)
    for sx in (-1, 1):
        decal(g, (sx * 0.075, 1.5, 0.18), (0, 0, 1), 0.05, 0.05, (25, 20, 20), -0.05, 0.004, far=25)
    g.sphere((0, 1.46, 0.2), 0.04, (240, 150, 140), lat=2, lon=4)
    g.box(-0.21, 1.58, -0.19, 0.21, 1.68, 0.21, WHITE)
    g.spike((0, 1.66, 0), (0.35, 1, -0.25), 0.19, 0.55, red, sides=6)
    g.sphere((0.177, 2.165, -0.126), 0.07, WHITE, lat=2, lon=4)


def claus_geo(g):
    red = (190, 30, 45)
    for sx in (-1, 1):
        a, b = sorted((sx * 0.05, sx * 0.2))
        g.box(a, 0, -0.08, b, 0.09, 0.2, (30, 25, 25))
    g.box(-0.33, 0.08, -0.26, 0.33, 0.6, 0.26, red, skip=("-y",))
    g.box(-0.26, 0.6, -0.19, 0.26, 1.15, 0.19, red)
    decal(g, (0, 0.36, 0.26), (0, 0, 1), 0.42, 0.48, WHITE, -0.05, 0.005, far=35)
    decal(g, (0, 0.86, 0.19), (0, 0, 1), 0.3, 0.4, WHITE, -0.05, 0.005, far=35)
    g.box(-0.24, 1.12, -0.16, 0.24, 1.18, 0.16, WHITE)
    for sx in (-1, 1):
        a, b = sorted((sx * 0.26, sx * 0.36))
        g.box(a, 0.68, -0.07, b, 1.12, 0.07, red)
        g.box(a, 0.62, -0.075, b, 0.7, 0.075, WHITE)
        g.box(a + 0.01, 0.54, -0.05, b - 0.01, 0.62, 0.05, SKIN)
    g.box(-0.16, 1.17, -0.15, 0.16, 1.47, 0.16, SKIN, skip=("-y",))
    g.box(-0.175, 1.4, -0.175, 0.175, 1.52, 0.15, (240, 240, 245))
    g.box(-0.17, 1.2, -0.18, 0.17, 1.45, -0.12, (240, 240, 245))
    g.sphere((0, 1.57, -0.08), 0.1, (240, 240, 245), lat=3, lon=6)
    for sx in (-1, 1):
        decal(g, (sx * 0.065, 1.33, 0.16), (0, 0, 1), 0.08, 0.07, GOLD, -0.05, 0.004, far=20)
        decal(g, (sx * 0.065, 1.33, 0.16), (0, 0, 1), 0.04, 0.04, (25, 20, 20), -0.06, 0.006, far=20)
        decal(g, (sx * 0.1, 1.24, 0.16), (0, 0, 1), 0.05, 0.035, (250, 150, 150), -0.05, 0.004, far=18)
    decal(g, (0, 1.21, 0.16), (0, 0, 1), 0.09, 0.02, (160, 40, 50), -0.05, 0.004, far=18)


def reindeer_geo(g, col=(125, 80, 48), scarf=None, red_nose=False):
    legc = tuple(int(c * 0.8) for c in col)
    g.box(-0.3, 0.9, -0.7, 0.3, 1.45, 0.7, col)
    for lx in (-0.2, 0.2):
        for lz in (-0.55, 0.55):
            g.box(lx - 0.06, 0, lz - 0.06, lx + 0.06, 0.92, lz + 0.06, legc, skip=("-y", "+y"))
    g.box(-0.12, 1.3, 0.55, 0.12, 1.95, 0.8, col)
    g.box(-0.16, 1.85, 0.6, 0.16, 2.15, 1.15, col)
    if red_nose:
        g.sphere((0, 1.96, 1.2), 0.1, (255, 40, 30), lat=3, lon=6, emis=True)
    else:
        g.box(-0.06, 1.9, 1.15, 0.06, 2.0, 1.2, (30, 25, 25))
    ant = (210, 180, 130)
    for sx in (-1, 1):
        a, b = sorted((sx * 0.05, sx * 0.1))
        g.box(a, 2.15, 0.65, b, 2.6, 0.7, ant)
        a, b = sorted((sx * 0.08, sx * 0.35))
        g.box(a, 2.45, 0.62, b, 2.5, 0.67, ant)
        a, b = sorted((sx * 0.28, sx * 0.33))
        g.box(a, 2.5, 0.62, b, 2.75, 0.67, ant)
        decal(g, (sx * 0.16, 2.05, 1.0), (sx, 0, 0), 0.06, 0.06, (20, 20, 20), -0.05, far=25)
    g.box(-0.08, 1.3, -0.78, 0.08, 1.45, -0.7, WHITE)
    if scarf:
        g.box(-0.16, 1.55, 0.5, 0.16, 1.7, 0.86, scarf)
        g.sphere((0, 1.48, 0.86), 0.07, GOLD, lat=2, lon=4)


def penguin_geo(g):
    blk = (25, 30, 45)
    g.box(-0.3, 0.1, -0.25, 0.3, 0.9, 0.25, blk)
    decal(g, (0, 0.47, 0.25), (0, 0, 1), 0.42, 0.66, WHITE, -0.05, 0.005)
    g.box(-0.24, 0.9, -0.21, 0.24, 1.25, 0.21, blk)
    decal(g, (0, 1.05, 0.21), (0, 0, 1), 0.34, 0.24, WHITE, -0.05, 0.005)
    for sx in (-1, 1):
        decal(g, (sx * 0.08, 1.1, 0.21), (0, 0, 1), 0.06, 0.07, (15, 15, 15), -0.08, 0.008)
        a, b = sorted((sx * 0.3, sx * 0.38))
        g.box(a, 0.35, -0.12, b, 0.8, 0.12, blk)
        a, b = sorted((sx * 0.05, sx * 0.22))
        g.box(a, 0, -0.05, b, 0.1, 0.3, (250, 150, 30))
    g.spike((0, 1.02, 0.21), (0, 0, 1), 0.06, 0.18, (250, 150, 30), sides=4)
    g.spike((0, 1.24, 0), (0, 1, 0), 0.22, 0.38, (40, 110, 220), sides=6)
    g.sphere((0, 1.64, 0), 0.05, WHITE, lat=2, lon=4)


def gift_geo(g, col, rib=GOLD):
    g.box(-0.25, 0, -0.25, 0.25, 0.42, 0.25, col)
    g.box(-0.06, 0, -0.26, 0.06, 0.43, 0.26, rib, skip=("-y",), bias=-0.03)
    g.box(-0.26, 0, -0.06, 0.26, 0.43, 0.06, rib, skip=("-y",), bias=-0.03)
    for sx in (-1, 1):
        g.spike((0, 0.43, 0), (sx, 0.8, 0), 0.06, 0.18, rib, sides=4)


def big_gift_geo(g, col, rib=GOLD, s=1.0, h=1.0):
    a, hh = 0.32 * s, 0.5 * s * h
    g.box(-a, 0, -a, a, hh, a, col)
    g.box(-a * 0.24, 0, -a - 0.01, a * 0.24, hh + 0.01, a + 0.01, rib, skip=("-y",), bias=-0.03)
    g.box(-a - 0.01, 0, -a * 0.24, a + 0.01, hh + 0.01, a * 0.24, rib, skip=("-y",), bias=-0.03)
    for sx in (-1, 1):
        g.spike((0, hh + 0.01, 0), (sx, 0.8, 0), 0.07 * s, 0.22 * s, rib, sides=4)


def toy_geo(g, kind):
    if kind == "osito":
        br = (165, 108, 62)
        g.sphere((0, 0.27, 0), 0.24, br, lat=4, lon=7)
        g.sphere((0, 0.62, 0.02), 0.17, br, lat=4, lon=7)
        for sx in (-1, 1):
            g.sphere((sx * 0.13, 0.77, 0), 0.06, br, lat=3, lon=5)
            g.sphere((sx * 0.17, 0.08, 0.13), 0.09, br, lat=3, lon=5)
            g.sphere((sx * 0.25, 0.36, 0.06), 0.08, br, lat=3, lon=5)
            g.sphere((sx * 0.06, 0.67, 0.16), 0.022, (20, 15, 15), lat=2, lon=4)
        g.sphere((0, 0.57, 0.16), 0.065, (225, 185, 140), lat=3, lon=5)
        g.box(-0.11, 0.44, 0.1, 0.11, 0.49, 0.19, (210, 30, 45))
    elif kind == "tren":
        g.box(-0.13, 0.07, -0.05, 0.13, 0.3, 0.32, (200, 30, 40))
        g.box(-0.14, 0.07, -0.3, 0.14, 0.45, -0.05, (200, 30, 40))
        g.box(-0.15, 0.45, -0.33, 0.15, 0.5, -0.02, (30, 30, 35))
        g.cyl((0, 0.3, 0.22), (0, 1, 0), 0.05, 0.16, (30, 30, 35), sides=6)
        g.box(-0.12, 0.07, -0.75, 0.12, 0.3, -0.38, (50, 110, 220))
        g.box(-0.09, 0.3, -0.7, 0.09, 0.42, -0.45, GOLD)
        for zz in (0.2, -0.15, -0.5, -0.65):
            for sx in (-1, 1):
                g.cyl((sx * 0.13, 0.07, zz), (sx, 0, 0), 0.07, 0.04, (25, 25, 25), sides=6)
    elif kind == "muneca":
        g.spike((0, 0, 0), (0, 1, 0), 0.22, 0.52, (230, 90, 150), sides=7, cap=True)
        g.box(-0.2, 0.0, -0.2, 0.2, 0.05, 0.2, WHITE)
        g.sphere((0, 0.58, 0), 0.12, SKIN, lat=4, lon=6)
        g.box(-0.13, 0.6, -0.13, 0.13, 0.72, 0.06, (240, 200, 80))
        for sx in (-1, 1):
            g.box(sx * 0.12 - 0.03, 0.25, -0.03, sx * 0.12 + 0.03, 0.42, 0.03, SKIN)
            g.sphere((sx * 0.04, 0.6, 0.11), 0.018, (20, 20, 40), lat=2, lon=4)
    elif kind == "pelota":
        g.sphere((0, 0.25, 0), 0.25, (220, 40, 50), lat=5, lon=8)
        g.cyl((0, 0.2, 0), (0, 1, 0), 0.258, 0.1, WHITE, sides=8, caps=(False, False))
        g.cyl((0, 0.32, 0), (0, 1, 0), 0.235, 0.06, (60, 120, 230), sides=8, caps=(False, False))
    elif kind == "patines":
        for sx in (-0.16, 0.16):
            g.box(sx - 0.07, 0.07, -0.16, sx + 0.07, 0.36, 0.06, WHITE)
            g.box(sx - 0.07, 0.07, 0.06, sx + 0.07, 0.17, 0.2, WHITE)
            g.box(sx - 0.075, 0.28, -0.17, sx + 0.075, 0.33, 0.07, (210, 30, 45))
            g.box(sx - 0.015, 0.0, -0.22, sx + 0.015, 0.07, 0.24, (190, 195, 210))
    elif kind == "guitarra":
        wood = (200, 125, 55)
        g.box(-0.24, 0.0, -0.07, 0.24, 0.36, 0.07, wood)
        g.box(-0.18, 0.36, -0.07, 0.18, 0.62, 0.07, wood)
        decal(g, (0, 0.42, 0.07), (0, 0, 1), 0.14, 0.14, (40, 25, 15), -0.05, 0.005)
        g.box(-0.04, 0.62, -0.03, 0.04, 1.08, 0.03, (90, 55, 30))
        g.box(-0.06, 1.08, -0.035, 0.06, 1.22, 0.035, (60, 35, 20))
        g.box(-0.1, 0.12, 0.07, 0.1, 0.15, 0.09, (60, 35, 20))
    elif kind == "libro":
        g.box(-0.24, 0.0, -0.17, 0.24, 0.13, 0.17, (30, 80, 170))
        g.box(-0.22, 0.015, -0.155, 0.245, 0.115, 0.155, (245, 240, 225), bias=-0.01)
        decal(g, (0, 0.13, 0), (0, 1, 0), 0.14, 0.14, GOLD, -0.05, 0.004)
        g.box(-0.2, 0.13, -0.14, 0.2, 0.24, 0.14, (200, 40, 50))
        g.box(-0.185, 0.14, -0.13, 0.205, 0.23, 0.13, (245, 240, 225), bias=-0.01)
    elif kind == "cajamusica":
        g.box(-0.22, 0.0, -0.16, 0.22, 0.24, 0.16, (150, 90, 50))
        g.box(-0.23, 0.2, -0.17, 0.23, 0.24, 0.17, GOLD)
        g.poly([(-0.22, 0.24, -0.16), (0.22, 0.24, -0.16), (0.22, 0.52, -0.2), (-0.22, 0.52, -0.2)], (150, 90, 50), two=True)
        g.cyl((0, 0.24, 0.02), (0, 1, 0), 0.02, 0.14, (240, 170, 200), sides=5)
        g.spike((0, 0.33, 0.02), (0, -1, 0), 0.09, 0.08, (240, 150, 190), sides=6, cap=True)
        g.sphere((0, 0.42, 0.02), 0.035, SKIN, lat=2, lon=4)
    elif kind == "cometa":
        g.box(-0.02, 0.0, -0.02, 0.02, 0.55, 0.02, (110, 75, 40))
        g.poly([(0, 1.25, 0), (0.33, 0.85, 0), (0, 0.4, 0), (-0.33, 0.85, 0)], (240, 190, 40), two=True)
        g.poly([(0, 1.25, 0.01), (0.33, 0.85, 0.01), (0, 0.85, 0.01)], (210, 40, 50), two=True, bias=-0.02)
        g.poly([(0, 0.4, 0.01), (-0.33, 0.85, 0.01), (0, 0.85, 0.01)], (210, 40, 50), two=True, bias=-0.02)
        for k in range(3):
            g.poly([(-0.05, 0.36 - k * 0.12, 0.02), (0.05, 0.36 - k * 0.12, 0.02), (0, 0.3 - k * 0.12, 0.02)], (60, 120, 230), two=True)
    elif kind == "tambor":
        g.cyl((0, 0.0, 0), (0, 1, 0), 0.25, 0.32, (200, 30, 40), sides=10, caps=(False, True))
        g.cyl((0, 0.0, 0), (0, 1, 0), 0.265, 0.05, WHITE, sides=10, caps=(False, False))
        g.cyl((0, 0.27, 0), (0, 1, 0), 0.265, 0.05, WHITE, sides=10, caps=(False, False))
        g.box(-0.3, 0.34, -0.02, 0.3, 0.37, 0.02, (120, 80, 45))
        g.box(-0.02, 0.37, -0.3, 0.02, 0.4, 0.3, (120, 80, 45))


def sack_geo(g, full=False):
    brown = (150, 105, 60)
    g.box(-0.45, 0, -0.45, 0.45, 0.75, 0.45, brown, skip=("+y",), jit=8)
    g.box(-0.45, 0.7, -0.45, 0.45, 0.72, 0.45, (60, 40, 25), skip=("-y",), bias=0.05)
    for z in (-0.47, 0.47):
        g.box(-0.47, 0.62, z - 0.02, 0.47, 0.75, z + 0.02, GOLD)
    if full:
        for (gx, gz, gc) in ((-0.18, -0.1, (200, 30, 40)), (0.2, 0.12, (50, 110, 220)), (0.0, -0.2, (40, 150, 70))):
            g.box(gx - 0.17, 0.7, gz - 0.17, gx + 0.17, 1.05, gz + 0.17, gc)


def sleigh_geo(g, santa=False):
    for rx in (-0.75, 0.75):
        g.box(rx - 0.06, 0.0, -1.7, rx + 0.06, 0.1, 1.7, GOLD)
        g.box(rx - 0.06, 0.1, 1.6, rx + 0.06, 0.6, 1.72, GOLD)
        for zz in (-1.0, 0.8):
            g.box(rx - 0.04, 0.1, zz - 0.04, rx + 0.04, 0.35, zz + 0.04, GOLD)
    g.box(-0.9, 0.35, -1.3, 0.9, 1.0, 1.25, (190, 28, 36), sub=1.0)
    g.box(-0.9, 1.0, -1.3, 0.9, 1.7, -0.65, (190, 28, 36))
    g.box(-0.8, 1.0, -0.65, 0.8, 1.12, 0.4, (120, 20, 30))
    decal(g, (-0.9, 0.8, 0), (-1, 0, 0), 2.3, 0.08, GOLD, -0.1)
    decal(g, (0.9, 0.8, 0), (1, 0, 0), 2.3, 0.08, GOLD, -0.1)
    g.box(-0.5, 1.0, 0.45, 0.5, 1.75, 1.15, (150, 30, 30))
    for (gx, gz, gc) in ((-0.3, 0.7, (40, 150, 70)), (0.25, 0.9, (50, 110, 220)), (0.0, 0.6, GOLD)):
        g.box(gx - 0.2, 1.75, gz - 0.2, gx + 0.2, 2.1, gz + 0.2, gc)
    if santa:
        g.box(-0.4, 1.1, -0.95, 0.4, 1.8, -0.35, (200, 25, 35))
        g.box(-0.42, 1.25, -0.96, 0.42, 1.33, -0.34, (25, 25, 28))
        g.box(-0.17, 1.8, -0.82, 0.17, 2.12, -0.48, SKIN)
        g.box(-0.19, 1.62, -0.55, 0.19, 1.95, -0.42, WHITE)
        g.box(-0.2, 2.08, -0.85, 0.2, 2.16, -0.45, WHITE)
        g.spike((0, 2.15, -0.65), (0, 1, -0.5), 0.18, 0.5, (200, 25, 35), sides=6)


def train_wheels(g, zs, col=(190, 30, 35), r=0.42):
    for z in zs:
        for sx in (-1, 1):
            g.cyl((sx * 0.86, r, z), (sx, 0, 0), r, 0.12, col, sides=6, caps=(False, True), far=60)


def loco_geo(g):
    blk = (35, 35, 40)
    g.box(-0.85, 0.35, -2.7, 0.85, 0.72, 2.7, blk)
    g.cyl((0, 1.45, -1.0), (0, 0, 1), 0.75, 3.6, blk, sides=8, caps=(False, True), rot=math.pi / 8)
    for z in (-0.2, 1.3):
        g.cyl((0, 1.45, z), (0, 0, 1), 0.78, 0.14, GOLD, sides=8, caps=(False, False), rot=math.pi / 8)
    g.cyl((0, 2.05, 2.0), (0, 1, 0), 0.22, 0.85, blk, sides=6, caps=(False, False))
    g.spike((0, 3.15, 2.0), (0, -1, 0), 0.38, 0.3, blk, sides=6)
    g.sphere((0, 2.15, 0.6), 0.28, GOLD, lat=4, lon=6, half=True)
    g.box(-0.95, 0.72, -2.7, 0.95, 2.6, -0.95, (180, 30, 35))
    g.box(-1.08, 2.6, -2.95, 1.08, 2.76, -0.75, blk)
    for sx in (-1, 1):
        decal(g, (sx * 0.95, 1.9, -1.8), (sx, 0, 0), 0.9, 0.7, (255, 210, 120), -0.3, emis=True, far=70)
    decal(g, (0, 1.9, -0.95), (0, 0, 1), 1.3, 0.5, (255, 210, 120), -0.3, emis=True)
    g.box(-0.18, 1.3, 2.6, 0.18, 1.6, 2.75, GOLD, emis=True)
    g.poly([(-0.85, 0.1, 2.7), (0.85, 0.1, 2.7), (0, 0.1, 3.4)], (180, 30, 35), two=True)
    g.poly([(-0.85, 0.7, 2.7), (-0.85, 0.1, 2.7), (0, 0.1, 3.4)], (190, 35, 40), ref=(0, 0.4, 2.5))
    g.poly([(0.85, 0.7, 2.7), (0.85, 0.1, 2.7), (0, 0.1, 3.4)], (190, 35, 40), ref=(0, 0.4, 2.5))
    train_wheels(g, (-1.8, 0.0, 1.8), r=0.48)


def tender_geo(g):
    g.box(-0.85, 0.35, -1.6, 0.85, 1.5, 1.6, (35, 35, 40))
    g.box(-0.75, 1.5, -1.4, 0.75, 1.75, 1.4, (18, 18, 20))
    for sx in (-1, 1):
        decal(g, (sx * 0.85, 1.0, 0), (sx, 0, 0), 3.0, 0.1, GOLD, -0.1)
    train_wheels(g, (-1.0, 1.0))


def wagon_geo(g, col, gifts):
    g.box(-0.85, 0.35, -2.2, 0.85, 0.75, 2.2, col)
    for sx in (-1, 1):
        a, b = sorted((sx * 0.85, sx * 0.75))
        g.box(a, 0.75, -2.2, b, 1.15, 2.2, tuple(int(c * 0.8) for c in col))
    rng = random.Random(len(gifts) * 7 + col[0])
    for k, gc in enumerate(gifts):
        gx = -0.4 + (k % 2) * 0.8
        gz = -1.5 + (k // 2) * 1.0
        s = rng.uniform(0.28, 0.4)
        g.box(gx - s, 0.75, gz - s, gx + s, 0.75 + s * 1.6, gz + s, gc)
        g.box(gx - 0.06, 0.75, gz - s - 0.01, gx + 0.06, 0.76 + s * 1.6, gz + s + 0.01, GOLD, skip=("-y",), bias=-0.03)
    train_wheels(g, (-1.4, 1.4))


def passenger_geo(g):
    red = (170, 30, 40)
    g.box(-0.9, 0.35, -2.4, 0.9, 0.75, 2.4, red)
    for sx in (-1, 1):
        a, b = sorted((sx * 0.9, sx * 0.8))
        g.box(a, 0.75, -2.4, b, 1.3, 2.4, (40, 120, 60))
    for zz in (-2.4, 2.3):
        g.box(-0.9, 0.75, zz, 0.9, 1.3, zz + 0.1, (40, 120, 60))
    for sx in (-0.85, 0.85):
        for zz in (-2.35, 2.35):
            g.box(sx - 0.05, 1.3, zz - 0.05, sx + 0.05, 2.5, zz + 0.05, GOLD)
    g.box(-1.0, 2.5, -2.5, 1.0, 2.62, 2.5, (150, 25, 30), sub=1.5)
    g.box(-1.0, 2.62, -2.5, 1.0, 2.72, 2.5, SNOW)
    for zz in (-1.4, 1.4):
        g.box(-0.7, 0.75, zz - 0.25, 0.7, 1.05, zz + 0.25, (110, 70, 40))
        g.box(-0.7, 1.05, zz - 0.3, 0.7, 1.4, zz - 0.22, (110, 70, 40))
    train_wheels(g, (-1.6, 1.6))


def caboose_geo(g):
    g.box(-0.85, 0.35, -1.8, 0.85, 0.72, 1.8, (35, 35, 40))
    g.box(-0.85, 0.72, -1.6, 0.85, 2.2, 1.6, (190, 30, 35))
    g.box(-1.0, 2.2, -1.8, 1.0, 2.35, 1.8, (40, 40, 45))
    g.box(-0.4, 2.35, -0.6, 0.4, 2.85, 0.6, (190, 30, 35))
    g.box(-0.5, 2.85, -0.7, 0.5, 2.95, 0.7, (40, 40, 45))
    for sx in (-1, 1):
        for zz in (-0.8, 0.8):
            decal(g, (sx * 0.85, 1.6, zz), (sx, 0, 0), 0.5, 0.5, (255, 210, 120), -0.3, emis=True, far=70)
    train_wheels(g, (-1.1, 1.1))


def build_door():
    g = Geo()
    g.box(0.02, 0, -0.06, 1.78, 2.58, 0.06, (25, 105, 45))
    for zz, n in ((0.06, (0, 0, 1)), (-0.06, (0, 0, -1))):
        for (cx, cy) in ((0.5, 0.8), (1.3, 0.8), (0.5, 1.85), (1.3, 1.85)):
            decal(g, (cx, cy, zz), n, 0.55, 0.8 if cy < 1 else 0.9, (20, 85, 38), -0.05, 0.005)
    g.box(1.55, 1.2, 0.06, 1.65, 1.3, 0.12, GOLD)
    g.box(1.55, 1.2, -0.12, 1.65, 1.3, -0.06, GOLD)
    return Mesh.of(g)


def shadow_geo(g, rx, rz, col=(150, 160, 188)):
    pts = [(math.sin(k / 10 * 2 * math.pi) * rx, 0.03, math.cos(k / 10 * 2 * math.pi) * rz) for k in range(10)]
    for k in range(10):
        g.poly([(0, 0.03, 0), pts[k], pts[(k + 1) % 10]], col, normal=(0, 1, 0), bias=990, far=40)


_BLOOM = {"n": 0, "img": None}


def bloom(surf, day):
    """Resplandor suave alrededor de luces y ventanas (se recalcula cada 2 fotogramas)."""
    _BLOOM["n"] += 1
    if _BLOOM["img"] is None or _BLOOM["n"] % 2 == 0:
        sm = pygame.transform.smoothscale(pygame.transform.scale(surf, (W // 4, H // 4)), (W // 8, H // 8))
        th = int(lerp(115, 228, day))
        sm.fill((th, th, th), special_flags=pygame.BLEND_SUB)
        sm = pygame.transform.smoothscale(pygame.transform.smoothscale(sm, (W // 18, H // 18)), (W // 8, H // 8))
        k = int(lerp(210, 70, day))
        sm.fill((k, k, k), special_flags=pygame.BLEND_MULT)
        _BLOOM["img"] = pygame.transform.scale(pygame.transform.smoothscale(sm, (W // 2, H // 2)), (W, H))
    surf.blit(_BLOOM["img"], (0, 0), special_flags=pygame.BLEND_ADD)


def mesh_from(fn, *a, **kw):
    g = Geo()
    fn(g, *a, **kw)
    return Mesh.of(g)


def pine(geo, spr, x, z, s, lights=0, y=None, rng=None, skirt=True, far=95):
    rng = rng or random
    y = ground_h(x, z) - 0.15 if y is None else y
    geo.box(x - 0.17 * s, y, z - 0.17 * s, x + 0.17 * s, y + 0.8 * s, z + 0.17 * s, (95, 60, 32), skip=("-y",), far=60)
    tiers = [(0.6, 1.9, 2.1), (1.55, 1.45, 1.8), (2.45, 1.0, 1.5)]
    g = (rng.randint(18, 35), rng.randint(95, 125), rng.randint(50, 70))
    for i, (by, r, h) in enumerate(tiers):
        rot = rng.uniform(0, 6.28)
        geo.spike((x, y + by * s, z), (0, 1, 0), r * s, h * s, g, sides=6, rot=rot, jit=10, far=far)
        if i >= 1:
            geo.spike((x, y + (by + h * 0.6) * s, z), (0, 1, 0), r * s * 0.42, h * s * 0.4, SNOW, sides=6, rot=rot, bias=-0.05, far=far)
        if skirt:
            geo.spike((x, y + by * s - 0.001, z), (0, -1, 0), r * s, 0.25 * s, SNOW, sides=6, rot=rot, far=40)
    for i in range(lights):
        tier = tiers[i % 3]
        hh = rng.uniform(0.05, 0.8)
        rr = tier[1] * (1 - hh) * s * 1.04
        a = rng.uniform(0, 6.28)
        spr.add((x + math.cos(a) * rr, y + (tier[0] + tier[2] * hh) * s, z + math.sin(a) * rr), 0.07 * s,
                LIGHT_COLS[i % 5], blink=rng.uniform(0, 6.28))
    if lights:
        spr.add((x, y + (tiers[-1][0] + tiers[-1][2]) * s + 0.1, z), 0.22 * s, (255, 220, 70))


def fire_mesh(t):
    g = Geo()
    for k in range(7):
        x = -0.7 + k * 0.23
        hgt = 0.45 + 0.3 * abs(math.sin(t * 7 + k * 1.9)) + 0.15 * math.sin(t * 13 + k)
        c = (255, int(120 + 100 * abs(math.sin(t * 5 + k))), 30)
        g.poly([(x - 0.16, 0.3, -4.86), (x + 0.16, 0.3, -4.86), (x + 0.03 * math.sin(t * 9 + k), 0.3 + hgt, -4.86)], c, normal=(0, 0, 1), bias=-0.7, emis=True)
        g.poly([(x - 0.08, 0.3, -4.85), (x + 0.08, 0.3, -4.85), (x, 0.3 + hgt * 0.55, -4.85)], (255, 240, 150), normal=(0, 0, 1), bias=-0.8, emis=True)
    return Mesh.of(g)


# =============================================================================
#  El pueblo
# =============================================================================
ELF_POS = (0.0, 2.6)
WALK3 = [(-20, 0), (-20, 34), (-36, 37), (-39, 10), (-22, -4)]


class World:
    def __init__(self):
        np.random.seed(3)
        rng = random.Random(11)
        self.rng = rng
        G = {k: Geo() for k in ("house", "ground", "out", "roof")}
        G["in"] = Geo(tint=(1.08, 0.95, 0.80))
        G["rooms"] = Geo(tint=(1.06, 0.97, 0.86))
        self.G = G
        self.out_spr = SpriteSet()
        self.in_spr = SpriteSet()
        self.room_spr = SpriteSet()
        self.glows_out, self.glows_in, self.glows_room = [], [], []
        self.rooms = []
        self.room_items = {}
        self.col = []
        self.low_col = []
        self.labels = []
        self.map_rects = []
        self.smoke_srcs = []
        self.reserved = []       # (x, z, radio) zonas sin árboles
        self.doors = []          # (nombre, x, z, se_puede_entrar)
        for i in range(len(WALK3)):
            a, b = WALK3[i], WALK3[(i + 1) % len(WALK3)]
            for k in range(8):
                self.reserved.append((lerp(a[0], b[0], k / 8), lerp(a[1], b[1], k / 8), 1.5))
        for (_, _, plc) in GIFT_ITEMS:
            if plc[0] == "open":
                self.reserved.append((plc[1], plc[2], 2.5))
        for (a, r) in TRAIN_TARGETS:
            self.reserved.append(track_point(a, r) + (3.0,))
        self._workshop()
        self._ground()
        self._village()
        self._trees()
        for s_ in (self.out_spr, self.in_spr, self.room_spr):
            s_.compile()
        M = {k: Mesh.of(g) for k, g in G.items()}
        self.mesh_rooms = M.pop("rooms")
        self.mesh_out = Mesh.cat([M["house"], M["ground"], M["out"], M["roof"]])
        self.mesh_out_near = Mesh.cat([M["house"], M["ground"], M["out"], M["roof"], M["in"]])
        self.mesh_in = Mesh.cat([M["house"], M["ground"], M["in"]])
        self.nfaces = len(self.mesh_out_near.B)
        self.door = build_door()
        low = set(self.low_col)
        self.ball_col = [c + ((1.05,) if c in low else (3.4,)) for c in self.col]

    # ------------------------------------------------------------------ taller
    def _workshop(self):
        G, rng = self.G, self.rng
        Hh, Rf, In = G["house"], G["roof"], G["in"]
        Hh.box(-6, 0, 5.7, -0.9, WH, 6.0, RED, sub=2.0, skip=("-y", "+y"), fc={"-z": WOOD})
        Hh.box(0.9, 0, 5.7, 6, WH, 6.0, RED, sub=2.0, skip=("-y", "+y"), fc={"-z": WOOD})
        Hh.box(-0.9, 2.6, 5.7, 0.9, WH, 6.0, RED, sub=2.0, skip=("+y",), fc={"-z": WOOD, "-y": WOOD})
        Hh.box(-6, 0, -6, 6, WH, -5.7, RED, sub=2.0, skip=("-y", "+y"), fc={"+z": WOOD})
        Hh.box(-6, 0, -5.7, -5.7, WH, 5.7, RED, sub=2.0, skip=("-y", "+y", "-z", "+z"), fc={"+x": WOOD})
        Hh.box(5.7, 0, -5.7, 6, WH, 5.7, RED, sub=2.0, skip=("-y", "+y", "-z", "+z"), fc={"-x": WOOD})
        self.col += [(-6, 5.7, -0.9, 6), (0.9, 5.7, 6, 6), (-6, -6, 6, -5.7), (-6, -5.7, -5.7, 5.7), (5.7, -5.7, 6, 5.7)]
        self.map_rects.append((-6, -6, 6, 6, (180, 40, 45)))
        self.reserved.append((0, 0, 12))
        for (cx, cz) in ((-6, 6), (6, 6), (-6, -6), (6, -6)):
            Rf.box(cx - 0.13, 0, cz - 0.13, cx + 0.13, WH, cz + 0.13, WHITE, skip=("-y",))
        for (z, n) in ((6.0, (0, 0, 1)), (-6.0, (0, 0, -1))):
            for x0 in range(-6, 6, 2):
                decal(Rf, (x0 + 1, 0.15, z), n, 2.0, 0.3, WHITE, -0.25)
        th, e = 0.22, 6.8
        Rf.quad_sub((-e, ry(e) + th, -e), (-e, ry(e) + th, e), (0, RH + th, e), (0, RH + th, -e), SNOW, 2.7, normal=(-RK, 1, 0), jit=6, far=150)
        Rf.quad_sub((e, ry(e) + th, -e), (0, RH + th, -e), (0, RH + th, e), (e, ry(e) + th, e), SNOW, 2.7, normal=(RK, 1, 0), jit=6, far=150)
        Rf.box(-0.25, RH + th - 0.08, -e - 0.1, 0.25, RH + th + 0.12, e + 0.1, SNOW)
        for z, n in ((e, (0, 0, 1)), (-e, (0, 0, -1))):
            Rf.poly([(-e, ry(e), z), (0, RH, z), (0, RH + th, z), (-e, ry(e) + th, z)], WHITE, normal=n, far=150)
            Rf.poly([(e, ry(e), z), (0, RH, z), (0, RH + th, z), (e, ry(e) + th, z)], WHITE, normal=n, far=150)
        for sx in (-1, 1):
            Rf.quad_sub((sx * e, ry(e), -e), (sx * e, ry(e), e), (sx * e, ry(e) + th, e), (sx * e, ry(e) + th, -e), WHITE, 3.5, normal=(sx, 0, 0))
            Rf.quad_sub((sx * e, ry(e), -e), (sx * 6, ry(6), -e), (sx * 6, ry(6), e), (sx * e, ry(e), e), (95, 30, 30), 3.5, normal=(-sx * RK, -1, 0))
            for z0, z1 in ((6, e), (-e, -6)):
                Rf.poly([(sx * 6, ry(6), z0), (0, RH, z0), (0, RH, z1), (sx * 6, ry(6), z1)], (95, 30, 30), normal=(-sx * RK, -1, 0))
            for z in np.arange(-6.5, 6.6, 0.55):
                ln = rng.uniform(0.15, 0.45)
                Rf.poly([(sx * (e + 0.01), ry(e), z - 0.08), (sx * (e + 0.01), ry(e), z + 0.08), (sx * (e + 0.01), ry(e) - ln, z)], (205, 225, 255), two=True, far=40)
        for z, n in ((6.0, (0, 0, 1)), (-6.0, (0, 0, -1))):
            Rf.poly([(-6, WH, z), (0, WH, z), (0, RH, z)], RED, normal=n, far=150)
            Rf.poly([(0, WH, z), (6, WH, z), (0, RH, z)], RED, normal=n, far=150)
        Rf.box(2.4, 4.4, -2.7, 3.6, RH + 1.0, -1.5, (140, 45, 35), sub=0.8, skip=("-y",), jit=14, far=150)
        Rf.box(2.25, RH + 1.0, -2.85, 3.75, RH + 1.22, -1.35, SNOW, far=150)
        self.smoke_srcs.append((3.0, RH + 1.3, -2.1))
        glass = (255, 205, 110)
        for wx in (-3.5, 3.5):
            window(Rf, (wx, 1.8, 6.0), (0, 0, 1), 1.4, 1.3, glass, shutters=(30, 100, 45))
            self.glows_out.append(((wx, 1.8, 6.3), 2.2, (110, 75, 25)))
        for sx in (-1, 1):
            for wz in (-2.6, 2.6):
                window(Rf, (sx * 6.0, 1.8, wz), (sx, 0, 0), 1.4, 1.3, glass, shutters=(30, 100, 45))
                self.glows_out.append(((sx * 6.3, 1.8, wz), 2.2, (110, 75, 25)))
        Rf.poly([(0, 5.45, 6.02), (0.55, 4.9, 6.02), (0, 4.35, 6.02), (-0.55, 4.9, 6.02)], WHITE, normal=(0, 0, 1), bias=-0.3, far=120)
        Rf.poly([(0, 5.3, 6.03), (0.4, 4.9, 6.03), (0, 4.5, 6.03), (-0.4, 4.9, 6.03)], glass, normal=(0, 0, 1), bias=-0.4, emis=True, far=120)
        decal(Rf, (0, 4.05, 6.0), (0, 0, 1), 3.4, 0.65, (110, 70, 35), -0.3, 0.03, far=80)
        self.labels.append({"pos": (0, 4.05, 6.15), "text": "TALLER DE SANTA", "col": (255, 230, 150), "where": "out", "maxd": 40, "size": 34})
        for (x0, x1, y0, y1) in ((-1.12, -0.9, 0, 2.8), (0.9, 1.12, 0, 2.8), (-1.12, 1.12, 2.6, 2.82)):
            decal(Rf, ((x0 + x1) / 2, (y0 + y1) / 2, 6.0), (0, 0, 1), x1 - x0, y1 - y0, WHITE, -0.3, 0.03)
        Rf.box(-1.6, 0, 6.0, 1.6, 0.2, 7.0, (150, 150, 165), skip=("-y",))
        for i in range(16):
            a = i / 16 * 2 * math.pi
            self.out_spr.add((math.cos(a) * 0.3, 3.15 + math.sin(a) * 0.3, 6.12), 0.1, (20, 110 + (i % 3) * 25, 40))
        for i in range(6):
            a = i / 6 * 2 * math.pi + 0.4
            self.out_spr.add((math.cos(a) * 0.3, 3.15 + math.sin(a) * 0.3, 6.2), 0.04, (230, 30, 40))
        self.out_spr.add((0, 2.86, 6.2), 0.09, (220, 30, 40))
        i = 0
        for side in (-1, 1):
            for k in np.linspace(0.04, 1, 16):
                x = side * e * k
                self.out_spr.add((x, ry(x) + 0.1, e + 0.06), 0.075, LIGHT_COLS[i % 5], blink=i * 1.3)
                i += 1
            for z in np.arange(-6.5, 6.6, 0.75):
                self.out_spr.add((side * (e + 0.06), ry(e) + 0.1, z), 0.075, LIGHT_COLS[i % 5], blink=i * 1.3)
                i += 1

        # ------------------------------ interior del taller
        planks = [(150, 98, 55), (135, 86, 48), (160, 108, 62)]
        n, st = 6, 11.4 / 6
        for i in range(n):
            for j in range(n):
                x0, z0 = -5.7 + i * st, -5.7 + j * st
                In.poly([(x0, 0, z0), (x0 + st, 0, z0), (x0 + st, 0, z0 + st), (x0, 0, z0 + st)], planks[(i + j) % 3], normal=(0, 1, 0), bias=1000, jit=6)
        In.poly([(-2.6, 0.01, -1.4), (2.6, 0.01, -1.4), (2.6, 0.01, 3.6), (-2.6, 0.01, 3.6)], (130, 20, 30), normal=(0, 1, 0), bias=999)
        In.poly([(-2.2, 0.01, -1.0), (2.2, 0.01, -1.0), (2.2, 0.01, 3.2), (-2.2, 0.01, 3.2)], (180, 40, 45), normal=(0, 1, 0), bias=998)
        In.poly([(0, 0.01, -0.2), (1.0, 0.01, 1.1), (0, 0.01, 2.4), (-1.0, 0.01, 1.1)], GOLD, normal=(0, 1, 0), bias=997)
        ceil = (120, 80, 50)
        In.quad_sub((-5.7, ry(5.7) - 0.05, -5.7), (0, RH - 0.05, -5.7), (0, RH - 0.05, 5.7), (-5.7, ry(5.7) - 0.05, 5.7), ceil, 2.0, normal=(RK, -1, 0), bias=900, jit=6)
        In.quad_sub((5.7, ry(5.7) - 0.05, -5.7), (0, RH - 0.05, -5.7), (0, RH - 0.05, 5.7), (5.7, ry(5.7) - 0.05, 5.7), ceil, 2.0, normal=(-RK, -1, 0), bias=900, jit=6)
        for z, nrm in ((5.7, (0, 0, -1)), (-5.7, (0, 0, 1))):
            In.poly([(-5.7, WH, z), (0, WH, z), (0, RH, z), (-5.7, ry(5.7), z)], (140, 92, 55), normal=nrm)
            In.poly([(5.7, WH, z), (0, WH, z), (0, RH, z), (5.7, ry(5.7), z)], (140, 92, 55), normal=nrm)
        for bz in (-3.0, 0.0, 3.0):
            In.box(-5.7, WH - 0.25, bz - 0.15, 5.7, WH, bz + 0.15, (90, 55, 30), skip=("-x", "+x"))
        night = (35, 50, 95)
        for wx in (-3.5, 3.5):
            window(In, (wx, 1.8, 5.7), (0, 0, -1), 1.4, 1.3, night, frame=(225, 215, 195))
        for sx in (-1, 1):
            for wz in (-2.6, 2.6):
                window(In, (sx * 5.7, 1.8, wz), (-sx, 0, 0), 1.4, 1.3, night, frame=(225, 215, 195))
        for (x0, x1, y0, y1) in ((-1.12, -0.9, 0, 2.8), (0.9, 1.12, 0, 2.8), (-1.12, 1.12, 2.6, 2.82)):
            decal(In, ((x0 + x1) / 2, (y0 + y1) / 2, 5.7), (0, 0, -1), x1 - x0, y1 - y0, (100, 60, 35), -0.3, 0.03)
        gi = 0
        for (a, b) in (((-5.6, -5.6), (5.6, -5.6)), ((-5.6, -5.6), (-5.6, 5.6)), ((5.6, -5.6), (5.6, 5.6)), ((-5.6, 5.6), (-1.2, 5.6)), ((1.2, 5.6), (5.6, 5.6))):
            L = math.hypot(b[0] - a[0], b[1] - a[1])
            m = int(L / 0.22)
            for k in range(m + 1):
                t = k / max(1, m)
                x = a[0] + (b[0] - a[0]) * t
                z = a[1] + (b[1] - a[1]) * t
                sag = math.sin((t * L / 1.9) * math.pi) ** 2 * 0.25
                self.in_spr.add((x, 3.15 - sag, z), 0.11, (25, 105 + (k % 3) * 20, 40))
                if k % 4 == 0:
                    self.in_spr.add((x, 3.13 - sag, z), 0.06, LIGHT_COLS[gi % 5], blink=gi * 0.9)
                    gi += 1
        stone = (125, 122, 130)
        In.box(-1.6, 0, -5.7, 1.6, 2.2, -4.9, stone, sub=0.8, jit=12, skip=("-y", "-z"))
        decal(In, (0, 0.8, -4.9), (0, 0, 1), 1.8, 1.25, (25, 15, 12), -0.3, 0.01)
        decal(In, (0, 0.28, -4.9), (0, 0, 1), 1.3, 0.16, (90, 50, 25), -0.5, 0.025)
        In.box(-1.9, 2.2, -5.7, 1.9, 2.42, -4.7, (95, 58, 32), skip=("-z",))
        In.box(-1.1, 2.42, -5.7, 1.1, 5.85, -5.3, stone, sub=0.9, jit=12, skip=("-y", "-z"))
        for k, sx in enumerate((-1.2, 0.0, 1.2)):
            c = (200, 30, 40) if k != 1 else (40, 140, 60)
            decal(In, (sx, 1.82, -4.7), (0, 0, 1), 0.36, 0.55, c, -0.3, 0.02)
            decal(In, (sx + 0.1, 1.55, -4.7), (0, 0, 1), 0.36, 0.16, c, -0.3, 0.02)
            decal(In, (sx, 2.06, -4.7), (0, 0, 1), 0.42, 0.14, WHITE, -0.35, 0.025)
        self.glows_in.append(((0, 0.9, -4.6), 3.2, (140, 70, 15)))
        self.col.append((-1.9, -5.7, 1.9, -4.6))
        tx, tz = -4.1, -4.1
        pine(In, self.in_spr, tx, tz, 1.35, lights=55, y=0.0, rng=rng)
        for (gx, gz, gc, gs) in ((-3.0, -3.4, (200, 30, 40), 0.5), (-3.5, -2.9, (40, 110, 220), 0.4), (-2.8, -4.4, GOLD, 0.45), (-4.9, -2.9, (40, 150, 70), 0.55)):
            In.box(gx - gs / 2, 0, gz - gs / 2, gx + gs / 2, gs * 0.8, gz + gs / 2, gc, skip=("-y",))
            In.box(gx - 0.05, 0.0, gz - gs / 2 - 0.01, gx + 0.05, gs * 0.8 + 0.01, gz + gs / 2 + 0.01, WHITE, skip=("-y",), bias=-0.05)
        self.col.append((-5.6, -5.6, -2.5, -2.6))
        ax, az = 4.3, 4.3
        In.box(ax - 0.8, 0, az - 0.7, ax + 0.8, 0.5, az + 0.7, (150, 25, 35))
        In.box(ax - 0.8, 0.5, az + 0.35, ax + 0.8, 1.4, az + 0.7, (150, 25, 35))
        for sx in (-1, 1):
            In.box(ax + sx * 0.8 - (0.25 if sx > 0 else 0), 0.5, az - 0.7, ax + sx * 0.8 + (0.25 if sx < 0 else 0), 0.85, az + 0.7, (130, 20, 30))
        self.col.append((ax - 0.9, az - 0.8, ax + 0.9, az + 0.8))
        bx, bz = -4.3, 4.3
        In.box(bx - 0.8, 0, bz - 0.7, bx + 0.8, 0.5, bz + 0.7, (40, 110, 60))
        In.box(bx - 0.8, 0.5, bz + 0.35, bx + 0.8, 1.4, bz + 0.7, (40, 110, 60))
        self.col.append((bx - 0.9, bz - 0.8, bx + 0.9, bz + 0.8))
        cx_, cz_ = 2.6, -4.6
        In.box(cx_ - 0.4, 0.6, cz_ - 0.4, cx_ + 0.4, 0.7, cz_ + 0.4, (110, 70, 40))
        In.box(cx_ - 0.05, 0, cz_ - 0.05, cx_ + 0.05, 0.6, cz_ + 0.05, (90, 55, 30), skip=("-y",))
        In.box(cx_ - 0.07, 0.7, cz_ - 0.07, cx_ + 0.07, 0.92, cz_ + 0.07, (250, 250, 250))
        for k in range(4):
            self.in_spr.add((cx_ + 0.15 + (k % 2) * 0.1, 0.73, cz_ + 0.12 - (k // 2) * 0.14), 0.05, (190, 130, 70))
        self.col.append((cx_ - 0.45, cz_ - 0.45, cx_ + 0.45, cz_ + 0.45))
        self.labels.append({"pos": (cx_, 1.2, cz_), "text": "Leche y galletas para Santa", "col": (255, 245, 220), "where": "in", "maxd": 4.5, "size": 20})
        # mesa de trabajo de Chispa, con juguetes a medio hacer
        wx_, wz_ = 4.4, -1.0
        In.box(wx_ - 0.6, 0, wz_ - 1.6, wx_ + 0.6, 0.88, wz_ + 1.6, (130, 80, 45), skip=("-y",))
        In.box(wx_ - 0.66, 0.88, wz_ - 1.66, wx_ + 0.66, 0.96, wz_ + 1.66, (165, 110, 64))
        for (gx, gz, gc, gs) in ((0.1, -1.15, (200, 30, 40), 0.34), (-0.2, -0.55, (50, 110, 220), 0.26), (0.18, 0.25, GOLD, 0.3), (-0.12, 1.15, (40, 150, 70), 0.28)):
            In.box(wx_ + gx - gs / 2, 0.96, wz_ + gz - gs / 2, wx_ + gx + gs / 2, 0.96 + gs * 0.8, wz_ + gz + gs / 2, gc)
        In.box(wx_ - 0.3, 0.96, wz_ + 0.6, wx_ + 0.05, 0.99, wz_ + 0.66, (110, 75, 45))
        In.box(wx_ + 0.03, 0.96, wz_ + 0.55, wx_ + 0.13, 1.04, wz_ + 0.72, (150, 150, 165))
        In.sphere((wx_ - 0.25, 1.08, wz_ - 0.15), 0.11, (230, 40, 50), lat=3, lon=6)
        self.col.append((wx_ - 0.7, wz_ - 1.7, wx_ + 0.7, wz_ + 1.7))
        self.labels.append({"pos": (wx_, 1.9, wz_), "text": "Mesa de trabajo de Chispa", "col": (255, 240, 170), "where": "in", "maxd": 8, "size": 22})
        self.door_col = (-0.9, 5.7, 0.9, 6.0)

    # ------------------------------------------------------------------ suelo
    def _ground(self):
        Gr, O, rng = self.G["ground"], self.G["out"], self.rng
        S = 6
        for gx in range(-78, 78, S):
            for gz in range(-78, 78, S):
                if -6 <= gx and gx + S <= 6 and -6 <= gz and gz + S <= 6:
                    continue
                pts = [(gx, ground_h(gx, gz), gz), (gx + S, ground_h(gx + S, gz), gz),
                       (gx + S, ground_h(gx + S, gz + S), gz + S), (gx, ground_h(gx, gz + S), gz + S)]
                Gr.poly(pts, SNOW, ref=(gx + 3, -100, gz + 3), bias=1000, jit=7, far=130)
        for k in range(20):
            a0, a1 = k / 20 * 2 * math.pi, (k + 1) / 20 * 2 * math.pi
            am = (a0 + a1) / 2 + rng.uniform(-0.1, 0.1)
            hgt = rng.uniform(20, 42)
            b0 = (math.cos(a0 - 0.12) * 140, -2, 12 + math.sin(a0 - 0.12) * 140)
            b1 = (math.cos(a1 + 0.12) * 140, -2, 12 + math.sin(a1 + 0.12) * 140)
            pk = (math.cos(am) * 148, hgt, 12 + math.sin(am) * 148)
            O.poly([b0, b1, pk], (55, 65, 105), two=True, emis=True, bias=2000, far=1000)
            O.poly([lerp3(pk, b0, 0.35), lerp3(pk, b1, 0.35), pk], (150, 160, 205), two=True, emis=True, bias=1999, far=1000)

    # ------------------------------------------------------------------ casas
    def house(self, cx, cz, yaw, w, d, wall, name=None, roof=(232, 238, 252), trim=WHITE, door=(25, 105, 45),
              wh=3.2, rh=5.4, chimney=True, lights=True, shutters=None, icing=False, sign_col=(110, 70, 35)):
        O = self.G["out"]
        X = XGeo(O, (cx, 0, cz), yaw)
        hw, hd = w / 2, d / 2
        k = (rh - wh) / hw
        X.box(-hw, 0, -hd, hw, wh, hd, wall, sub=2.6, skip=("-y", "+y"), jit=6, far=130)
        for z, n in ((hd, (0, 0, 1)), (-hd, (0, 0, -1))):
            X.poly([(-hw, wh, z), (0, wh, z), (0, rh, z)], wall, normal=n, far=130)
            X.poly([(0, wh, z), (hw, wh, z), (0, rh, z)], wall, normal=n, far=130)
        e, ez, th = hw + 0.55, hd + 0.55, 0.2
        yE = rh - k * e
        X.quad_sub((-e, yE + th, -ez), (-e, yE + th, ez), (0, rh + th, ez), (0, rh + th, -ez), roof, 3.0, normal=(-k, 1, 0), jit=5, far=140)
        X.quad_sub((e, yE + th, -ez), (0, rh + th, -ez), (0, rh + th, ez), (e, yE + th, ez), roof, 3.0, normal=(k, 1, 0), jit=5, far=140)
        for z, n in ((ez, (0, 0, 1)), (-ez, (0, 0, -1))):
            X.poly([(-e, yE, z), (0, rh, z), (0, rh + th, z), (-e, yE + th, z)], trim, normal=n, far=100)
            X.poly([(e, yE, z), (0, rh, z), (0, rh + th, z), (e, yE + th, z)], trim, normal=n, far=100)
        under = tuple(int(c * 0.55) for c in wall)
        for sx in (-1, 1):
            X.poly([(sx * e, yE, -ez), (sx * e, yE, ez), (sx * e, yE + th, ez), (sx * e, yE + th, -ez)], trim, normal=(sx, 0, 0), far=100)
            X.poly([(sx * e, yE, -ez), (sx * hw, wh, -ez), (sx * hw, wh, ez), (sx * e, yE, ez)], under, normal=(-sx * k, -1, 0), far=60)
            for z0, z1 in ((hd, ez), (-ez, -hd)):
                X.poly([(sx * hw, wh, z0), (0, rh, z0), (0, rh, z1), (sx * hw, wh, z1)], under, normal=(-sx * k, -1, 0), far=60)
        for (cxx, czz) in ((-hw, hd), (hw, hd), (-hw, -hd), (hw, -hd)):
            X.box(cxx - 0.1, 0, czz - 0.1, cxx + 0.1, wh, czz + 0.1, trim, skip=("-y",), far=80)
        decal(X, (0, 1.2, hd), (0, 0, 1), 1.5, 2.5, trim, -0.3, 0.02)
        decal(X, (0, 1.15, hd), (0, 0, 1), 1.25, 2.3, door, -0.4, 0.03)
        decal(X, (0.42, 1.15, hd), (0, 0, 1), 0.1, 0.1, GOLD, -0.5, 0.04, far=25)
        for i in range(10):
            a = i / 10 * 2 * math.pi
            self.out_spr.add(X.x((math.cos(a) * 0.22, 1.85 + math.sin(a) * 0.22, hd + 0.1)), 0.075, (20, 120 + (i % 3) * 25, 40))
        glass = (255, 205, 110)
        wins = []
        if w >= 6:
            wins += [((-hw * 0.58, 1.75, hd), (0, 0, 1)), ((hw * 0.58, 1.75, hd), (0, 0, 1))]
        for sx in (-1, 1):
            wins.append(((sx * hw, 1.75, 0), (sx, 0, 0)))
        wins.append(((0, 1.75, -hd), (0, 0, -1)))
        for (p, n) in wins:
            window(X, p, n, 1.1, 1.1, glass, frame=trim, shutters=shutters)
            self.glows_out.append((tuple(X.x(np.array(p) + np.array(n) * 0.3)), 1.8, (100, 70, 25)))
        if chimney:
            X.box(hw * 0.4, rh - k * (hw * 0.4 + 0.8) - 0.3, -hd * 0.3 - 0.45, hw * 0.4 + 0.8, rh + 0.6, -hd * 0.3 + 0.45, (140, 45, 35), skip=("-y",), jit=10, far=120)
            X.box(hw * 0.4 - 0.1, rh + 0.6, -hd * 0.3 - 0.55, hw * 0.4 + 0.9, rh + 0.78, -hd * 0.3 + 0.55, SNOW, far=120)
            self.smoke_srcs.append(tuple(X.x((hw * 0.4 + 0.4, rh + 0.9, -hd * 0.3))))
        if name:
            decal(X, (0, wh - 0.33, hd), (0, 0, 1), max(2.4, len(name) * 0.16), 0.5, sign_col, -0.3, 0.03, far=70)
            self.labels.append({"pos": tuple(X.x((0, wh - 0.33, hd + 0.15))), "text": name, "col": (255, 235, 170), "where": "out", "maxd": 35, "size": 26})
        if icing:
            for i in range(int(w / 0.5)):
                x0 = -hw + i * 0.5
                X.poly([(x0, wh, hd + 0.03), (x0 + 0.5, wh, hd + 0.03), (x0 + 0.25, wh - 0.3, hd + 0.03)], WHITE, normal=(0, 0, 1), bias=-0.3, far=40)
                X.poly([(x0, wh, -hd - 0.03), (x0 + 0.5, wh, -hd - 0.03), (x0 + 0.25, wh - 0.3, -hd - 0.03)], WHITE, normal=(0, 0, -1), bias=-0.3, far=40)
            for i in range(int(d / 0.5)):
                z0 = -hd + i * 0.5
                for sx in (-1, 1):
                    X.poly([(sx * (hw + 0.03), wh, z0), (sx * (hw + 0.03), wh, z0 + 0.5), (sx * (hw + 0.03), wh - 0.3, z0 + 0.25)], WHITE, normal=(sx, 0, 0), bias=-0.3, far=40)
            for i, sx in enumerate((-1.3, 1.3)):
                X.box(sx - 0.04, 0, hd + 0.5, sx + 0.04, 1.3, hd + 0.58, WHITE)
                self.out_spr.add(X.x((sx, 1.45, hd + 0.54)), 0.28, (230, 40, 60) if i == 0 else (60, 200, 90))
                self.out_spr.add(X.x((sx, 1.45, hd + 0.6)), 0.14, WHITE)
        if lights:
            ii = 0
            for side in (-1, 1):
                for kk in np.linspace(0.05, 1, 12):
                    x = side * e * kk
                    self.out_spr.add(X.x((x, rh - k * abs(x) + 0.1, ez + 0.06)), 0.07, LIGHT_COLS[ii % 5], blink=ii * 1.1 + cx)
                    ii += 1
        rect = X.rect(-hw, -hd, hw, hd)
        self.col.append(rect)
        self.map_rects.append(rect + (tuple(int(c * 0.9) for c in wall),))
        self.reserved.append(((rect[0] + rect[2]) / 2, (rect[1] + rect[3]) / 2, max(w, d) * 0.75 + 2))
        if name:
            dp = X.x((0, 0, hd + 1.1))
            self.doors.append((name, float(dp[0]), float(dp[2]), name in ROOM_KINDS))
        if name in ROOM_KINDS:
            out = X.x((0, 0, hd + 1.1))
            self._room(name, ROOM_KINDS[name], w, d, wall, door, (out[0], out[2]), yaw, wh)
        return X

    # ------------------------------------------------------------------ casas por dentro
    def _room(self, name, kind, w, d, wall, door, out_pt, out_yaw, wh):
        R = self.G["rooms"]
        i = len(self.rooms)
        ox, oz = ROOM_X + 40.0 * i, 0.0
        hw, hd = w / 2 - 0.25, d / 2 - 0.25
        Hc = wh - 0.1
        far = 30
        X = XGeo(R, (ox, 0, oz), 0.0)
        cols = []

        def solid(x0, z0, x1, z1):
            r_ = X.rect(x0, z0, x1, z1)
            self.col.append(r_)
            cols.append(r_)

        # suelo de tablas
        planks = [(150, 98, 55), (135, 86, 48), (160, 108, 62)]
        nx_, nz_ = max(1, int(w / 1.3)), max(1, int(d / 1.3))
        for a in range(nx_):
            for b in range(nz_):
                x0 = -hw + a * 2 * hw / nx_
                x1 = -hw + (a + 1) * 2 * hw / nx_
                z0 = -hd + b * 2 * hd / nz_
                z1 = -hd + (b + 1) * 2 * hd / nz_
                X.poly([(x0, 0, z0), (x1, 0, z0), (x1, 0, z1), (x0, 0, z1)], planks[(a + b) % 3], normal=(0, 1, 0), bias=1000, jit=5, far=far)
        # paredes: zócalo de madera y pintura clara del color de la casa
        paint = tuple(int(lerp(c, 240, 0.55)) for c in wall)
        wain = (120, 78, 45)
        walls = [((-hw, -hd), (hw, -hd), (0, 0, 1)), ((hw, hd), (-hw, hd), (0, 0, -1)),
                 ((-hw, hd), (-hw, -hd), (1, 0, 0)), ((hw, -hd), (hw, hd), (-1, 0, 0))]
        for (pa, pb, nrm) in walls:
            X.quad_sub((pa[0], 0, pa[1]), (pb[0], 0, pb[1]), (pb[0], 1.0, pb[1]), (pa[0], 1.0, pa[1]), wain, 1.7, normal=nrm, far=far)
            X.quad_sub((pa[0], 1.0, pa[1]), (pb[0], 1.0, pb[1]), (pb[0], Hc, pb[1]), (pa[0], Hc, pa[1]), paint, 1.7, normal=nrm, jit=4, far=far)
        X.quad_sub((-hw, Hc, -hd), (-hw, Hc, hd), (hw, Hc, hd), (hw, Hc, -hd), (125, 85, 52), 2.0, normal=(0, -1, 0), bias=900, jit=5, far=far)
        for bx in np.linspace(-hw + 1.0, hw - 1.0, 3):
            X.box(bx - 0.12, Hc - 0.22, -hd, bx + 0.12, Hc, hd, (95, 60, 34), skip=("-z", "+z", "+y"), far=far)
        # puerta de salida
        decal(X, (0, 1.2, hd), (0, 0, -1), 1.5, 2.5, WHITE, -0.3, 0.02, far=far)
        decal(X, (0, 1.15, hd), (0, 0, -1), 1.25, 2.3, door, -0.4, 0.03, far=far)
        decal(X, (-0.42, 1.15, hd), (0, 0, -1), 0.1, 0.1, GOLD, -0.5, 0.04, far=far)
        self.labels.append({"pos": tuple(X.x((0, 2.7, hd - 0.2))), "text": "Salida", "col": (255, 240, 200), "where": "room", "maxd": 6, "size": 20})
        # ventanas
        glass = (110, 140, 195)
        for sx in (-1, 1):
            window(X, (sx * hw, 1.75, 0.4), (-sx, 0, 0), 1.1, 1.0, glass, frame=WHITE)
        # guirnalda con lucecitas
        gi = 0
        for (pa, pb, nrm) in walls:
            L = math.hypot(pb[0] - pa[0], pb[1] - pa[1])
            m = int(L / 0.25)
            for k in range(m + 1):
                q = k / max(1, m)
                x = pa[0] + (pb[0] - pa[0]) * q + nrm[0] * 0.08
                z = pa[1] + (pb[1] - pa[1]) * q + nrm[2] * 0.08
                sag = math.sin((q * L / 1.6) * math.pi) ** 2 * 0.22
                self.room_spr.add(X.x((x, Hc - 0.35 - sag, z)), 0.1, (25, 110 + (k % 3) * 20, 40))
                if k % 3 == 0:
                    self.room_spr.add(X.x((x, Hc - 0.38 - sag, z)), 0.055, LIGHT_COLS[gi % 5], blink=gi * 0.8)
                    gi += 1
        # lámpara del techo
        X.box(-0.2, Hc - 0.5, -0.2, 0.2, Hc - 0.3, 0.2, (255, 220, 140), emis=True, far=far)
        X.box(-0.02, Hc - 0.3, -0.02, 0.02, Hc, 0.02, (40, 40, 40), far=far)
        self.glows_room.append((tuple(X.x((0, Hc - 0.4, 0))), 2.6, (110, 85, 40)))
        # paredes sólidas (no se puede atravesar ninguna)
        self.col += [(ox - hw - 2, oz - hd - 2, ox + hw + 2, oz - hd), (ox - hw - 2, oz + hd, ox + hw + 2, oz + hd + 2),
                     (ox - hw - 2, oz - hd, ox - hw, oz + hd), (ox + hw, oz - hd, ox + hw + 2, oz + hd)]

        def table(x, z, tw, td, col, h=0.8, cloth=None):
            X.box(x - tw / 2, h - 0.08, z - td / 2, x + tw / 2, h, z + td / 2, col, far=far)
            dk = tuple(int(c * 0.75) for c in col)
            for lx in (-1, 1):
                for lz in (-1, 1):
                    cx_, cz_ = x + lx * (tw / 2 - 0.1), z + lz * (td / 2 - 0.1)
                    X.box(cx_ - 0.05, 0, cz_ - 0.05, cx_ + 0.05, h - 0.08, cz_ + 0.05, dk, skip=("-y",), far=far)
            if cloth:
                X.box(x - tw / 2 - 0.04, h, z - td / 2 - 0.04, x + tw / 2 + 0.04, h + 0.012, z + td / 2 + 0.04, cloth, far=far)
            solid(x - tw / 2, z - td / 2, x + tw / 2, z + td / 2)

        def stool(x, z, col=(150, 30, 40)):
            X.cyl((x, 0, z), (0, 1, 0), 0.04, 0.45, (90, 55, 30), sides=5, caps=(False, False), far=far)
            X.cyl((x, 0.45, z), (0, 1, 0), 0.2, 0.06, col, sides=8, far=far)

        def shelf_back(x0, x1, z, levels, items_fn, depth=0.4):
            X.box(x0, 0, z, x1, levels[-1] + 0.1, z + 0.05, (110, 70, 40), far=far)
            for lv in levels:
                X.box(x0, lv - 0.04, z, x1, lv, z + depth, (140, 92, 52), far=far)
                items_fn(x0, x1, lv, z + depth / 2)
            for xx in (x0, x1):
                X.box(xx - 0.04, 0, z, xx + 0.04, levels[-1] + 0.1, z + depth, (110, 70, 40), far=far)
            solid(x0, z, x1, z + depth)

        rng = random.Random(i * 7 + 3)

        def toys_row(x0, x1, y, zc):
            x = x0 + 0.2
            while x < x1 - 0.2:
                c = rng.choice(GIFT_COLS)
                k = rng.random()
                if k < 0.45:
                    sz = rng.uniform(0.18, 0.3)
                    X.box(x - sz / 2, y, zc - sz / 2, x + sz / 2, y + sz, zc + sz / 2, c, far=far)
                elif k < 0.75:
                    X.sphere((x, y + 0.13, zc), 0.13, c, lat=3, lon=6, far=far)
                else:
                    X.cyl((x, y, zc), (0, 1, 0), 0.1, 0.3, c, sides=6, far=far)
                x += rng.uniform(0.32, 0.45)

        def breads(x0, x1, y, zc):
            x = x0 + 0.2
            while x < x1 - 0.15:
                c = rng.choice([(200, 140, 70), (180, 120, 60), (215, 160, 90)])
                X.box(x - 0.13, y, zc - 0.09, x + 0.13, y + 0.12, zc + 0.09, c, jit=8, far=far)
                x += 0.32

        def fabrics(x0, x1, y, zc):
            x = x0 + 0.15
            while x < x1 - 0.1:
                X.box(x - 0.1, y, zc - 0.15, x + 0.1, y + 0.34, zc + 0.15, rng.choice(GIFT_COLS + [(130, 70, 160), (60, 170, 200)]), far=far)
                x += 0.24

        def fireplace(x, z, nrm_x):
            # chimenea en una pared lateral (nrm_x = hacia dónde mira)
            x0, x1 = (x - 0.6, x) if nrm_x > 0 else (x, x + 0.6)
            X.box(x0, 0, z - 0.8, x1, 1.5, z + 0.8, (125, 122, 130), jit=12, far=far)
            X.box(x0 - 0.05, 1.5, z - 0.9, x1 + 0.05, 1.62, z + 0.9, (95, 58, 32), far=far)
            fx = x1 if nrm_x > 0 else x0
            decal(X, (fx, 0.55, z), (nrm_x, 0, 0), 0.9, 0.75, (25, 15, 12), -0.3, 0.01, far=far)
            decal(X, (fx, 0.42, z), (nrm_x, 0, 0), 0.7, 0.4, (255, 150, 40), -0.4, 0.02, emis=True, far=far)
            decal(X, (fx, 0.32, z), (nrm_x, 0, 0), 0.4, 0.25, (255, 230, 140), -0.5, 0.03, emis=True, far=far)
            self.glows_room.append((tuple(X.x((fx + nrm_x * 0.3, 0.5, z))), 2.4, (140, 70, 15)))
            solid(x0, z - 0.8, x1, z + 0.8)

        if kind == "panaderia":
            # horno de ladrillo
            X.box(-3.2, 0, -hd, -0.9, 1.8, -hd + 0.9, (165, 75, 55), jit=14, far=far)
            X.spike((-2.05, 1.8, -hd + 0.45), (0, 1, 0), 1.0, 0.6, (165, 75, 55), sides=4, rot=math.pi / 4, far=far)
            decal(X, (-2.05, 0.75, -hd + 0.9), (0, 0, 1), 1.0, 0.6, (30, 15, 10), -0.3, 0.01, far=far)
            decal(X, (-2.05, 0.68, -hd + 0.9), (0, 0, 1), 0.8, 0.4, (255, 140, 40), -0.4, 0.02, emis=True, far=far)
            self.glows_room.append((tuple(X.x((-2.05, 0.7, -hd + 1.2))), 2.2, (140, 70, 15)))
            solid(-3.25, -hd, -0.85, -hd + 0.95)
            # mostrador con dulces
            X.box(-1.2, 0, -0.85, 2.4, 0.95, -0.35, (200, 150, 100), far=far)
            X.box(-1.25, 0.95, -0.9, 2.45, 1.02, -0.3, (245, 235, 220), far=far)
            solid(-1.25, -0.9, 2.45, -0.3)
            for k, xx in enumerate(np.linspace(-0.9, 2.1, 6)):
                if k == 2:
                    X.cyl((xx, 1.02, -0.6), (0, 1, 0), 0.22, 0.2, (240, 150, 180), sides=8, far=far)
                    X.cyl((xx, 1.22, -0.6), (0, 1, 0), 0.23, 0.04, WHITE, sides=8, far=far)
                    self.room_spr.add(X.x((xx, 1.33, -0.6)), 0.05, (220, 30, 40))
                else:
                    X.box(xx - 0.16, 1.02, -0.72, xx + 0.16, 1.14, -0.48, (205, 145, 75), jit=10, far=far)
            shelf_back(0.6, hw - 0.1, -hd, [0.9, 1.5, 2.1], breads)
            table(-2.3, 1.6, 1.3, 1.0, (150, 95, 55), cloth=(230, 60, 80))
            for (sx_, sz_) in ((-3.05, 1.6), (-1.55, 1.6)):
                stool(sx_, sz_)
            self.labels.append({"pos": tuple(X.x((0.6, 1.9, -0.6))), "text": "Dulces de Navidad", "col": (255, 230, 200), "where": "room", "maxd": 7, "size": 20})
        elif kind == "elfos":
            for k, bx in enumerate((-2.1, 0.0, 2.1)):
                blank = [(200, 40, 50), (40, 130, 70), (50, 100, 200)][k]
                X.box(bx - 0.5, 0, -hd, bx + 0.5, 0.35, -hd + 1.8, (130, 85, 50), far=far)
                X.box(bx - 0.48, 0.35, -hd + 0.05, bx + 0.48, 0.48, -hd + 1.75, WHITE, far=far)
                X.box(bx - 0.5, 0.48, -hd + 0.55, bx + 0.5, 0.52, -hd + 1.8, blank, far=far)
                X.box(bx - 0.35, 0.48, -hd + 0.12, bx + 0.35, 0.62, -hd + 0.45, (245, 245, 250), far=far)
                X.box(bx - 0.5, 0, -hd, bx + 0.5, 1.0, -hd + 0.08, (110, 70, 40), far=far)
                self.room_spr.add(X.x((bx, 1.08, -hd + 0.06)), 0.07, GOLD)
                solid(bx - 0.5, -hd, bx + 0.5, -hd + 1.8)
            fireplace(-hw, 0.6, 1)
            for k in range(14):
                a0, a1 = k / 14 * 2 * math.pi, (k + 1) / 14 * 2 * math.pi
                X.poly([(0.3, 0.01, 0.8), (0.3 + math.sin(a0) * 1.2, 0.01, 0.8 + math.cos(a0) * 0.9), (0.3 + math.sin(a1) * 1.2, 0.01, 0.8 + math.cos(a1) * 0.9)],
                       (170, 40, 50) if k % 2 else (190, 60, 60), normal=(0, 1, 0), bias=999, far=far)
            wx, wz = X.x((2.3, 0, 1.6))[0], X.x((2.3, 0, 1.6))[2]
            pine(R, self.room_spr, wx, wz, 0.55, lights=22, y=0.0, rng=rng, far=far)
            solid(1.9, 1.2, 2.7, 2.0)
            table(-1.3, -0.25, 1.0, 0.7, (150, 95, 55), cloth=(240, 230, 200))
        elif kind == "sastreria":
            table(0.0, -0.4, 2.4, 1.1, (160, 105, 60), h=0.85)
            for k, (fc, fz) in enumerate((((200, 40, 50), -0.65), ((50, 110, 220), -0.35), ((240, 200, 60), -0.1))):
                X.cyl((-1.0, 0.95, fz), (1, 0, 0), 0.1, 1.5 - k * 0.3, fc, sides=6, caps=(True, True), far=far)
            X.box(0.6, 0.85, -0.6, 1.0, 0.87, -0.2, (250, 250, 250), far=far)
            for (mx_, mc) in ((-2.3, (200, 30, 40)), (2.3, (40, 130, 70))):
                X.cyl((mx_, 0, -hd + 0.6), (0, 1, 0), 0.25, 0.05, (60, 60, 60), sides=8, far=far)
                X.cyl((mx_, 0.05, -hd + 0.6), (0, 1, 0), 0.03, 0.9, (60, 60, 60), sides=5, caps=(False, False), far=far)
                X.box(mx_ - 0.25, 0.95, -hd + 0.45, mx_ + 0.25, 1.55, -hd + 0.75, mc, far=far)
                X.box(mx_ - 0.27, 1.35, -hd + 0.43, mx_ + 0.27, 1.42, -hd + 0.77, WHITE, far=far)
                X.sphere((mx_, 1.68, -hd + 0.6), 0.13, (225, 215, 195), lat=3, lon=6, far=far)
                solid(mx_ - 0.35, -hd + 0.25, mx_ + 0.35, -hd + 0.95)
            decal(X, (hw, 1.6, -1.2), (-1, 0, 0), 0.9, 1.6, GOLD, -0.3, 0.02, far=far)
            decal(X, (hw, 1.6, -1.2), (-1, 0, 0), 0.75, 1.45, (180, 215, 240), -0.4, 0.03, emis=True, far=far)
            X.box(-hw, 0, 1.0, -hw + 0.45, 1.9, 2.4, (110, 70, 40), far=far)
            for lv in (0.6, 1.2, 1.8):
                y_ = lv
                zz = 1.15
                while zz < 2.3:
                    X.box(-hw + 0.05, y_, zz - 0.08, -hw + 0.4, y_ + 0.3, zz + 0.08, rng.choice(GIFT_COLS + [(130, 70, 160)]), far=far)
                    zz += 0.2
            solid(-hw, 1.0, -hw + 0.45, 2.4)
            self.labels.append({"pos": tuple(X.x((0, 1.8, -0.4))), "text": "Mesa de costura", "col": (255, 230, 200), "where": "room", "maxd": 7, "size": 20})
        elif kind == "jugueteria":
            shelf_back(-hw + 0.1, hw - 0.1, -hd, [0.5, 1.1, 1.7, 2.3], toys_row)
            X.box(2.3, 0, -0.7, 2.8, 1.0, 1.6, (40, 110, 200), far=far)
            X.box(2.25, 1.0, -0.75, 2.85, 1.07, 1.65, (240, 230, 210), far=far)
            solid(2.25, -0.75, 2.85, 1.65)
            X.box(2.4, 1.07, 0.9, 2.7, 1.3, 1.2, (60, 60, 70), far=far)
            # caballito de balancín
            hx, hz = -2.3, 1.2
            for k in range(5):
                a = -0.6 + k * 0.3
                X.box(hx - 0.25, 0.05 + (1 - math.cos(a)) * 0.6, hz + math.sin(a) * 0.9 - 0.12, hx + 0.25, 0.1 + (1 - math.cos(a)) * 0.6, hz + math.sin(a) * 0.9 + 0.12, (200, 40, 40), far=far)
            X.box(hx - 0.06, 0.1, hz - 0.3, hx + 0.06, 0.5, hz + 0.3, (120, 80, 45), far=far)
            X.box(hx - 0.18, 0.5, hz - 0.45, hx + 0.18, 0.8, hz + 0.4, WHITE, far=far)
            X.box(hx - 0.12, 0.75, hz + 0.3, hx + 0.12, 1.15, hz + 0.5, WHITE, far=far)
            X.box(hx - 0.1, 1.0, hz + 0.5, hx + 0.1, 1.15, hz + 0.75, WHITE, far=far)
            X.box(hx - 0.13, 0.8, hz + 0.22, hx + 0.13, 1.2, hz + 0.32, (200, 40, 40), far=far)
            X.box(hx - 0.2, 0.8, hz - 0.1, hx + 0.2, 0.84, hz + 0.15, (200, 40, 40), far=far)
            solid(hx - 0.35, hz - 0.8, hx + 0.35, hz + 0.8)
            # torre de cubos
            for lvl, n in enumerate((3, 2, 1)):
                for k in range(n):
                    bx = -0.7 + (k - (n - 1) / 2) * 0.32
                    X.box(bx - 0.15, lvl * 0.3, -1.0 - 0.15, bx + 0.15, lvl * 0.3 + 0.3, -1.0 + 0.15, GIFT_COLS[(lvl * 3 + k) % 5], far=far)
            solid(-1.25, -1.2, -0.15, -0.8)
            self.labels.append({"pos": tuple(X.x((2.55, 1.8, 0.4))), "text": "Mostrador", "col": (255, 230, 200), "where": "room", "maxd": 6, "size": 20})

        self.rooms.append({"name": name, "kind": kind, "ox": ox, "oz": oz, "hw": hw, "hd": hd, "out": out_pt, "out_yaw": out_yaw, "Hc": wh - 0.1,
                           "in": (ox, oz + hd - 0.9), "exit": (ox, oz + hd - 0.3)})

    def stall(self, st):
        O = self.G["out"]
        x, z = st["pos"]
        X = XGeo(O, (x, 0, z), st["yaw"])
        wood = (130, 85, 50)
        X.box(-1.2, 0, 0.2, 1.2, 1.0, 0.7, st["col"], far=90)
        X.box(-1.28, 1.0, 0.15, 1.28, 1.08, 0.78, (235, 225, 205), far=90)
        X.box(-1.2, 0, -0.88, 1.2, 2.3, -0.78, wood, far=90)
        for sx in (-1.22, 1.22):
            for sz in (-0.83, 0.72):
                X.box(sx - 0.06, 0, sz - 0.06, sx + 0.06, 2.45, sz + 0.06, WHITE, far=80)
        n = 6
        for k in range(n):
            x0, x1 = -1.45 + k * 2.9 / n, -1.45 + (k + 1) * 2.9 / n
            c = (210, 30, 45) if k % 2 == 0 else (245, 245, 250)
            X.poly([(x0, 2.6, -0.95), (x1, 2.6, -0.95), (x1, 2.15, 1.15), (x0, 2.15, 1.15)], c, normal=(0, 1, 0.22), two=True, far=110)
            X.poly([(x0, 2.15, 1.15), (x1, 2.15, 1.15), ((x0 + x1) / 2, 1.9, 1.15)], c, normal=(0, 0, 1), two=True, far=60)
        X.box(-0.95, 2.55, -0.12, 0.95, 3.05, -0.04, (110, 70, 35), far=90)
        self.labels.append({"pos": tuple(X.x((0, 2.8, 0.1))), "text": st["name"], "col": (255, 235, 170), "where": "out", "maxd": 30, "size": 22})
        if st["key"] == "chocolate":
            X.cyl((-0.6, 1.08, 0.45), (0, 1, 0), 0.22, 0.32, (60, 60, 65), sides=8, far=60)
            X.cyl((-0.6, 1.36, 0.45), (0, 1, 0), 0.19, 0.03, (90, 50, 25), sides=8, far=40)
            for k in range(4):
                X.cyl((0.1 + k * 0.25, 1.08, 0.45), (0, 1, 0), 0.07, 0.15, WHITE, sides=6, far=50)
                self.out_spr.add(X.x((0.1 + k * 0.25, 1.26, 0.45)), 0.06, (250, 250, 245))
        elif st["key"] == "castanas":
            X.cyl((-0.5, 1.08, 0.45), (0, 1, 0), 0.3, 0.2, (30, 30, 35), sides=8, far=60)
            for k in range(7):
                self.out_spr.add(X.x((-0.5 + math.cos(k) * 0.15, 1.31, 0.45 + math.sin(k) * 0.15)), 0.05, (120, 60, 30))
            self.out_spr.add(X.x((-0.5, 1.2, 0.45)), 0.12, (255, 120, 30))
            for k in range(3):
                X.spike((0.3 + k * 0.28, 1.28, 0.45), (0, -1, 0), 0.09, 0.22, (240, 230, 200), sides=5, far=50)
        else:
            X.box(-0.8, 1.08, 0.3, 0.1, 1.12, 0.62, (200, 200, 210), far=50)
            for k in range(6):
                X.box(-0.75 + k * 0.14, 1.12, 0.36, -0.69 + k * 0.14, 1.17, 0.58, (220, 160, 70), far=40)
            for k in range(3):
                X.box(0.3 + k * 0.25, 1.08, 0.35, 0.5 + k * 0.25, 1.18, 0.58, (240, 220, 170), far=40)
        for k in range(10):
            self.out_spr.add(X.x((-1.4 + k * 0.31, 2.1, 1.18)), 0.06, LIGHT_COLS[k % 5], blink=k * 1.2 + x)
        self.glows_out.append((tuple(X.x((0, 1.6, 0.6))), 1.8, (90, 70, 30)))
        self.col.append(X.rect(-1.32, -0.95, 1.32, 0.8))
        self.reserved.append((x, z, 3.5))

    def lamp(self, x, z, y0=0.0):
        O = self.G["out"]
        iron = (34, 36, 44)
        O.box(x - 0.17, y0, z - 0.17, x + 0.17, y0 + 0.35, z + 0.17, iron, skip=("-y",), far=60)
        O.box(x - 0.06, y0 + 0.35, z - 0.06, x + 0.06, y0 + 2.6, z + 0.06, iron, skip=("-y",), far=70)
        O.box(x - 0.1, y0 + 1.5, z - 0.1, x + 0.1, y0 + 1.66, z + 0.1, (190, 30, 40), far=40)       # lazo rojo
        O.box(x - 0.15, y0 + 2.55, z - 0.15, x + 0.15, y0 + 2.62, z + 0.15, iron, far=70)
        O.box(x - 0.13, y0 + 2.62, z - 0.13, x + 0.13, y0 + 3.0, z + 0.13, (255, 226, 150), emis=True, far=110)
        for sx_ in (-1, 1):
            for sz_ in (-1, 1):
                O.box(x + sx_ * 0.13 - 0.025, y0 + 2.62, z + sz_ * 0.13 - 0.025, x + sx_ * 0.13 + 0.025, y0 + 3.0, z + sz_ * 0.13 + 0.025, iron, far=45)
        O.box(x - 0.2, y0 + 3.0, z - 0.2, x + 0.2, y0 + 3.06, z + 0.2, iron, far=70)
        O.spike((x, y0 + 3.06, z), (0, 1, 0), 0.26, 0.24, iron, sides=4, rot=math.pi / 4, far=70)
        O.box(x - 0.2, y0 + 3.05, z - 0.2, x + 0.2, y0 + 3.1, z + 0.2, SNOW, bias=-0.02, far=50)
        self.glows_out.append(((x, y0 + 2.81, z), 2.5, (120, 95, 50)))
        self.col.append((x - 0.15, z - 0.15, x + 0.15, z + 0.15))

    def bench(self, x, z, yaw):
        X = XGeo(self.G["out"], (x, 0, z), yaw)
        X.box(-0.9, 0.42, -0.25, 0.9, 0.5, 0.25, (120, 75, 40), far=50)
        X.box(-0.9, 0.5, -0.27, 0.9, 0.95, -0.2, (120, 75, 40), far=50)
        X.box(-0.9, 0.5, -0.25, 0.9, 0.55, 0.25, SNOW, bias=-0.02, far=40)
        for sx in (-0.8, 0.8):
            X.box(sx - 0.05, 0, -0.2, sx + 0.05, 0.42, 0.2, (40, 40, 45), far=40)
        self.col.append(X.rect(-0.9, -0.3, 0.9, 0.3))

    def path(self, x0, z0, x1, z1, wdt=1.6):
        """Camino de baldosas entre dos puntos (alineado a X o Z)."""
        O = self.G["out"]
        if abs(x1 - x0) > abs(z1 - z0):
            a, b = sorted((x0, x1))
            for x in np.arange(a, b, 1.05):
                if math.hypot(x - PLAZA[0], z0 - PLAZA[1]) < PLAZA[2]:
                    continue
                O.poly([(x, 0.02, z0 - wdt / 2), (x + 0.9, 0.02, z0 - wdt / 2), (x + 0.9, 0.02, z0 + wdt / 2), (x, 0.02, z0 + wdt / 2)],
                       (125, 130, 150), normal=(0, 1, 0), bias=998, jit=10, far=60)
        else:
            a, b = sorted((z0, z1))
            for z in np.arange(a, b, 1.05):
                if math.hypot(x0 - PLAZA[0], z - PLAZA[1]) < PLAZA[2]:
                    continue
                for xo in (-wdt / 4, wdt / 4):
                    O.poly([(x0 + xo - wdt / 4 + 0.03, 0.02, z), (x0 + xo + wdt / 4 - 0.03, 0.02, z), (x0 + xo + wdt / 4 - 0.03, 0.02, z + 0.9), (x0 + xo - wdt / 4 + 0.03, 0.02, z + 0.9)],
                           (125, 130, 150), normal=(0, 1, 0), bias=998, jit=10, far=60)

    def _village(self):
        O, rng = self.G["out"], self.rng
        # calle principal y caminos
        self.path(0, 7.2, 0, 47.5, 3.0)
        for z in (12, 27, 41):
            self.path(-10.5, z, -1.5, z, 1.6)
            self.path(1.5, z, 10.5, z, 1.6)
        for z in (10, 18, 37, 44):
            for x in (-2.6, 2.6):
                self.lamp(x, z)
        for x in (-2.6, 2.6):
            for k in range(8):
                O.box(x - 0.1, k * 0.25, 7.9, x + 0.1, (k + 1) * 0.25, 8.1, (220, 30, 40) if k % 2 == 0 else WHITE, skip=("-y",))
            for k in range(4):
                a = k / 3 * math.pi
                hx = x + (0.3 - math.cos(a) * 0.3) * (1 if x > 0 else -1)
                O.box(hx - 0.1, 2.0 + math.sin(a) * 0.3, 7.9, hx + 0.1, 2.2 + math.sin(a) * 0.3, 8.1, (220, 30, 40) if k % 2 else WHITE)
            self.col.append((x - 0.15, 7.85, x + 0.15, 8.15))
        # plaza con el gran árbol
        px, pz, pr = PLAZA
        for k in range(20):
            a0, a1 = k / 20 * 2 * math.pi, (k + 1) / 20 * 2 * math.pi
            O.poly([(px, 0.02, pz), (px + math.sin(a0) * pr, 0.02, pz + math.cos(a0) * pr), (px + math.sin(a1) * pr, 0.02, pz + math.cos(a1) * pr)],
                   (135, 135, 155) if k % 2 else (120, 122, 142), normal=(0, 1, 0), bias=999, far=120)
        O.cyl((px, 0, pz), (0, 1, 0), 2.2, 0.4, (120, 120, 135), sides=10, caps=(False, True))
        pine(O, self.out_spr, px, pz, 2.7, lights=110, y=0.3, rng=rng, far=160)
        self.col.append((px - 2.3, pz - 2.3, px + 2.3, pz + 2.3))
        self.glows_out.append(((px, 8.5, pz), 7.0, (60, 50, 20)))
        self.labels.append({"pos": (px, 12.6, pz), "text": "¡Feliz Navidad!", "col": (255, 230, 120), "where": "out", "maxd": 60, "size": 30})
        for a in (0.9, 2.25, 4.05, 5.4):
            self.bench(px + math.sin(a) * 6.5, pz + math.cos(a) * 6.5, a + math.pi)
        for a in (1.25, 4.4):
            self.lamp(px + math.sin(a) * 8.3, pz + math.cos(a) * 8.3)
        self.reserved.append((px, pz, pr + 3))
        # Polo Norte y muñeco de nieve
        nx, nz = 6.0, 21.5
        for k in range(12):
            O.box(nx - 0.13, k * 0.25, nz - 0.13, nx + 0.13, (k + 1) * 0.25, nz + 0.13, (220, 30, 40) if k % 2 == 0 else WHITE, skip=("-y",))
        self.out_spr.add((nx, 3.2, nz), 0.27, GOLD)
        O.box(nx - 1.1, 2.0, nz + 0.14, nx + 1.1, 2.55, nz + 0.22, (120, 75, 40))
        O.box(nx - 1.1, 2.0, nz - 0.22, nx + 1.1, 2.55, nz - 0.14, (120, 75, 40))
        self.labels.append({"pos": (nx, 2.28, nz + 0.3), "text": "POLO NORTE", "col": (255, 240, 200), "where": "out", "maxd": 30, "size": 24})
        self.col.append((nx - 0.2, nz - 0.25, nx + 0.2, nz + 0.25))
        mx, mz = -6.5, 22.0
        O.sphere((mx, 0.75, mz), 0.8, SNOW, lat=5, lon=8, jit=5)
        O.sphere((mx, 1.85, mz), 0.55, SNOW, lat=5, lon=8, jit=5)
        O.sphere((mx, 2.65, mz), 0.38, SNOW, lat=4, lon=7, jit=5)
        O.box(mx - 0.42, 2.92, mz - 0.42, mx + 0.42, 2.98, mz + 0.42, (30, 30, 35))
        O.box(mx - 0.26, 2.98, mz - 0.26, mx + 0.26, 3.4, mz + 0.26, (30, 30, 35))
        O.box(mx - 0.43, 2.3, mz - 0.43, mx + 0.43, 2.42, mz + 0.43, (200, 30, 40))
        O.spike((mx, 2.62, mz + 0.33), (0, 0, 1), 0.06, 0.4, (250, 130, 30), sides=5)
        for dx in (-0.13, 0.13):
            self.out_spr.add((mx + dx, 2.75, mz + 0.35), 0.045, (15, 15, 15))
        for k in range(3):
            self.out_spr.add((mx, 1.55 + k * 0.22, mz + 0.53 - abs(k - 1) * 0.04), 0.05, (15, 15, 15))
        self.col.append((mx - 0.8, mz - 0.8, mx + 0.8, mz + 0.8))

        for st in STALLS:
            self.stall(st)
        # casas del pueblo (miran hacia la calle)
        self.house(-14, 12, math.pi / 2, 8, 7, (165, 100, 55), "Panadería Sra. Claus", roof=(250, 228, 236), door=(200, 40, 70), icing=True)
        self.house(14, 12, -math.pi / 2, 8, 7, (60, 95, 165), "Correos del Polo Norte", door=(200, 160, 40), shutters=(30, 50, 110))
        O.box(9.6, 0, 9.0, 9.7, 1.0, 9.1, (60, 40, 30))
        O.box(9.35, 1.0, 8.8, 9.95, 1.5, 9.3, (200, 30, 40))
        self.col.append((9.3, 8.75, 10.0, 9.35))
        self.house(-14, 27, math.pi / 2, 7, 6, (50, 140, 80), "Casa de los elfos", door=(200, 40, 50), shutters=(200, 40, 50))
        self.house(14, 27, -math.pi / 2, 7, 6, (130, 70, 160), "Sastrería élfica", door=(240, 200, 60))
        self.house(-14, 41, math.pi / 2, 8, 7, (220, 170, 50), "Juguetería", door=(40, 110, 200), shutters=(40, 110, 200))
        self.house(14, 41, -math.pi / 2, 7, 6, (40, 140, 150), "Casa de Ventisca", door=(240, 240, 245))
        # estación (la puerta mira a la calle; el andén está detrás)
        self.house(0, 50.5, math.pi, 8, 5, (150, 60, 45), "ESTACIÓN POLO NORTE", door=(40, 80, 50), chimney=False, wh=3.4, rh=5.2)
        O.cyl((0, 4.35, 47.94), (0, 0, -1), 0.38, 0.05, WHITE, sides=10, caps=(False, True), far=60)
        self.labels.append({"pos": (0, 4.35, 47.8), "text": "12:00", "col": (30, 30, 30), "where": "out", "maxd": 14, "size": 16})
        self._track()
        self._stable(27.0, -4.0)
        # lago helado
        lx, lz, lr = LAKE
        for k in range(22):
            a0, a1 = k / 22 * 2 * math.pi, (k + 1) / 22 * 2 * math.pi
            O.poly([(lx, 0.02, lz), (lx + math.sin(a0) * lr, 0.02, lz + math.cos(a0) * lr), (lx + math.sin(a1) * lr, 0.02, lz + math.cos(a1) * lr)],
                   (175, 215, 242) if k % 2 else (165, 205, 238), normal=(0, 1, 0), bias=999, far=120)
            O.poly([(lx + math.sin(a0) * lr, 0.03, lz + math.cos(a0) * lr), (lx + math.sin(a0) * (lr + 0.7), 0.03, lz + math.cos(a0) * (lr + 0.7)),
                    (lx + math.sin(a1) * (lr + 0.7), 0.03, lz + math.cos(a1) * (lr + 0.7)), (lx + math.sin(a1) * lr, 0.03, lz + math.cos(a1) * lr)],
                   (245, 248, 255), normal=(0, 1, 0), bias=999.5, far=120)
        for a in (0.9, 2.4, 3.9):
            self.bench(lx + math.sin(a) * (lr + 1.8), lz + math.cos(a) * (lr + 1.8), a + math.pi)
        self.labels.append({"pos": (lx, 2.6, lz - lr - 1), "text": "Lago helado", "col": (210, 235, 255), "where": "out", "maxd": 30, "size": 24})
        self.reserved.append((lx, lz, lr + 4))
        self.map_rects.append(("circle", lx, lz, lr, (150, 200, 240)))
        # fuerte de nieve
        fx, fz = FORT
        for (x0, x1) in ((23, 27.6), (28.6, 31.4), (32.4, 37)):
            O.box(x0, 0, 30.6, x1, 1.05, 31.4, SNOW, jit=6, far=90)
            self.col.append((x0, 30.6, x1, 31.4))
            self.low_col.append((x0, 30.6, x1, 31.4))
        for sx in (23, 36.2):
            O.box(sx, 0, 27.5, sx + 0.8, 1.05, 31.4, SNOW, jit=6, far=90)
            self.col.append((sx, 27.5, sx + 0.8, 31.4))
            self.low_col.append((sx, 27.5, sx + 0.8, 31.4))
        for (hx, hz) in PEN_HOLES:
            O.sphere((hx, -0.15, hz - 0.7), 0.95, SNOW, lat=4, lon=8, half=True, jit=6, far=80)
            O.poly([(hx - 0.55, 0.03, hz - 0.35), (hx + 0.55, 0.03, hz - 0.35), (hx + 0.55, 0.03, hz + 0.35), (hx - 0.55, 0.03, hz + 0.35)],
                   (70, 85, 120), normal=(0, 1, 0), bias=998, far=60)
        for fxp in (23.4, 36.6):
            O.box(fxp - 0.04, 1.05, 31.0, fxp + 0.04, 2.6, 31.08, (60, 40, 30))
            O.poly([(fxp, 2.6, 31.04), (fxp, 2.1, 31.04), (fxp + 0.8, 2.35, 31.04)], (220, 30, 40), two=True)
        self.labels.append({"pos": (fx, 2.2, 31.0), "text": "Fuerte de nieve", "col": (220, 240, 255), "where": "out", "maxd": 30, "size": 24})
        self.reserved.append((fx, 37, 11))
        # sitio del trineo de Santa (el trineo se dibuja aparte)
        self.reserved.append((13, -6, 7))

    def _track(self):
        O = self.G["out"]
        cx, cz = TRACK_C

        def P(r, a, y):
            return (cx + math.sin(a) * r, y, cz + math.cos(a) * r)

        N = 128
        for i in range(N):
            a0, a1 = i / N * 2 * math.pi, (i + 1) / N * 2 * math.pi
            am = (a0 + a1) / 2
            O.poly([P(TRACK_R - 1.05, am - 0.006, 0.03), P(TRACK_R + 1.05, am - 0.006, 0.03), P(TRACK_R + 1.05, am + 0.006, 0.03), P(TRACK_R - 1.05, am + 0.006, 0.03)],
                   (95, 65, 40), normal=(0, 1, 0), bias=998, far=55)
            for rr in (TRACK_R - 0.72, TRACK_R + 0.72):
                O.poly([P(rr - 0.06, a0, 0.12), P(rr + 0.06, a0, 0.12), P(rr + 0.06, a1, 0.12), P(rr - 0.06, a1, 0.12)],
                       (165, 165, 180), normal=(0, 1, 0), bias=997, far=70)
        r0, r1, h = PLAT_R0, PLAT_R1, 0.45
        segs = 8
        for ac, nm in zip(STOPS, STOP_NAMES):
            for i in range(segs):
                a0 = ac - PLAT_A + 2 * PLAT_A * i / segs
                a1 = ac - PLAT_A + 2 * PLAT_A * (i + 1) / segs
                am = (a0 + a1) / 2
                O.poly([P(r0, a0, h), P(r1, a0, h), P(r1, a1, h), P(r0, a1, h)], (150, 150, 162) if i % 2 else (140, 140, 152), normal=(0, 1, 0), bias=500, far=120)
                O.poly([P(r1 - 0.25, a0, h + 0.005), P(r1, a0, h + 0.005), P(r1, a1, h + 0.005), P(r1 - 0.25, a1, h + 0.005)], (240, 200, 60), normal=(0, 1, 0), bias=499, far=60)
                O.poly([P(r1, a0, 0), P(r1, a1, 0), P(r1, a1, h), P(r1, a0, h)], (110, 110, 120), normal=(math.sin(am), 0, math.cos(am)), far=100)
                O.poly([P(r0, a0, 0), P(r0, a1, 0), P(r0, a1, h), P(r0, a0, h)], (110, 110, 120), normal=(-math.sin(am), 0, -math.cos(am)), far=100)
            for sgn in (-1, 1):
                a = ac + sgn * PLAT_A
                O.poly([P(r0, a, 0), P(r1, a, 0), P(r1, a, h), P(r0, a, h)], (110, 110, 120), normal=(sgn * math.cos(a), 0, -sgn * math.sin(a)), far=100)
            for a in (ac - 0.15, ac + 0.15):
                self.lamp(cx + math.sin(a) * 45.0, cz + math.cos(a) * 45.0, y0=h)
            # cartel de la estación
            sx_, sz_ = cx + math.sin(ac - 0.10) * 44.9, cz + math.cos(ac - 0.10) * 44.9
            O.box(sx_ - 0.06, h, sz_ - 0.06, sx_ + 0.06, h + 2.4, sz_ + 0.06, (60, 40, 30), far=70)
            self.col.append((sx_ - 0.1, sz_ - 0.1, sx_ + 0.1, sz_ + 0.1))
            self.labels.append({"pos": (sx_, h + 2.6, sz_), "text": nm, "col": (255, 240, 180), "where": "out", "maxd": 26, "size": 24})
            self.labels.append({"pos": (cx + math.sin(ac + 0.08) * 45.6, 2.4, cz + math.cos(ac + 0.08) * 45.6), "text": "Andén - sube al tren", "col": (230, 230, 255), "where": "out", "maxd": 14, "size": 20})
            if ac:
                self.bench(cx + math.sin(ac + 0.04) * 45.2, cz + math.cos(ac + 0.04) * 45.2, ac)
                # tejadillo del apeadero
                X = XGeo(O, (cx + math.sin(ac) * 45.0, h, cz + math.cos(ac) * 45.0), ac + math.pi / 2)
                for px_ in (-1.8, 1.8):
                    for pz_ in (-0.7, 0.7):
                        X.box(px_ - 0.06, 0, pz_ - 0.06, px_ + 0.06, 2.6, pz_ + 0.06, (110, 70, 40), far=70)
                X.box(-2.1, 2.6, -1.0, 2.1, 2.75, 1.0, (150, 40, 40), far=110)
                X.box(-2.1, 2.75, -1.0, 2.1, 2.9, 1.0, SNOW, far=110)
        self.map_rects.append(("track",))

    def _stable(self, cx, cz):
        O = self.G["out"]
        X = XGeo(O, (cx, 0, cz), -math.pi / 2)
        w, d, wh, rh = 8.0, 6.0, 3.2, 5.0
        hw, hd = w / 2, d / 2
        k = (rh - wh) / hw
        wood = (130, 45, 35)
        X.box(-hw, 0, -hd, hw, wh, -hd + 0.25, wood, sub=2.5, far=110)
        X.box(-hw, 0, -hd, -hw + 0.25, wh, hd, wood, sub=2.5, far=110)
        X.box(hw - 0.25, 0, -hd, hw, wh, hd, wood, sub=2.5, far=110)
        for z in (hd, -hd):
            X.poly([(-hw, wh, z), (0, wh, z), (0, rh, z)], wood, two=True, far=110)
            X.poly([(0, wh, z), (hw, wh, z), (0, rh, z)], wood, two=True, far=110)
        X.box(-hw, wh - 0.3, hd - 0.2, hw, wh, hd, WHITE, far=80)
        e, ez = hw + 0.5, hd + 0.5
        yE = rh - k * e
        X.quad_sub((-e, yE + 0.2, -ez), (-e, yE + 0.2, ez), (0, rh + 0.2, ez), (0, rh + 0.2, -ez), SNOW, 3.0, normal=(-k, 1, 0), far=140)
        X.quad_sub((e, yE + 0.2, -ez), (0, rh + 0.2, -ez), (0, rh + 0.2, ez), (e, yE + 0.2, ez), SNOW, 3.0, normal=(k, 1, 0), far=140)
        X.quad_sub((-e, yE, -ez), (0, rh, -ez), (0, rh, ez), (-e, yE, ez), (90, 60, 40), 3.0, normal=(k, -1, 0), far=60)
        X.quad_sub((e, yE, -ez), (e, yE, ez), (0, rh, ez), (0, rh, -ez), (90, 60, 40), 3.0, normal=(-k, -1, 0), far=60)
        for sx in (-1.4, 1.4):
            X.box(sx - 0.08, 0, -hd, sx + 0.08, 1.3, -0.5, (100, 65, 40), far=60)
        for (hx, hz) in ((-2.9, -2.3), (0.0, -2.3), (2.9, -2.3)):
            X.box(hx - 0.6, 0, hz - 0.3, hx + 0.6, 0.6, hz + 0.3, (220, 190, 90), jit=8, far=60)
        for (rx, rc, nm) in ((0.0, (140, 95, 60), "Relámpago"),):
            reindeer_geo(XGeo(X, (rx, 0, -0.6), 0.0), rc)
            self.labels.append({"pos": tuple(X.x((rx, 3.0, -0.6))), "text": nm, "col": (255, 235, 200), "where": "out", "maxd": 12, "size": 20})
            self.col.append(X.rect(rx - 0.4, -1.4, rx + 0.4, 0.6))
        self.labels.append({"pos": tuple(X.x((0, wh - 0.15, hd + 0.2))), "text": "ESTABLO DE LOS RENOS", "col": (255, 235, 170), "where": "out", "maxd": 35, "size": 24})
        self.col.append(X.rect(-hw, -hd, hw, -hd + 0.25))
        self.col.append(X.rect(-hw, -hd, -hw + 0.25, hd))
        self.col.append(X.rect(hw - 0.25, -hd, hw, hd))
        rect = X.rect(-hw, -hd, hw, hd)
        self.map_rects.append(rect + ((130, 45, 35),))
        self.reserved.append((cx, cz, 8))
        self.glows_out.append((tuple(X.x((0, 2.5, 0))), 3.0, (90, 60, 20)))
        for i, xx in enumerate(np.linspace(-hw, hw, 14)):
            self.out_spr.add(X.x((xx, wh + 0.05, hd + 0.1)), 0.07, LIGHT_COLS[i % 5], blink=i * 1.4)

    def _trees(self):
        O, rng = self.G["out"], self.rng
        pine(O, self.out_spr, -10.5, 1.0, 1.6, lights=40, rng=rng)
        self.col.append((-11.2, 0.3, -9.8, 1.7))
        self.reserved.append((-10.5, 1.0, 3))
        self.tree_pos = []

        def free(x, z, s):
            if not (-BOUND + 2 < x < BOUND - 2 and -BOUND + 2 < z < BOUND - 2):
                return False
            if abs(x) < 5 and -8 < z < 56:
                return False
            r, _ = track_polar(x, z)
            if 42.5 < r < 53.5:
                return False
            for (a, b, rr) in self.reserved:
                if (x - a) ** 2 + (z - b) ** 2 < (rr + s) ** 2:
                    return False
            for (a, b, _) in self.tree_pos:
                if (x - a) ** 2 + (z - b) ** 2 < 20:
                    return False
            return True

        tries = 0
        while len(self.tree_pos) < 24 and tries < 5000:
            tries += 1
            x, z = rng.uniform(-40, 40), rng.uniform(-30, 55)
            s = rng.uniform(1.0, 1.6)
            if track_polar(x, z)[0] < 42 and free(x, z, 2.5):
                self.tree_pos.append((x, z, s))
        tries = 0
        while len(self.tree_pos) < 24 + 60 and tries < 8000:
            tries += 1
            x, z = rng.uniform(-BOUND, BOUND), rng.uniform(-BOUND, BOUND)
            s = rng.uniform(1.1, 2.0)
            if track_polar(x, z)[0] > 54 and free(x, z, 1.5):
                self.tree_pos.append((x, z, s))
        for (x, z, s) in self.tree_pos:
            pine(O, self.out_spr, x, z, s, rng=rng, skirt=False)
            self.col.append((x - 0.4 * s, z - 0.4 * s, x + 0.4 * s, z + 0.4 * s))


# =============================================================================
#  Gente, renos, tren
# =============================================================================
class NPC:
    def __init__(self, key, name, mesh, pos, face=0.0, path=None, speed=1.2, portrait="elf", height=1.8, lines=None):
        self.key, self.name, self.mesh = key, name, mesh
        self.x, self.z = pos
        self.yaw = face
        self.base_face = face
        self.path = path
        self.wi = 0
        self.speed = speed
        self.portrait = portrait
        self.height = height
        self.hop = 0.0
        self.lines = lines or []
        self.li = 0

    def update(self, dt, px, pz, talking):
        d = math.hypot(px - self.x, pz - self.z)
        if talking or d < 3.2:
            self.yaw = angle_lerp(self.yaw, math.atan2(px - self.x, pz - self.z), min(1, dt * 6))
        elif self.path:
            tx, tz = self.path[self.wi]
            dx, dz = tx - self.x, tz - self.z
            dd = math.hypot(dx, dz)
            if dd < 0.3:
                self.wi = (self.wi + 1) % len(self.path)
            else:
                st = min(dd, self.speed * dt)
                self.x += dx / dd * st
                self.z += dz / dd * st
                self.yaw = angle_lerp(self.yaw, math.atan2(dx, dz), min(1, dt * 5))
        else:
            self.yaw = angle_lerp(self.yaw, self.base_face, min(1, dt * 2))
        self.hop = max(0.0, self.hop - dt)

    def moving(self, px, pz):
        return bool(self.path) and math.hypot(px - self.x, pz - self.z) >= 3.2

    def mesh_now(self, t, px, pz):
        bob = abs(math.sin(t * 7 + self.x)) * 0.05 if self.moving(px, pz) else abs(math.sin(t * 2 + self.z)) * 0.015
        jump = math.sin(self.hop / 0.6 * math.pi) * 0.4 if self.hop > 0 else 0
        return self.mesh.transformed(self.yaw, (self.x, floor_h(self.x, self.z) + bob + jump, self.z))


def circle_path(cx, cz, r, n=16, start=0.0, reverse=False):
    pts = [(cx + math.sin(start + 2 * math.pi * i / n) * r, cz + math.cos(start + 2 * math.pi * i / n) * r) for i in range(n)]
    return pts[::-1] if reverse else pts


class Train:
    CARS = ["loco", "tender", "gifts_a", "passenger", "gifts_b", "caboose"]
    LENS = {"loco": 6.0, "tender": 3.4, "gifts_a": 4.6, "passenger": 5.0, "gifts_b": 4.6, "caboose": 3.8}

    def __init__(self):
        self.meshes = {
            "loco": mesh_from(loco_geo), "tender": mesh_from(tender_geo),
            "gifts_a": mesh_from(wagon_geo, (40, 120, 60), [(200, 30, 40), GOLD, (50, 110, 220), WHITE, (170, 60, 200), (200, 30, 40)]),
            "passenger": mesh_from(passenger_geo),
            "gifts_b": mesh_from(wagon_geo, (50, 90, 170), [GOLD, (200, 30, 40), (40, 150, 70), (230, 120, 40), WHITE, GOLD]),
            "caboose": mesh_from(caboose_geo),
        }
        self.offs = {}
        acc = 0.0
        for i, c in enumerate(self.CARS):
            if i > 0:
                acc += self.LENS[self.CARS[i - 1]] / 2 + 0.6 + self.LENS[c] / 2
            self.offs[c] = acc
        self.L = 2 * math.pi * TRACK_R
        self.stops = [self.offs["passenger"] + a * TRACK_R for a in STOPS]
        self.s = self.stops[0]
        self.depart_s = self.s
        self.at = 0
        self.v = 0.0
        self.state = "stop"
        self.timer = 6.0
        self.vmax = 8.0
        self.just_left = False

    def next_stop(self):
        best = None
        for i, sk in enumerate(self.stops):
            d = (sk - self.s) % self.L
            if (self.s - self.depart_s) % self.L < 3 and i == self.at:
                continue
            if best is None or d < best[0]:
                best = (d, i)
        return best

    def velocity(self):
        x, z, yaw = self.car_pose("passenger")
        return np.array([math.sin(yaw) * self.v, 0.0, math.cos(yaw) * self.v])

    def car_pose(self, c):
        th = (self.s - self.offs[c]) / TRACK_R
        x = TRACK_C[0] + math.sin(th) * TRACK_R
        z = TRACK_C[1] + math.cos(th) * TRACK_R
        yaw = math.atan2(math.cos(th), -math.sin(th))
        return x, z, yaw

    def update(self, dt):
        self.just_left = False
        if self.state == "stop":
            self.timer -= dt
            if self.timer <= 0:
                self.state = "run"
                self.just_left = True
                self.depart_s = self.s
            return
        dist, idx = self.next_stop()
        brake = self.v * self.v / (2 * 1.6) + 0.05
        if dist < brake:
            self.v = max(0.6, self.v - 1.6 * dt)
            if dist <= 0.15:
                self.s = self.stops[idx]
                self.at = idx
                self.v = 0
                self.state = "stop"
                self.timer = 10.0 if idx == 0 else 8.0
                return
        else:
            self.v = min(self.vmax, self.v + 1.2 * dt)
        self.s += min(self.v * dt, max(dist, 0.01) if dist < 1 else self.v * dt)

    def meshes_now(self):
        out = []
        for c in self.CARS:
            x, z, yaw = self.car_pose(c)
            out.append(self.meshes[c].transformed(yaw, (x, 0, z)))
        return out

    def blocks(self, x, z, r=0.35):
        for c in self.CARS:
            cx, cz, yaw = self.car_pose(c)
            if (x - cx) ** 2 + (z - cz) ** 2 > 40:
                continue
            co, si = math.cos(yaw), math.sin(yaw)
            wx, wz = x - cx, z - cz
            lx = wx * co - wz * si
            lz = wx * si + wz * co
            if abs(lx) < 1.05 + r and abs(lz) < self.LENS[c] / 2 + r:
                return True
        return False

    def seat(self):
        return self.car_pose("passenger")

    def lamp_pos(self):
        x, z, yaw = self.car_pose("loco")
        return (x + math.sin(yaw) * 2.9, 1.45, z + math.cos(yaw) * 2.9)

    def stack_pos(self):
        x, z, yaw = self.car_pose("loco")
        return (x + math.sin(yaw) * 2.0, 3.3, z + math.cos(yaw) * 2.0)


# =============================================================================
#  Diálogos
# =============================================================================
class Dialog:
    def __init__(self, audio):
        self.audio = audio
        self.lines = []
        self.i = 0
        self.chars = 0.0
        self.on_end = None
        self.speaker = ""
        self.portrait = "elf"
        self.who = None

    @property
    def active(self):
        return self.i < len(self.lines)

    def start(self, lines, on_end=None, speaker="Chispa", portrait="elf"):
        self.lines = list(lines)
        self.i = 0
        self.chars = 0.0
        self.on_end = on_end
        self.speaker = speaker
        self.portrait = portrait

    def update(self, dt):
        if self.active:
            before = int(self.chars)
            self.chars += dt * 50
            if int(self.chars) // 4 != before // 4 and int(self.chars) < len(self.lines[self.i]):
                self.audio.play("talk")

    def advance(self):
        if not self.active:
            return
        if self.chars < len(self.lines[self.i]):
            self.chars = len(self.lines[self.i])
            return
        self.i += 1
        self.chars = 0
        if not self.active and self.on_end:
            cb, self.on_end = self.on_end, None
            cb()

    def draw(self, surf, t):
        if not self.active:
            return
        r = pygame.Rect(70, H - 192, W - 140, 168)
        panel(surf, r, (14, 44, 30), 232, (240, 205, 115), radius=20)
        # retrato con aro dorado
        cx, cy = r.x + 88, r.y + 86
        pygame.draw.circle(surf, (240, 205, 115), (cx, cy), 66)
        pygame.draw.circle(surf, (30, 90, 60), (cx, cy), 61)
        pygame.draw.circle(surf, (45, 120, 80), (cx, cy - 6), 52)
        draw_face(surf, cx, cy + 8, 48, self.portrait, blink=(t % 3.5) < 0.12)
        # pestaña con el nombre
        nimg = text_img(self.speaker, 26, (60, 30, 10), True)
        tab = pygame.Rect(r.x + 168, r.y - 18, nimg.get_width() + 34, 36)
        pygame.draw.rect(surf, (150, 95, 30), tab.move(0, 3), border_radius=12)
        pygame.draw.rect(surf, (250, 215, 120), tab, border_radius=12)
        surf.blit(nimg, nimg.get_rect(center=tab.center))
        s = self.lines[self.i][: int(self.chars)]
        for k, ln in enumerate(wrap(s, 29, r.w - 230)):
            text(surf, ln, 29, (255, 255, 255), (r.x + 172, r.y + 30 + k * 31), anchor="topleft")
        # puntitos de progreso
        n = len(self.lines)
        for k in range(n):
            pygame.draw.circle(surf, (250, 215, 120) if k <= self.i else (70, 100, 80), (r.x + 172 + k * 16, r.bottom - 18), 4)
        if self.chars >= len(self.lines[self.i]) and int(t * 2.5) % 2 == 0:
            ax_, ay_ = r.right - 30, r.bottom - 22
            pygame.draw.polygon(surf, (250, 215, 120), [(ax_ - 8, ay_ - 8), (ax_ + 8, ay_), (ax_ - 8, ay_ + 8)])
            text(surf, "ESPACIO", 18, (230, 230, 200), (ax_ - 16, ay_), anchor="midright", shadow=False)


# =============================================================================
#  Textos de la historia
# =============================================================================
QUESTS = {
    "regalos": "Regalos bajo el árbol",
    "tren": "Reparto desde el tren",
    "cartas": "Cartas para el pueblo",
    "reno": "El reno perdido",
    "nieve": "Guerra de bolas de nieve",
}
Q_GIVER = {"regalos": "santa", "tren": "maquinista", "cartas": "cartero", "reno": "pastora", "nieve": "ventisca"}
NQ = len(QUESTS)
LETTER_TO = {"claus": "la Sra. Claus", "jefe": "el Jefe de estación", "patinador": "Lucas el patinador", "pastora": "la pastora Nieves"}
INTRO_LINES = [
    "¡Hola, Elfi! ¡Qué bien que ya estás aquí! Soy Chispa y hoy me toca cuidar del Taller de Santa.",
    "Mañana es 25 de diciembre y todo el pueblo anda de cabeza... ¡y a Papá Noel le ha pasado algo terrible!",
    "Puedes entrar en las casas, probar los puestos de comida, subir al tren, montar en Trueno el reno... y con la N se hace de día o de noche.",
    "Pero lo primero es lo primero: ve a hablar con Papá Noel. Está junto a su trineo, al lado del establo de los renos.",
    "Él te contará lo que ha pasado. ¡Y cuando termines, ven a verme: te guardo una sorpresa!",
]
SANTA_BRIEF = [
    "¡Jo, jo, jo! ¡Elfi! Así que Chispa te ha mandado a verme. ¡Menos mal que has venido!",
    "Anoche una ventisca volcó el vagón de los regalos y el viento los esparció por todo el pueblo.",
    "Necesito que encuentres los {ng} regalos y los dejes bajo el gran árbol de la plaza. Sin regalos bajo el árbol... ¡no hay Navidad!",
    "{nl} son juguetes de mi lista (pulsa TAB para verla): unos están en las casas, otros en los puestos de comida y otros perdidos por ahí.",
    "Los otros {nq}: los vecinos con una exclamación dorada encima necesitan ayuda. Si les echas una mano, te darán un regalo para el árbol.",
    "Busca bien: mira en cada rincón, entra en las casas y pregunta a los vecinos. Cuando estén todos bajo el árbol, vuelve a contármelo.",
]
FINAL_LINES = [
    "¿Ya están todos? ¡Jo, jo, jo! ¡Pero si el árbol está precioso, lleno de regalos!",
    "Mi lista completa, los sacos del tren llenos, las cartas entregadas, Copito en casa y los pingüinos bien lejos de mis galletas.",
    "¡Gracias a ti, Elfi, mañana todos los niños del mundo tendrán su regalo! Mira al cielo... ¡nos vamos!",
]
QUEST_GIFTS = {   # regalo que te dan los vecinos al terminar cada misión
    "tren": ("Regalo de Humo", "ayuda a Humo el maquinista (estación)", (40, 110, 200)),
    "cartas": ("Regalo de Ramón", "ayuda a Ramón el cartero (Correos)", (200, 40, 50)),
    "reno": ("Regalo de Nieves", "ayuda a la pastora Nieves (establo)", (40, 150, 80)),
    "nieve": ("Regalo de Ventisca", "ayuda a Ventisca (fuerte de nieve)", (150, 70, 190)),
}
NEED_SANTA = ["¡Hola! ¿Has hablado ya con Papá Noel? Te está buscando: está junto a su trineo, al lado del establo de los renos."]
WALKER_LINES = [
    ["¡Felices fiestas! ¿Has visto qué grande está el árbol de la plaza este año?"],
    ["Dicen que la Sra. Claus ha hecho galletas de jengibre. ¡Huele en todo el pueblo!"],
    ["El tren lleva los regalos de un lado a otro del pueblo. ¡Tuuu, tuuu!"],
    ["¡Cuidado con las bolas de nieve! Aquí todo el mundo tiene buena puntería."],
    ["¿Sabías que el bosque está al otro lado de las vías? Allí hay muchos pinos... y a veces algún reno despistado."],
    ["¿Has probado los churros de Azúcar? Dicen que dan energía para correr por todo el pueblo."],
    ["Trueno, el reno del establo, se deja montar si le pides permiso con educación. ¡Pulsa E a su lado!"],
]
ITEM_HINTS = {   # pistas vagas: ¡hay que buscar!
    "osito": "donde viven los elfos", "tren": "rodeado de otros juguetes", "muneca": "entre hilos y telas",
    "cajamusica": "donde huele a pan recién hecho", "pelota": "donde sirven algo calentito", "cometa": "donde algo cruje al fuego",
    "libro": "donde todo es dulce", "patines": "donde se resbala mucho", "guitarra": "entre muchos pinos, lejos del centro",
    "tambor": "muy cerca de Chispa",
}
MORNING_QUESTS = {
    "abrir": "Abre tus regalos",
    "vecinos": "Felicita a los vecinos",
    "desayuno": "Desayuno de Navidad",
    "muneco": "Muñeco de nieve",
    "santa": "Buenos días, Papá Noel",
}
MORNING_INTRO = [
    "¡Buenos días, Elfi! ¡FELIZ NAVIDAD! ¿Has dormido bien? Yo casi no he pegado ojo de los nervios.",
    "Papá Noel ya ha vuelto de dar la vuelta al mundo... y esta noche ha dejado regalos bajo el árbol de la plaza. ¡Algunos llevan tu nombre!",
    "Hoy es día de fiesta: abre tus regalos, felicita la Navidad a los vecinos, desayuna algo calentito y... ¡hagamos un muñeco de nieve!",
    "Ah, y Papá Noel está junto a su trineo, muerto de sueño. Pásate a darle los buenos días. (Pulsa M para verlo todo en el mapa.)",
]
MORNING_END = [
    "¡Qué mañana de Navidad tan bonita, Elfi!",
    "Regalos abiertos, el pueblo felicitado, la barriga llena y un muñeco de nieve precioso en la plaza.",
    "Ahora el pueblo entero es tuyo: pasea, monta en Trueno o vuela con el trineo. ¡Feliz Navidad, pequeña elfa!",
]
SANTA_MORNING = [
    "¡Jo... jo... jo! (bosteza) ¡Buenos días, Elfi! ¡Feliz Navidad!",
    "He dado la vuelta al mundo entero y todos los niños tienen su regalo. ¡Y eso ha sido gracias a ti!",
    "Ahora voy a echarme una siestecita aquí mismo... que me la he ganado. ¡Disfruta del día!",
]
MORNING_LINES = {
    "claus": "¡Feliz Navidad, cielo! He hecho chocolate con churros para desayunar. ¡Pásate por los puestos!",
    "cartero": "¡Feliz Navidad, Elfi! Hoy no hay cartas que repartir... ¡solo abrazos!",
    "jefe": "¡Feliz Navidad! Hoy el tren va lleno de niños estrenando juguetes. ¡Tuuu, tuuu!",
    "maquinista": "¡Buenos días y feliz Navidad! He limpiado la locomotora para el paseo de Navidad.",
    "pastora": "¡Feliz Navidad! Los renos están agotados de volar toda la noche. Copito no se separa de Rodolfo.",
    "ventisca": "¡Feliz Navidad! Los pingüinos han venido a pedir perdón... y a jugar con la nieve nueva.",
    "patinador": "¡Feliz Navidad! ¡Mira, patines nuevos! Papá Noel ha acertado de lleno.",
}
MORNING_GENERIC = [
    "¡Buenos días, Elfi! ¡Feliz Navidad! ¿Qué te ha traído Papá Noel?",
    "¡Feliz Navidad! Esta mañana el pueblo huele a chocolate y a galletas recién hechas.",
    "¡Felices fiestas! He abierto mis regalos en pijama... ¡y aún llevo las zapatillas!",
    "¡Feliz Navidad, Elfi! Dicen que vas a hacer un muñeco de nieve en la plaza. ¡Qué ganas de verlo!",
]
MORNING_GIFTS = [
    "¡Una bola de nieve de cristal con el Taller de Santa dentro! Si la agitas, nieva...",
    "¡Un gorro de lana con cascabel! Tilín, tilín...",
    "¡Una bufanda dorada tejida por la Sra. Claus! Elfi se la pone ahora mismo.",
]
HIT_LINES = ["¡Eh! ¡Que me has dado!", "¡Jajaja, buena puntería!", "¡Esta me la pagas!", "¡Brrr, qué fría!", "¡Guerra de bolas!"]


# =============================================================================
#  Cielo
# =============================================================================
CLOUDS = []
_rc = random.Random(5)
for _i in range(14):
    _a = _rc.uniform(0, 2 * math.pi)
    _e = _rc.uniform(0.12, 0.42)
    CLOUDS.append((np.array([math.sin(_a) * math.cos(_e), math.sin(_e), math.cos(_a) * math.cos(_e)]),
                   [(_rc.uniform(-0.09, 0.09), _rc.uniform(-0.015, 0.02), _rc.uniform(0.035, 0.06)) for _ in range(5)]))


def draw_sky(surf, cam, sky_tall, stars_dir, t, sky_day=None, day=0.0, fog=FOG):
    horizon = HH + FOCAL * math.tan(clamp(cam.pitch, -1.3, 1.3))
    y0 = int(horizon - sky_tall.get_height() + 400)
    if day < 0.99 or sky_day is None:
        surf.blit(sky_tall, (0, y0))
    if sky_day is not None and day > 0.01:
        if day < 0.99:
            sky_day.set_alpha(int(255 * day))
        surf.blit(sky_day, (0, y0))
        sky_day.set_alpha(None)
    if horizon + 399 < H:
        surf.fill(fog, (0, int(horizon + 399), W, H))
    night = 1.0 - day
    cy, sy = math.cos(cam.yaw), math.sin(cam.yaw)
    cp, sp = math.cos(cam.pitch), math.sin(cam.pitch)

    def proj_dirs(d):
        x = d[..., 0] * cy - d[..., 2] * sy
        z0 = d[..., 0] * sy + d[..., 2] * cy
        y = d[..., 1] * cp - z0 * sp
        z = d[..., 1] * sp + z0 * cp
        return x, y, z

    if day > 0.2:
        # sol y nubes
        sun = np.array([0.55, 0.5, 0.67])
        sun /= np.linalg.norm(sun)
        x, y, z = proj_dirs(sun)
        if z > 0.1:
            sx_, sy_ = HW + x / z * FOCAL, HH - y / z * FOCAL
            k = clamp((day - 0.2) / 0.6, 0, 1)
            glow(surf, sx_, sy_, 160, (int(90 * k), int(80 * k), int(40 * k)))
            pygame.draw.circle(surf, lerpc((200, 160, 120), (255, 248, 215), k), (int(sx_), int(sy_)), 30)
        ccol = lerpc((90, 110, 150), (250, 252, 255), clamp((day - 0.2) / 0.6, 0, 1))
        cshadow = lerpc((70, 85, 125), (215, 225, 240), clamp((day - 0.2) / 0.6, 0, 1))
        for d0, puffs in CLOUDS:
            x, y, z = proj_dirs(d0)
            if z < 0.2:
                continue
            cx_, cy_ = HW + x / z * FOCAL, HH - y / z * FOCAL
            if not (-300 < cx_ < W + 300 and -200 < cy_ < H):
                continue
            for (ox, oy, rr) in puffs:
                pygame.draw.circle(surf, cshadow, (int(cx_ + ox * FOCAL), int(cy_ - oy * FOCAL + 6)), int(rr * FOCAL))
            for (ox, oy, rr) in puffs:
                pygame.draw.circle(surf, ccol, (int(cx_ + ox * FOCAL), int(cy_ - oy * FOCAL)), int(rr * FOCAL))
    if night < 0.08:
        return
    x, y, z = proj_dirs(stars_dir)
    ok = z > 0.05
    sx = (HW + x[ok] / z[ok] * FOCAL).astype(int)
    syy = (HH - y[ok] / z[ok] * FOCAL).astype(int)
    tw = (np.sin(t * 2 + np.arange(len(stars_dir))[ok]) * 60 + 190) * night
    for a, b, c in zip(sx.tolist(), syy.tolist(), tw.astype(int).tolist()):
        if 0 <= a < W and 0 <= b < H:
            surf.fill((c, c, min(255, c + 20)), (a, b, 2, 2))
    # aurora boreal: una cinta de luz verde
    n = 40
    i = np.arange(n)
    a = -1.6 + i * 0.08
    lo = np.column_stack([np.sin(a) * 0.9, 0.42 + 0.08 * np.sin(i * 0.5 + t * 0.4), np.cos(a) * 0.9 - 0.2])
    hi = lo + np.column_stack([np.zeros(n), 0.16 + 0.05 * np.sin(i * 0.7 + t), np.zeros(n)])
    xl, yl, zl = proj_dirs(lo)
    xh, yh, zh = proj_dirs(hi)
    quads = []
    for k in range(n - 1):
        if min(zl[k], zl[k + 1], zh[k], zh[k + 1]) < 0.1:
            continue
        q = [(HW + xl[k] / zl[k] * FOCAL, HH - yl[k] / zl[k] * FOCAL), (HW + xl[k + 1] / zl[k + 1] * FOCAL, HH - yl[k + 1] / zl[k + 1] * FOCAL),
             (HW + xh[k + 1] / zh[k + 1] * FOCAL, HH - yh[k + 1] / zh[k + 1] * FOCAL), (HW + xh[k] / zh[k] * FOCAL, HH - yh[k] / zh[k] * FOCAL)]
        if max(p[0] for p in q) < 0 or min(p[0] for p in q) > W or max(p[1] for p in q) < 0:
            continue
        quads.append((k, q))
    if quads:
        layer = pygame.Surface((W, H))
        layer.fill((0, 0, 0))
        for k, q in quads:
            kk = 0.5 + 0.5 * math.sin(k * 0.4 + t * 0.8)
            pygame.draw.polygon(layer, (int((15 + 20 * kk) * night), int((70 + 50 * kk) * night), int((45 + 30 * (1 - kk)) * night)), q)
        surf.blit(layer, (0, 0), special_flags=pygame.BLEND_ADD)
    moon = np.array([-0.45, 0.42, -1.0])
    moon /= np.linalg.norm(moon)
    x, y, z = proj_dirs(moon)
    if z > 0.1 and night > 0.35:
        mx, my = HW + x / z * FOCAL, HH - y / z * FOCAL
        glow(surf, mx, my, 130, (int(55 * night), int(55 * night), int(45 * night)))
        pygame.draw.circle(surf, (245, 240, 210), (int(mx), int(my)), 34)
        pygame.draw.circle(surf, (225, 220, 190), (int(mx - 9), int(my - 6)), 7)
        pygame.draw.circle(surf, (225, 220, 190), (int(mx + 11), int(my + 9)), 5)


# =============================================================================
#  EL JUEGO 3D
# =============================================================================
LETTER_LINES = ["Feliz Navidad, preciosa,", "espero darte mucho amor", "y felicidad", "estas Navidades,", "te amo.", "Arypani"]


def make_letter_paper(w, h):
    pap = pygame.Surface((w, h), pygame.SRCALPHA)
    # borde de bastón de caramelo (rayas rojas y blancas)
    band = pygame.Surface((w, h), pygame.SRCALPHA)
    band.fill((250, 250, 250, 255))
    for k in range(-h, w + h, 22):
        pygame.draw.polygon(band, (200, 30, 45), [(k, 0), (k + 11, 0), (k + 11 + h, h), (k + h, h)])
    mask = pygame.Surface((w, h), pygame.SRCALPHA)
    pygame.draw.rect(mask, (255, 255, 255, 255), mask.get_rect(), border_radius=20)
    pygame.draw.rect(mask, (0, 0, 0, 0), mask.get_rect().inflate(-26, -26), border_radius=12)
    band.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
    pygame.draw.rect(pap, (252, 247, 232), pap.get_rect().inflate(-20, -20), border_radius=14)
    # copos de nieve muy suaves de fondo
    rr = random.Random(25)
    for _ in range(26):
        fx, fy, fs = rr.uniform(40, w - 40), rr.uniform(60, h - 40), rr.uniform(6, 13)
        for a in range(6):
            an = a * math.pi / 3
            pygame.draw.line(pap, (226, 232, 242), (fx, fy), (fx + math.cos(an) * fs, fy + math.sin(an) * fs), 2)
    for y in range(96, h - 50, 46):
        pygame.draw.line(pap, (236, 226, 206), (56, y), (w - 56, y), 1)
    pap.blit(band, (0, 0))
    pygame.draw.rect(pap, (40, 130, 70), pap.get_rect().inflate(-36, -36), 2, border_radius=10)

    def leaf(cx, cy, dx, dy, L):
        px_, py_ = -dy, dx
        pts = [(cx, cy), (cx + dx * L * 0.5 + px_ * L * 0.3, cy + dy * L * 0.5 + py_ * L * 0.3), (cx + dx * L, cy + dy * L),
               (cx + dx * L * 0.5 - px_ * L * 0.3, cy + dy * L * 0.5 - py_ * L * 0.3)]
        pygame.draw.polygon(pap, (40, 140, 70), pts)
        pygame.draw.line(pap, (25, 95, 45), (cx, cy), (cx + dx * L, cy + dy * L), 2)

    for (cx, cy, fx, fy) in ((40, 40, 1, 1), (40, h - 40, 1, -1), (w - 40, h - 40, -1, -1)):
        leaf(cx, cy, 0.93 * fx, 0.36 * fy, 46)
        leaf(cx, cy, 0.36 * fx, 0.93 * fy, 46)
        for (ox, oy) in ((0, 0), (9, -5), (-3, 9)):
            pygame.draw.circle(pap, (200, 25, 40), (int(cx + ox * fx), int(cy + oy * fy)), 7)
            pygame.draw.circle(pap, (255, 150, 150), (int(cx + ox * fx - 2), int(cy + oy * fy - 2)), 2)
    draw_star(pap, w / 2, 50, 18, (240, 190, 50), (160, 110, 20))
    # bolitas de Navidad colgando a los lados de la estrella
    for sx, col in ((-1, (40, 110, 200)), (1, (200, 30, 45))):
        bx = w / 2 + sx * 46
        pygame.draw.line(pap, (180, 150, 90), (bx, 24), (bx, 40), 1)
        pygame.draw.circle(pap, col, (int(bx), 48), 9)
        pygame.draw.circle(pap, (255, 255, 255), (int(bx - 3), 45), 2)
        pygame.draw.rect(pap, (220, 180, 60), R(bx - 3, 37, 6, 4))
    # sello de Papá Noel y matasellos
    stp = make_stamp(92, 112)
    pap.blit(stp, stp.get_rect(center=(w - 78, 84)))
    draw_postmark(pap, w - 150, 74, 30)
    # encabezado de la carta
    sz_ = 46
    while F(sz_, False, FONT_SCRIPT).size("Para mi pequeña elfa:")[0] > w - 280 and sz_ > 22:
        sz_ -= 2
    text(pap, "Para mi pequeña elfa:", sz_, (40, 120, 70), (64, 100), anchor="midleft", shadow=False, face=FONT_SCRIPT)
    return pap


def _pc_tree(surf, x, yb, hgt, col=(30, 110, 60), snow=True):
    w_ = hgt * 0.62
    for k in range(3):
        y0 = yb - hgt * (0.28 + k * 0.27)
        ww = w_ * (1 - k * 0.24)
        pts = [(x - ww / 2, y0 + hgt * 0.3), (x, y0 - hgt * 0.12), (x + ww / 2, y0 + hgt * 0.3)]
        pygame.draw.polygon(surf, col, pts)
        if snow:
            pygame.draw.polygon(surf, (248, 250, 255), [(x - ww * 0.16, y0 + hgt * 0.02), (x, y0 - hgt * 0.12), (x + ww * 0.16, y0 + hgt * 0.02)])
    pygame.draw.rect(surf, (100, 60, 35), R(x - hgt * 0.04, yb - hgt * 0.1, hgt * 0.08, hgt * 0.1))


def _pc_house(surf, x, yb, w_, h_, col, roof=(150, 40, 50)):
    body = R(x, yb - h_, w_, h_)
    pygame.draw.rect(surf, col, body)
    pygame.draw.rect(surf, tuple(int(c * 0.8) for c in col), body, 2)
    pygame.draw.polygon(surf, roof, [(x - 8, yb - h_), (x + w_ / 2, yb - h_ - h_ * 0.62), (x + w_ + 8, yb - h_)])
    pygame.draw.polygon(surf, (250, 252, 255), [(x - 10, yb - h_ + 2), (x + w_ / 2, yb - h_ - h_ * 0.62 - 3), (x + w_ + 10, yb - h_ + 2),
                                                 (x + w_ + 4, yb - h_ + 8), (x + w_ / 2, yb - h_ - h_ * 0.5), (x - 4, yb - h_ + 8)])
    win = R(x + w_ * 0.2, yb - h_ * 0.7, w_ * 0.26, h_ * 0.3)
    pygame.draw.rect(surf, (255, 214, 120), win)
    pygame.draw.line(surf, (190, 130, 60), win.midtop, win.midbottom, 1)
    pygame.draw.line(surf, (190, 130, 60), win.midleft, win.midright, 1)
    door = R(x + w_ * 0.58, yb - h_ * 0.55, w_ * 0.24, h_ * 0.55)
    pygame.draw.rect(surf, (110, 60, 40), door, border_top_left_radius=6, border_top_right_radius=6)
    pygame.draw.circle(surf, (40, 140, 70), (int(door.centerx), int(door.y - 1)), max(3, int(w_ * 0.07)), 2)
    cx_ = x + w_ * 0.74
    pygame.draw.rect(surf, (120, 70, 55), R(cx_, yb - h_ - h_ * 0.5, w_ * 0.12, h_ * 0.3))
    for k in range(4):
        pygame.draw.circle(surf, (255, 250, 245), (int(cx_ + w_ * 0.06 + k * 6), int(yb - h_ - h_ * 0.55 - k * 11)), 5 + k * 2)


def make_postcard_front(w, h):
    """Cara de la postal: el pueblo nevado la mañana de Navidad."""
    card = pygame.Surface((w, h), pygame.SRCALPHA)
    pygame.draw.rect(card, (252, 248, 238), card.get_rect(), border_radius=16)
    m = 20
    pw, ph = w - 2 * m, h - 2 * m
    pic = vgrad(pw, ph, [(0, (92, 132, 205)), (0.42, (196, 170, 210)), (0.66, (252, 196, 170)), (1, (255, 232, 205))])
    glow(pic, pw * 0.69, ph * 0.42, 220, (110, 80, 40))
    glow(pic, pw * 0.69, ph * 0.42, 110, (120, 90, 40))
    pygame.draw.circle(pic, (255, 238, 180), (int(pw * 0.69), int(ph * 0.42)), 38)
    # montañas
    for (x0, x1, top, col) in ((-60, 330, 0.3, (186, 176, 214)), (210, 620, 0.24, (172, 160, 205)), (520, pw + 80, 0.32, (190, 178, 216))):
        mx_ = (x0 + x1) / 2
        pygame.draw.polygon(pic, col, [(x0, ph * 0.72), (mx_, ph * top), (x1, ph * 0.72)])
        pygame.draw.polygon(pic, (248, 248, 255), [(mx_ - (x1 - x0) * 0.12, ph * (top + 0.09)), (mx_, ph * top), (mx_ + (x1 - x0) * 0.12, ph * (top + 0.09)),
                                                   (mx_ + (x1 - x0) * 0.05, ph * (top + 0.12)), (mx_ - (x1 - x0) * 0.04, ph * (top + 0.1))])
    # colinas de nieve
    pts = [(0, ph)] + [(x, ph * 0.7 + math.sin(x * 0.012) * 14) for x in range(0, pw + 20, 20)] + [(pw, ph)]
    pygame.draw.polygon(pic, (226, 232, 248), pts)
    for i in range(14):
        _pc_tree(pic, 18 + i * pw / 13.5, ph * 0.72 + math.sin(i * 1.7) * 6, 46 + (i * 37) % 22, (40, 100, 80))
    pts = [(0, ph)] + [(x, ph * 0.8 + math.sin(x * 0.008 + 1) * 12) for x in range(0, pw + 20, 20)] + [(pw, ph)]
    pygame.draw.polygon(pic, (246, 248, 255), pts)
    _pc_house(pic, pw * 0.08, ph * 0.86, 104, 72, (200, 50, 55))
    _pc_house(pic, pw * 0.27, ph * 0.84, 86, 62, (60, 140, 120), roof=(120, 40, 50))
    _pc_house(pic, pw * 0.82, ph * 0.87, 96, 68, (80, 90, 170))
    # gran árbol de Navidad
    tx, tb = pw * 0.56, ph * 0.93
    _pc_tree(pic, tx, tb, 220, (30, 120, 60))
    rr = random.Random(8)
    for k in range(22):
        lv = rr.random()
        yy = tb - 30 - lv * 160
        half = 70 * (1 - lv) + 8
        xx = tx + rr.uniform(-half, half) * 0.85
        c = rr.choice([(220, 40, 50), (250, 200, 60), (70, 130, 220), (250, 250, 250)])
        pygame.draw.circle(pic, c, (int(xx), int(yy)), 5)
        pygame.draw.circle(pic, (255, 255, 255), (int(xx - 1.5), int(yy - 1.5)), 1)
    draw_star(pic, tx, tb - 214, 17, (255, 215, 70), (170, 110, 20))
    for k, c in enumerate([(200, 40, 50), (40, 110, 200), (40, 150, 80), (230, 170, 40)]):
        gx = tx - 60 + k * 32
        draw_gift(pic, gx, tb - 26, 26, 22, c)
    # muñeco de nieve
    sx_, sb = pw * 0.39, ph * 0.95
    for r_, dy in ((26, 26), (19, 64), (14, 92)):
        pygame.draw.circle(pic, (250, 251, 255), (int(sx_), int(sb - dy)), r_)
        pygame.draw.circle(pic, (215, 222, 240), (int(sx_), int(sb - dy)), r_, 2)
    pygame.draw.polygon(pic, (240, 120, 30), [(sx_ + 2, sb - 94), (sx_ + 20, sb - 91), (sx_ + 2, sb - 89)])
    for ex in (-5, 5):
        pygame.draw.circle(pic, (30, 30, 35), (int(sx_ + ex), int(sb - 97)), 2)
    pygame.draw.rect(pic, (35, 35, 40), R(sx_ - 11, sb - 122, 22, 18))
    pygame.draw.rect(pic, (35, 35, 40), R(sx_ - 17, sb - 106, 34, 4))
    pygame.draw.rect(pic, (200, 30, 45), R(sx_ - 15, sb - 81, 30, 6))
    # copos
    for k in range(70):
        fx, fy = rr.uniform(0, pw), rr.uniform(0, ph)
        pygame.draw.circle(pic, (255, 255, 255), (int(fx), int(fy)), rr.choice((1, 1, 2, 2, 3)))
    # título
    text(pic, "¡Feliz Navidad!", 92, (150, 30, 45), (pw / 2 + 2, 82 + 3), shadow=False, face=FONT_SCRIPT)
    text(pic, "¡Feliz Navidad!", 92, (255, 222, 120), (pw / 2, 82), shadow=False, face=FONT_SCRIPT)
    pill(pic, "Polo Norte  ·  mañana del 25 de diciembre", 20, (pw / 2, 150), fg=(255, 255, 255), bg=(120, 30, 45), alpha=200)
    card.blit(pic, (m, m))
    pygame.draw.rect(card, (215, 175, 90), R(m - 3, m - 3, pw + 6, ph + 6), 3)
    return card


def make_postcard_back(w, h):
    """Dorso de la postal: mensaje a la izquierda, dirección y sello a la derecha."""
    card = pygame.Surface((w, h), pygame.SRCALPHA)
    pygame.draw.rect(card, (252, 248, 236), card.get_rect(), border_radius=16)
    # borde de correo aéreo: rayas rojas y verdes
    band = pygame.Surface((w, h), pygame.SRCALPHA)
    for k in range(-h, w + h, 34):
        c = (200, 35, 50) if (k // 34) % 2 == 0 else (35, 130, 70)
        pygame.draw.polygon(band, c, [(k, 0), (k + 17, 0), (k + 17 + h, h), (k + h, h)])
    mask = pygame.Surface((w, h), pygame.SRCALPHA)
    pygame.draw.rect(mask, (255, 255, 255, 255), mask.get_rect(), border_radius=16)
    pygame.draw.rect(mask, (0, 0, 0, 0), mask.get_rect().inflate(-24, -24), border_radius=10)
    band.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
    rr = random.Random(31)
    for _ in range(22):
        fx, fy, fs = rr.uniform(40, w - 40), rr.uniform(40, h - 40), rr.uniform(6, 12)
        for a in range(6):
            an = a * math.pi / 3
            pygame.draw.line(card, (232, 236, 244), (fx, fy), (fx + math.cos(an) * fs, fy + math.sin(an) * fs), 2)
    card.blit(band, (0, 0))
    text(card, "P O S T A L   D E   N A V I D A D", 15, (160, 50, 55), (w / 2, 40), shadow=False, bold=True)
    xd = int(w * 0.56)
    pygame.draw.line(card, (205, 185, 150), (xd, 66), (xd, h - 46), 2)
    # acebo en la esquina del mensaje
    for (cx, cy) in ((48, 52),):
        for dx, dy in ((0.93, 0.36), (0.36, 0.93)):
            L = 34
            pts = [(cx, cy), (cx + dx * L * 0.5 - dy * L * 0.3, cy + dy * L * 0.5 + dx * L * 0.3), (cx + dx * L, cy + dy * L),
                   (cx + dx * L * 0.5 + dy * L * 0.3, cy + dy * L * 0.5 - dx * L * 0.3)]
            pygame.draw.polygon(card, (40, 140, 70), pts)
        for ox, oy in ((0, 0), (8, -4), (-3, 8)):
            pygame.draw.circle(card, (200, 25, 40), (cx + ox, cy + oy), 6)
    # sello y matasellos
    stp = make_stamp(96, 116)
    card.blit(stp, stp.get_rect(center=(w - 80, 96)))
    draw_postmark(card, w - 176, 86, 32)
    # dirección
    xa = xd + 30
    text(card, "Para:", 22, (130, 95, 60), (xa, 196), anchor="midleft", shadow=False, bold=True)
    for k, yy in enumerate((262, 330, 398)):
        for x_ in range(xa, w - 44, 10):
            pygame.draw.line(card, (190, 170, 140), (x_, yy), (x_ + 5, yy), 2)
    sz_ = 50
    while F(sz_, False, FONT_SCRIPT).size("mi pequeña elfa")[0] > w - 44 - xa and sz_ > 24:
        sz_ -= 2
    text(card, "mi pequeña elfa", sz_, (40, 120, 70), (xa + 4, 236), anchor="midleft", shadow=False, face=FONT_SCRIPT)
    text(card, "Casa de los elfos", 34, (120, 60, 50), (xa + 4, 306), anchor="midleft", shadow=False, face=FONT_SCRIPT)
    text(card, "Polo Norte", 34, (120, 60, 50), (xa + 4, 374), anchor="midleft", shadow=False, face=FONT_SCRIPT)
    draw_star(card, w - 64, h - 72, 14, (240, 190, 50), (160, 110, 20))
    return card


def make_stamp(w, h):
    """Sello de correos del Polo Norte con la cara de Papá Noel."""
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    pygame.draw.rect(s, (255, 255, 250), s.get_rect())
    r = max(3, w // 16)
    for x in range(r, w, r * 3):
        for y in (0, h):
            pygame.draw.circle(s, (0, 0, 0, 0), (x, y), r)
    for y in range(r, h, r * 3):
        for x in (0, w):
            pygame.draw.circle(s, (0, 0, 0, 0), (x, y), r)
    inner = pygame.Rect(0, 0, w - r * 4, h - r * 4)
    inner.center = (w // 2, h // 2)
    s.blit(vgrad(inner.w, inner.h, [(0, (20, 40, 100)), (0.7, (50, 90, 170)), (1, (230, 240, 255))]), inner.topleft)
    for k in range(9):
        pygame.draw.circle(s, (255, 250, 220), (inner.x + 6 + (k * 37) % (inner.w - 10), inner.y + 6 + (k * 23) % (inner.h // 2)), 1)
    draw_face(s, inner.centerx, inner.centery + inner.h * 0.08, inner.w * 0.3, "santa")
    pygame.draw.rect(s, (190, 30, 45), inner, 2)
    text(s, "POLO NORTE", max(9, w // 8), (255, 235, 160), (inner.centerx, inner.y + inner.h * 0.12), shadow=False, bold=True)
    text(s, "25", max(10, w // 6), (255, 255, 255), (inner.right - w * 0.13, inner.bottom - h * 0.1), shadow=False, bold=True)
    return pygame.transform.rotozoom(s, -7, 1)


def draw_postmark(surf, cx, cy, r, col=(70, 60, 110, 150)):
    m = pygame.Surface((r * 2 + 80, r * 2 + 8), pygame.SRCALPHA)
    c = (r + 4, r + 4)
    pygame.draw.circle(m, col, c, r, 2)
    pygame.draw.circle(m, col, c, r - 6, 1)
    t1 = text_img("POLO NORTE", max(9, r // 3), col[:3], True)
    t2 = text_img("24 · XII", max(9, r // 3), col[:3], True)
    for im, dy in ((t1, -r // 4), (t2, r // 4)):
        im = im.copy()
        im.set_alpha(col[3])
        m.blit(im, im.get_rect(center=(c[0], c[1] + dy)))
    for k in range(4):
        y = c[1] - r * 0.45 + k * r * 0.3
        pts = [(c[0] + r + 4 + i * 4, y + math.sin(i * 0.9) * 3) for i in range(18)]
        pygame.draw.lines(m, col, False, pts, 2)
    surf.blit(m, (cx - c[0], cy - c[1]))


def draw_wax_seal(surf, cx, cy, r):
    """Lacre rojo con la cara de Papá Noel."""
    pts = [(cx + math.cos(a) * r * (1 + 0.08 * math.sin(a * 7)), cy + math.sin(a) * r * (1 + 0.08 * math.sin(a * 7)))
           for a in [k / 28 * 2 * math.pi for k in range(28)]]
    pygame.draw.polygon(surf, (110, 10, 20), [(x, y + 3) for x, y in pts])
    pygame.draw.polygon(surf, (175, 25, 35), pts)
    pygame.draw.circle(surf, (140, 15, 25), (int(cx), int(cy)), int(r * 0.74), 3)
    pygame.draw.circle(surf, (200, 50, 60), (int(cx - r * 0.35), int(cy - r * 0.4)), max(2, int(r * 0.12)))
    draw_face(surf, cx, cy + r * 0.1, r * 0.42, "santa")


_ENV_CACHE = {}


def draw_envelope(surf, cx, cy, w, h, flap, part):
    """part = 'back' (fondo y solapa abierta) o 'front' (bolsillo y solapa cerrada)."""
    x0, y0, x1, y1 = cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2
    tip = (cx, y0 + flap * h * 0.56)
    if part == "back":
        if flap < 0:
            pygame.draw.polygon(surf, (160, 25, 35), [(x0, y0), (x1, y0), tip])
            pygame.draw.polygon(surf, (120, 15, 25), [(x0, y0), (x1, y0), tip], 2)
        pygame.draw.rect(surf, (150, 22, 32), pygame.Rect(int(x0), int(y0), int(w), int(h)), border_radius=6)
        return
    pocket = [(x0, y0 + h * 0.32), (cx, y0 + h * 0.64), (x1, y0 + h * 0.32), (x1, y1), (x0, y1)]
    pygame.draw.polygon(surf, (210, 42, 54), pocket)
    pygame.draw.line(surf, (160, 25, 35), (x0, y0 + h * 0.32), (cx, y0 + h * 0.64), 3)
    pygame.draw.line(surf, (160, 25, 35), (x1, y0 + h * 0.32), (cx, y0 + h * 0.64), 3)
    # borde solo por los lados y abajo: el borde de arriba cruzaba la postal al salir
    pygame.draw.lines(surf, (120, 15, 25), False, [(x0 + 1, y0 + h * 0.32), (x0 + 1, y1 - 1), (x1 - 1, y1 - 1), (x1 - 1, y0 + h * 0.32)], 3)
    if flap >= 0:
        pygame.draw.line(surf, (120, 15, 25), (x0, y0 + 1), (x1, y0 + 1), 3)
    sz_ = 60
    while F(sz_, False, FONT_SCRIPT).size("Para mi pequeña elfa")[0] > w * 0.62 and sz_ > 24:
        sz_ -= 2
    text(surf, "Para mi pequeña elfa", sz_, (250, 215, 120), (x0 + w * 0.38, y0 + h * 0.83), shadow=False, face=FONT_SCRIPT)
    if "stamp" not in _ENV_CACHE:
        _ENV_CACHE["stamp"] = make_stamp(66, 80)
    st_ = _ENV_CACHE["stamp"]
    surf.blit(st_, st_.get_rect(center=(int(x1 - 52), int(y0 + h * 0.63))))
    draw_postmark(surf, int(x1 - 108), int(y0 + h * 0.62), 26)
    if flap >= 0:
        pygame.draw.polygon(surf, (225, 50, 62), [(x0, y0), (x1, y0), tip])
        pygame.draw.polygon(surf, (150, 22, 32), [(x0, y0), (x1, y0), tip], 3)
        if flap > 0.6:
            draw_wax_seal(surf, tip[0], tip[1], 32)


def letter_scene(audio, bg):
    """Chispa le da un sobre a Elfi: se abre, sale una postal, se le da la vuelta y se lee el mensaje."""
    dim = pygame.transform.smoothscale(pygame.transform.smoothscale(bg, (W // 12, H // 12)), (W, H))
    ov = pygame.Surface((W, H))
    ov.fill((12, 6, 24))
    ov.set_alpha(130)
    dim.blit(ov, (0, 0))
    flakes = Snow2D(130)
    PW, PH = 880, 552
    if "pc" not in _ENV_CACHE:
        _ENV_CACHE["pc"] = (make_postcard_front(PW, PH), make_postcard_back(PW, PH))
    front, back = _ENV_CACHE["pc"]
    shadow_ = pygame.Surface((PW + 30, PH + 30), pygame.SRCALPHA)
    pygame.draw.rect(shadow_, (0, 0, 0, 90), shadow_.get_rect().inflate(-16, -16), border_radius=22)
    # textos del mensaje (mitad izquierda de la postal)
    xd = int(PW * 0.56)
    imgs = []
    SIG = len(LETTER_LINES) - 1          # la última línea es la firma
    for k, ln in enumerate(LETTER_LINES):
        size = {0: 56, SIG - 1: 62, SIG: 84}.get(k, 50)
        col = (178, 28, 48) if k in (0, SIG - 1, SIG) else (92, 40, 48)
        maxw = (xd - 170) if k == SIG else (xd - 90)
        while F(size, False, FONT_SCRIPT).size(ln)[0] > maxw and size > 20:
            size -= 2
        imgs.append(text_img(ln, size, col, False, FONT_SCRIPT))
    ys = [126, 196, 250, 304, 376, 462]
    hearts = []
    sparks = [[random.uniform(0, W), random.uniform(0, H), random.uniform(0, 6.3)] for _ in range(40)]
    t = 0.0
    open_t = None
    frames = 0
    audio.play("star")
    EW, EH = 430, 270
    SW, SH = int(EW * 0.88), int(EW * 0.88 * PH / PW)
    T_FLIP, T_TXT, T_END = 3.9, 4.75, 8.9
    while True:
        dt = tick()
        t += dt
        frames += 1
        go = False
        for e in events():
            if (e.type == pygame.KEYDOWN and e.key in (pygame.K_SPACE, pygame.K_RETURN, pygame.K_e, pygame.K_ESCAPE)) or e.type == pygame.MOUSEBUTTONDOWN:
                go = True
        if go:
            if open_t is None and t > 1.1:
                open_t = t
                audio.play("door")
            elif open_t is not None and t - open_t > T_END:
                audio.play("win")
                return
        if TEST and frames > 1500:
            return
        screen.blit(dim, (0, 0))
        flakes.update(dt, t)
        flakes.draw(screen)
        for sp_ in sparks:
            k = 0.5 + 0.5 * math.sin(t * 3 + sp_[2])
            if k > 0.7:
                pygame.draw.circle(screen, (255, 235, 160), (int(sp_[0]), int(sp_[1])), 2)
        to = (t - open_t) if open_t is not None else -1
        if open_t is not None and abs(to - T_FLIP) < dt:
            audio.play("pop") if "pop" in getattr(audio, "sfx", {}) else None
        # posición del sobre
        arrive = ease(t / 1.1)
        ecx = W / 2
        ecy = lerp(H + 220, H / 2 + 40, arrive) + (math.sin(t * 2) * 5 if open_t is None else 0)
        if to > 1.7:
            ecy += ease((to - 1.7) / 0.9) * (H * 0.75)
        flap = 1.0 if to < 0 else 1 - 2 * ease(to / 0.7)
        # rectángulo de la postal
        rise = ease((to - 0.7) / 1.0) if to > 0.7 else 0.0
        small = pygame.Rect(0, 0, SW, SH)
        small.center = (int(ecx), int(ecy + EH * 0.04 - rise * EH * 0.66))
        zoom = ease((to - 1.7) / 0.9) if to > 1.7 else 0.0
        if zoom > 0:
            big = pygame.Rect(0, 0, PW, PH)
            big.center = (W // 2, H // 2 + 6)
            small0 = pygame.Rect(0, 0, SW, SH)
            small0.center = (int(W / 2), int(H / 2 + 40 + EH * 0.04 - EH * 0.66))
            lr = pygame.Rect(int(lerp(small0.x, big.x, zoom)), int(lerp(small0.y, big.y, zoom)),
                             int(lerp(small0.w, big.w, zoom)), int(lerp(small0.h, big.h, zoom)))
        else:
            lr = small
        if open_t is None:
            text(screen, "Chispa te ha dado un sobre", 66, (255, 225, 150), (W / 2, 92), face=FONT_SCRIPT)
        if zoom < 1:
            draw_envelope(screen, ecx, ecy, EW, EH, flap, "back")
            if zoom > 0:
                draw_envelope(screen, ecx, ecy, EW, EH, flap, "front")
        if to > 0.7:
            # se le da la vuelta a la postal
            fk = clamp((to - T_FLIP) / 0.7, 0, 1)
            side = back if fk >= 0.5 else front
            sx = abs(math.cos(fk * math.pi)) if 0 < fk < 1 else 1.0
            lift = math.sin(fk * math.pi) * 18
            ww, hh = max(4, int(lr.w * sx)), max(4, lr.h)
            dst = pygame.Rect(0, 0, ww, hh)
            dst.center = (lr.centerx, int(lr.centery - lift))
            if zoom >= 1:
                screen.blit(pygame.transform.smoothscale(shadow_, (ww + 30, hh + 30)), (dst.x - 7, dst.y - 3 + int(lift)))
            if (ww, hh) == side.get_size():
                screen.blit(side, dst.topleft)
            else:
                screen.blit(pygame.transform.smoothscale(side, (ww, hh)), dst.topleft)
        if zoom <= 0:
            draw_envelope(screen, ecx, ecy, EW, EH, flap, "front")
        if zoom >= 1 and to < T_FLIP and int(t * 2) % 2 == 0 and to > 2.9:
            pill(screen, "Dándole la vuelta a la postal...", 20, (W / 2, H - 22), bg=(90, 20, 30), alpha=190)
        if zoom >= 1 and to > T_TXT - 0.1:
            base = to - T_TXT
            cxl = lr.x + (40 + xd - 20) // 2
            for k, img in enumerate(imgs):
                al = clamp((base - k * 0.55) / 0.5, 0, 1)
                if al <= 0:
                    continue
                im = img.copy()
                im.set_alpha(int(255 * al))
                rr = im.get_rect(center=(cxl, lr.y + ys[k] + (1 - al) * 12))
                screen.blit(im, rr)
                if k == SIG and al > 0.5:
                    for sx_ in (-1, 1):
                        draw_heart(screen, rr.centerx + sx_ * (rr.w / 2 + 30), rr.centery + 4, 13 + 2 * math.sin(t * 4), (210, 40, 60))
            if base > 2.4 and random.random() < dt * 6:
                hearts.append([random.uniform(W / 2 - 420, W / 2 + 420), H + 20, random.uniform(7, 14), random.uniform(0, 6.3),
                               random.choice([(230, 50, 70), (250, 120, 150), (255, 200, 210)])])
        for hh_ in hearts:
            hh_[1] -= (40 + hh_[2] * 4) * dt
            draw_heart(screen, hh_[0] + math.sin(t * 2 + hh_[3]) * 14, hh_[1], hh_[2], hh_[4])
        hearts = [hh_ for hh_ in hearts if hh_[1] > -30]
        if open_t is None and t > 1.1 and int(t * 2) % 2 == 0:
            pill(screen, "Haz clic o pulsa ESPACIO para abrir el sobre", 24, (W / 2, H - 46), bg=(90, 20, 30), alpha=210)
        if open_t is not None and to > T_END and int(t * 2) % 2 == 0:
            pill(screen, "Pulsa ESPACIO para guardar la postal", 20, (W / 2, H - 22), bg=(90, 20, 30), alpha=210)
        pygame.display.flip()


def draw_marker(surf, x, y, sz, kind):
    x, y = int(x), int(y)
    if kind == "!":
        r = max(8, int(sz * 0.42))
        pygame.draw.circle(surf, (110, 60, 10), (x, y + 2), r + 3)
        pygame.draw.circle(surf, (255, 215, 60), (x, y), r + 1)
        pygame.draw.circle(surf, (255, 240, 150), (x - r // 3, y - r // 3), max(2, r // 4))
        text(surf, "!", int(r * 2.1), (100, 45, 10), (x, y + 1), shadow=False, bold=True)
    else:
        w_, h_ = int(sz * 1.4), int(sz * 0.95)
        rr = pygame.Rect(x - w_ // 2, y - h_ // 2, w_, h_)
        pygame.draw.rect(surf, (60, 40, 30), rr.move(0, 2), border_radius=3)
        pygame.draw.rect(surf, (250, 250, 245), rr, border_radius=3)
        pygame.draw.lines(surf, (200, 40, 50), False, [rr.topleft, rr.center, rr.topright], 2)


def game(audio):
    set_snow_cursor()
    world = World()
    cam = Camera()
    sky_tall = vgrad(W, 1400, [(0, (3, 5, 22)), (0.55, (10, 15, 45)), (0.85, (22, 32, 70)), (1, FOG)])
    sky_day = vgrad(W, 1400, [(0, (38, 92, 180)), (0.55, (80, 142, 214)), (0.85, (150, 190, 236)), (1, FOG_DAY)])
    sky_morning = vgrad(W, 1400, [(0, (70, 110, 190)), (0.55, (150, 158, 214)), (0.82, (250, 192, 168)), (1, (255, 224, 196))])
    vignette = make_vignette()
    dirs = np.random.normal(size=(300, 3))
    dirs[:, 1] = np.abs(dirs[:, 1]) + 0.08
    stars_dir = dirs / np.linalg.norm(dirs, axis=1)[:, None]
    NSNOW = 700
    snow = np.column_stack([np.random.uniform(-25, 25, NSNOW), np.random.uniform(0, 14, NSNOW), np.random.uniform(-25, 25, NSNOW)])
    snow_v = np.random.uniform(0.9, 1.8, NSNOW)
    snow_ph = np.random.uniform(0, 6.28, NSNOW)

    # ----------------------------------------------------------- personajes
    m_pino = mesh_from(elf_geo, (200, 45, 55), (200, 35, 45), WHITE, scarf=(40, 150, 70), hair=(120, 70, 40))   # Chispa
    m_player = mesh_from(elf_geo, scarf=(200, 30, 40))                                                           # Elfi (tú)

    def _shift(m, dy):
        V = m.V.copy()
        V[..., 1] += dy
        return Mesh(V, m.N, m.C, m.B, m.E, m.T, m.D)
    # Elfi por piezas para que mueva piernas y brazos (cadera a 0.5 m, hombros a 0.9 m)
    m_p_body = mesh_from(elf_geo, scarf=(200, 30, 40), part="body")
    m_p_legs = [_shift(mesh_from(elf_geo, part=k), -0.5) for k in ("leg_l", "leg_r")]
    m_p_arms = [_shift(mesh_from(elf_geo, part=k), -0.9) for k in ("arm_l", "arm_r")]
    m_print = mesh_from(shadow_geo, 0.06, 0.11, (178, 190, 214))
    prints = []            # huellas en la nieve: [x, z, yaw, t]
    print_acc = 0.0
    print_side = 1
    walk_ph = 0.0
    breath = []            # vaho: [x, y, z, edad, vx, vz]
    breath_t = 1.0

    def snowman_geo(g, stage):
        sn = (246, 249, 255)
        g.sphere((0, 0.5, 0), 0.55, sn, lat=4, lon=8)
        if stage >= 2:
            g.sphere((0, 1.24, 0), 0.4, sn, lat=4, lon=8)
            for yy in (1.12, 1.3):
                g.sphere((0, yy, 0.38), 0.045, (35, 35, 40), lat=2, lon=4)
        if stage >= 3:
            g.sphere((0, 1.83, 0), 0.29, sn, lat=4, lon=7)
            for sx in (-1, 1):
                g.sphere((sx * 0.1, 1.9, 0.25), 0.04, (25, 25, 30), lat=2, lon=4)
            g.spike((0, 1.84, 0.27), (0, 0, 1), 0.06, 0.3, (240, 120, 30), sides=5)
            g.cyl((0, 2.04, 0), (0, 1, 0), 0.3, 0.04, (35, 35, 40), sides=10, caps=(True, True))
            g.cyl((0, 2.08, 0), (0, 1, 0), 0.19, 0.3, (35, 35, 40), sides=10, caps=(False, True))
            g.cyl((0, 2.08, 0), (0, 1, 0), 0.2, 0.06, (200, 30, 45), sides=10, caps=(False, False))
            g.box(-0.3, 1.56, -0.3, 0.3, 1.66, 0.3, (200, 30, 45))
            g.box(0.12, 1.2, 0.3, 0.24, 1.6, 0.38, (200, 30, 45))
            for sx in (-1, 1):
                g.cyl((sx * 0.38, 1.3, 0), (sx * 0.9, 0.45, 0), 0.025, 0.55, (100, 60, 35), sides=4)
    m_snowman = [mesh_from(snowman_geo, k) for k in (1, 2, 3)]
    npcs = [
        NPC("claus", "Sra. Claus", mesh_from(claus_geo), (-9.6, 9.3), face=math.pi / 2, portrait="claus"),
        NPC("cartero", "Ramón el cartero", mesh_from(elf_geo, (40, 80, 170), (30, 60, 150), GOLD, cap=True), (8.8, 13.2), face=-math.pi / 2, portrait="jefe"),
        NPC("jefe", "Jefe de estación", mesh_from(elf_geo, (30, 45, 110), (25, 35, 90), (200, 30, 40), cap=True), (2.0, 57.0), face=math.pi, portrait="jefe"),
        NPC("maquinista", "Humo el maquinista", mesh_from(elf_geo, (45, 45, 50), (30, 30, 35), GOLD, cap=True, scarf=(200, 30, 40)), (-2.5, 57.2), face=math.pi, portrait="jefe"),
        NPC("pastora", "Nieves la pastora", mesh_from(elf_geo, (180, 40, 60), (160, 30, 50), WHITE, female=True), (21.5, -5.5), face=-math.pi / 2, portrait="elfa"),
        NPC("ventisca", "Ventisca", mesh_from(elf_geo, (60, 170, 200), (40, 140, 180), WHITE, female=True, scarf=(240, 240, 245), hair=(240, 240, 250)), (21.5, 29.0), face=1.2, portrait="elfa"),
        NPC("patinador", "Lucas el patinador", mesh_from(elf_geo, (220, 120, 30), (200, 40, 40), WHITE, scarf=(200, 30, 40)), (LAKE[0], LAKE[1] + 5.5),
            path=circle_path(LAKE[0], LAKE[1], 5.5, 20), speed=3.2, portrait="elf"),
        NPC("santa", "Santa Claus", mesh_from(santa_geo), (10.3, -1.0), face=math.pi / 2 + 0.4, portrait="santa", height=2.2),
        NPC("paseo1", "Sugarplum Mary", mesh_from(elf_geo, (200, 60, 120), (150, 40, 90), WHITE, female=True), (-3.5, 16.0),
            path=[(-3.5, 16), (-3.5, 40), (3.5, 40), (3.5, 16)], speed=1.3, portrait="elfa", lines=WALKER_LINES[:3]),
        NPC("paseo2", "Bushy Evergreen", mesh_from(elf_geo, (140, 90, 40), (40, 130, 60), (200, 30, 40)), (PLAZA[0], PLAZA[1] + 9.6),
            path=circle_path(PLAZA[0], PLAZA[1], 9.6, 18, reverse=True), speed=1.1, portrait="elf", lines=WALKER_LINES[2:5]),
        NPC("paseo3", "Pepper Minstix", mesh_from(elf_geo, (90, 90, 180), (200, 30, 40), GOLD, scarf=(40, 150, 70)), WALK3[0],
            path=WALK3, speed=1.4, portrait="elf", lines=WALKER_LINES[4:] + WALKER_LINES[:1]),
    ]
    room_of = {}
    for ri, rm in enumerate(world.rooms):
        key, name, lx, lz, face, por, (tun, hat, trim, fem), lines = ROOM_PEOPLE[rm["kind"]]
        npcs.append(NPC(key, name, mesh_from(elf_geo, tun, hat, trim, female=fem), (rm["ox"] + lx, rm["oz"] + lz), face=face, portrait=por, lines=[lines]))
        room_of[key] = ri
    stall_by = {}
    for st in STALLS:
        x, z = st["pos"]
        tun, hat, trim, fem = st["colors"]
        n = NPC("st_" + st["key"], st["vendor"], mesh_from(elf_geo, tun, hat, trim, female=fem),
                (x - math.sin(st["yaw"]) * 0.3, z - math.cos(st["yaw"]) * 0.3), face=st["yaw"], portrait="elfa" if fem else "elf")
        npcs.append(n)
        stall_by[n.key] = st
    npc_by = {n.key: n for n in npcs}
    m_copito = mesh_from(reindeer_geo, (225, 215, 200), (200, 30, 40))
    copito = {"x": -46.0, "z": -36.0, "yaw": 0.0, "state": "lost", "home": (-46.0, -36.0), "wt": 0.0, "tx": -46.0, "tz": -36.0}
    m_peng = mesh_from(penguin_geo)
    m_santa_small = npc_by["santa"].mesh
    # la lista de Santa
    items = []
    for key, name, plc in GIFT_ITEMS:
        it = {"key": key, "name": name, "got": False, "m": mesh_from(toy_geo, key), "where": plc[0], "room": None, "stall": None,
              "ins": False, "hint": ITEM_HINTS[key]}
        if plc[0] == "room":
            ri = [k for k, rm in enumerate(world.rooms) if rm["kind"] == plc[1]][0]
            rm = world.rooms[ri]
            it.update(x=rm["ox"] + plc[2], z=rm["oz"] + plc[3], y=plc[4], room=ri, beacon=rm["out"])
        elif plc[0] == "stall":
            st = [q for q in STALLS if q["key"] == plc[1]][0]
            it.update(x=st["pos"][0], z=st["pos"][1], y=0.0, stall=st["key"], beacon=st["pos"])
        else:
            _, x, z, y, ins = plc
            it.update(x=x, z=z, y=floor_h(x, z) if y is None else y, ins=ins, beacon=(x, z))
        items.append(it)
    NL = len(items)
    for q, (name, hint, col) in QUEST_GIFTS.items():
        items.append({"key": "q_" + q, "name": name, "got": False, "m": None, "where": "quest", "room": None, "stall": None,
                      "ins": False, "hint": hint, "quest": q, "x": 0.0, "z": 0.0, "y": 0.0, "beacon": (0.0, 0.0)})
    NG = len(items)
    for it in items:
        it["placed"] = False
    # regalos colocados bajo el gran árbol de la plaza (en dos anillos)
    tree_cols = [(200, 40, 50), (40, 110, 200), (40, 150, 80), (230, 180, 40), (150, 70, 190), (240, 240, 245), (230, 110, 40)]
    tree_slots = []
    for k in range(NG):
        ring = k % 2
        a = k * (2 * math.pi / NG) * (1 if ring == 0 else 1) + 0.3 + ring * 0.21
        r = 2.75 if ring == 0 else 3.3
        x, z = PLAZA[0] + math.sin(a) * r, PLAZA[1] + math.cos(a) * r
        col = tree_cols[k % len(tree_cols)]
        rib = GOLD if col != (230, 180, 40) else (200, 30, 40)
        tree_slots.append((x, z, a + 0.4 * k, mesh_from(big_gift_geo, col, rib, 1.0 + 0.25 * ((k * 7) % 3), 0.8 + 0.25 * ((k * 5) % 3))))
    TREE_R = 5.2
    m_shadow = mesh_from(shadow_geo, 0.45, 0.45)
    m_shadow_deer = mesh_from(shadow_geo, 0.55, 1.1)
    m_shadow_sleigh = mesh_from(shadow_geo, 1.3, 4.6)
    m_sack = mesh_from(sack_geo)
    m_sack_full = mesh_from(sack_geo, True)
    elf_cols = [((200, 60, 60), (40, 130, 60)), ((60, 140, 200), (200, 40, 40)), ((230, 170, 40), (40, 90, 170)),
                ((120, 60, 160), (230, 200, 60)), ((40, 150, 90), (200, 40, 40)), ((220, 120, 160), (40, 130, 60))]
    targets = []
    for i, (a, r) in enumerate(TRAIN_TARGETS):
        x, z = track_point(a, r)
        ex, ez = track_point(a, r + (0.9 if r > TRACK_R else -0.9))
        tx_, tz_ = track_point(a, TRACK_R)
        targets.append({"x": x, "z": z, "ex": ex, "ez": ez, "face": math.atan2(tx_ - ex, tz_ - ez), "done": False, "hop": 0.0,
                        "m": mesh_from(elf_geo, elf_cols[i][0], elf_cols[i][1], WHITE, female=bool(i % 2))})
    NT = len(targets)
    det = {"t": 0.0}
    m_sleigh = mesh_from(sleigh_geo)
    m_sleigh_santa = mesh_from(sleigh_geo, santa=True)
    # el tiro del trineo: tres parejas y Rodolfo delante con su nariz roja
    TEAM_NAMES = ("Brioso", "Bailarín", "Saltarín", "Pícaro", "Cometa", "Cupido", "Rodolfo")
    TEAM_COLS = ((125, 80, 48), (140, 95, 60), (115, 75, 45), (150, 100, 65), (132, 86, 52), (145, 98, 62), (120, 78, 50))
    m_reindeer = [mesh_from(reindeer_geo, c, red_nose=(nm == "Rodolfo")) for c, nm in zip(TEAM_COLS, TEAM_NAMES)]
    m_trueno = mesh_from(reindeer_geo, (125, 80, 48), (40, 130, 70))
    TEAM = ((-0.6, 3.0), (0.6, 3.0), (-0.6, 4.7), (0.6, 4.7), (-0.6, 6.4), (0.6, 6.4), (0.0, 8.1))
    NOSE_Z, NOSE_Y = 8.1 + 1.25, 1.96
    train = Train()

    # ----------------------------------------------------------- estado
    px, pz, yaw, pitch = 0.0, 36.0, math.pi, 0.0
    vx, vz = 0.0, 0.0
    door_ang, door_target = 0.0, 0.0
    greeted = False
    briefed = False       # ya ha hablado con Papá Noel después de Chispa
    quests = {k: "new" for k in QUESTS}
    letters, delivered = set(), set()
    dlg = Dialog(audio)
    toast = ["", 0.0]
    paused = False
    riding = False
    ride_prev_yaw = 0.0
    balls, splats, smoke = [], [], []
    smoke_t = 0.0
    pg = None             # guerra de bolas contra los pingüinos
    finale = None
    fireworks = {"rockets": [], "parts": []}
    santa_awake = False
    t, frames = 0.0, 0
    INTRO_T = 9.0
    intro = INTRO_T
    hint_t = 20.0
    grabbed = False
    pending = []
    jump_y, jump_v = 0.0, 0.0   # salto de Elfi
    cam_close = False           # la cámara está pegada a Elfi (casas pequeñas)
    view3 = "--primera" not in sys.argv   # F5: tercera persona (se ve a Elfi) o primera persona
    mount = None          # None, "reno" o "trineo"
    deer = {"x": REINDEER_HOME[0], "z": REINDEER_HOME[1], "yaw": REINDEER_HOME[2], "y": 0.0, "vy": 0.0, "v": 0.0}
    sl = {"x": SLEIGH_PARK[0], "z": SLEIGH_PARK[1], "yaw": SLEIGH_PARK[2], "y": 0.0, "vy": 0.0, "v": 0.0}
    day, day_target = 0.0, 0.0
    boost = 0.0
    show_list = False
    show_map = False      # M: mapa del pueblo
    menu_hits = []        # zonas clicables del menú de pausa
    list_auto = 0.0
    letter_got = False
    elfi_out = None
    cur_room = None
    # mañana del 25 de diciembre
    morning = False
    morning_done = False
    morning_card = 0.0
    m_said = True
    mq = {k: "active" for k in MORNING_QUESTS}
    m_greet = set()
    m_open = 0
    m_snow = 0
    snow_spot = None
    start_m = "--manana" in sys.argv

    def show_toast(s, d=3.5):
        toast[0], toast[1] = s, d

    def grab(on):
        nonlocal grabbed
        grabbed = on
        set_grab(on)

    def quests_done():
        return sum(1 for v in quests.values() if v == "done")

    def got_n():
        return sum(1 for x in items if x["got"])

    def placed_n():
        return sum(1 for x in items if x["placed"])

    def carried_n():
        return sum(1 for x in items if x["got"] and not x["placed"])

    def complete(q):
        quests[q] = "done"
        audio.play("win")
        it = [x for x in items if x.get("quest") == q]
        if it and not it[0]["got"]:
            it[0]["got"] = True
            show_toast(f"¡{QUESTS[q]}! Te dan un regalo para el árbol  ({got_n()}/{NG} recogidos)", 5)
        else:
            show_toast(f"¡Misión cumplida! {QUESTS[q]}", 4.5)

    def place_gifts():
        n = 0
        for x in items:
            if x["got"] and not x["placed"]:
                x["placed"] = True
                n += 1
        if not n:
            return
        audio.play("star")
        p = placed_n()
        if p == NG:
            quests["regalos"] = "done"
            audio.play("win")
            show_toast(f"¡Los {NG} regalos están bajo el árbol! Ve a contárselo a Papá Noel", 6)
        else:
            show_toast(f"Has dejado {n} regalo{'s' if n > 1 else ''} bajo el árbol  ·  quedan {NG - p}", 4)

    def collide(x, z, r=0.33):
        if mount and -6.7 < x < 6.7 and -6.7 < z < 6.7:
            return True          # los renos y el trineo no caben por la puerta del taller
        for (a, b, c, d) in world.col:
            if a - r < x < c + r and b - r < z < d + r:
                return True
        if door_ang < 1.2:
            a, b, c, d = world.door_col
            if a - r < x < c + r and b - r < z < d + r:
                return True
        for n in npcs:
            if (x - n.x) ** 2 + (z - n.z) ** 2 < 0.5:
                return True
        if (x - copito["x"]) ** 2 + (z - copito["z"]) ** 2 < 0.8:
            return True
        if elfi_out is None:
            if math.hypot(x - ELF_POS[0], z - ELF_POS[1]) < 0.6:
                return True
        elif math.hypot(x - elfi_out[0], z - elfi_out[1]) < 0.6:
            return True
        if mount != "reno" and (x - deer["x"]) ** 2 + (z - deer["z"]) ** 2 < 0.9:
            return True
        if mount != "trineo" and not finale and sl["y"] < 3:
            fx, fz = math.sin(sl["yaw"]), math.cos(sl["yaw"])
            for k in (0.0, 2.0, 4.0):
                if (x - sl["x"] - fx * k) ** 2 + (z - sl["z"] - fz * k) ** 2 < 1.45 ** 2:
                    return True
        if train.blocks(x, z):
            return True
        if x > ROOM_X - 50:
            return False
        return not (-BOUND < x < BOUND and -BOUND < z < BOUND)

    # ----------------------------------------------------------- conversaciones
    def say(npc, lines, on_end=None):
        dlg.start(lines, on_end=on_end, speaker=npc.name if npc else "Chispa", portrait=npc.portrait if npc else "elf")
        dlg.who = npc.key if npc else "pino"

    def take_item(it):
        if it["got"]:
            return
        it["got"] = True
        audio.play("catch")
        show_toast(f"¡{it['name']}! Al saco: llévalo al gran árbol de la plaza  ({got_n()}/{NG})", 4)

    def try_deliver(npc):
        if npc.key in letters and npc.key not in delivered:
            delivered.add(npc.key)
            audio.play("catch")
            msg = {
                "claus": "¿Una carta para mí? ¡Es de Santa! Dice: «No te comas todas las galletas antes del 25». ¡Jo, jo!",
                "jefe": "¡Una carta! Es el nuevo horario del tren de Nochebuena. ¡Gracias, gracias!",
                "patinador": "¡Uy, casi me caigo! ¿Una carta para mí? ¡Es una invitación a la fiesta de la plaza!",
                "pastora": "¡Una carta de los niños! Han dibujado a todos los renos... y a Copito con bufanda.",
            }[npc.key]
            if len(delivered) == 4:
                say(npc, [msg, "(¡Has entregado las 4 cartas! Ramón el cartero estará encantado.)"], on_end=lambda: complete("cartas"))
            else:
                say(npc, [msg, f"(Cartas entregadas: {len(delivered)}/4)"])
            return True
        return False

    def start_penguins():
        nonlocal pg
        pg = {"t": -3.0, "score": 0, "holes": [None] * 6, "spawn": 0.5, "dur": 45.0, "goal": 12, "last_count": 4}
        show_toast("¡Prepárate! Quédate detrás del muro de nieve y apunta con el ratón", 3)

    def eat(st):
        nonlocal boost
        boost = 35.0
        audio.play("star")
        show_toast(st["yum"] + "  (corres más durante un rato)", 4)

    def start_morning():
        """Empieza la mañana del 25 de diciembre."""
        nonlocal morning, morning_card, m_said, day, day_target, finale, mount, riding, pg, px, pz, yaw, pitch, vx, vz
        nonlocal elfi_out, santa_awake, letter_got, greeted, briefed, intro, cur_room, show_map, show_list, jump_y, jump_v, snow_spot
        morning = True
        morning_card = 4.6
        m_said = False
        day = day_target = 1.0
        finale = None
        mount = None
        riding = False
        pg = None
        intro = 0
        greeted = briefed = santa_awake = letter_got = True
        for q in quests:
            quests[q] = "done"
        for it in items:
            it["got"] = True
            it["placed"] = True
        cur_room = None
        show_map = show_list = False
        jump_y = jump_v = 0.0
        px, pz, yaw, pitch = 0.0, 10.5, 0.0, 0.0
        vx = vz = 0.0
        elfi_out = (1.9, 12.4)
        sl.update(x=SLEIGH_PARK[0], z=SLEIGH_PARK[1], yaw=SLEIGH_PARK[2], y=0.0, vy=0.0, v=0.0)
        toast[1] = 0
        cand_ = [(PLAZA[0] + math.sin(a_) * r_, PLAZA[1] + math.cos(a_) * r_) for r_ in (11.5, 13.5, 16.0) for a_ in
                 [k_ * math.pi / 8 + 2.6 for k_ in range(16)]]
        for cx_, cz_ in cand_:
            lejos = all(math.hypot(cx_ - n_.x, cz_ - n_.z) > 5.5 for n_ in npcs) and math.hypot(cx_ - 1.9, cz_ - 12.4) > 5
            if lejos and not collide(cx_, cz_, 1.0) and not any(math.hypot(cx_ - r_["out"][0], cz_ - r_["out"][1]) < 4 for r_ in world.rooms):
                snow_spot = (cx_, cz_)
                break
        else:
            snow_spot = (PLAZA[0] + 6.5, PLAZA[1] - 9.5)
        audio.play("star")

    def mdone(q):
        if mq[q] == "done":
            return
        mq[q] = "done"
        audio.play("win")
        show_toast(f"¡Hecho! {MORNING_QUESTS[q]}", 4)
        check_morning()

    def check_morning():
        nonlocal morning_done
        if not morning_done and all(v == "done" for v in mq.values()):
            morning_done = True
            pending.append(("morning_end", None))

    def m_greet_add(k):
        if k in m_greet or k == "santa":
            return
        m_greet.add(k)
        if len(m_greet) >= 6:
            mdone("vecinos")
        elif mq["vecinos"] != "done":
            show_toast(f"¡Feliz Navidad!  Vecinos felicitados: {len(m_greet)}/6", 3)

    def open_gift():
        nonlocal m_open, m_player, m_p_body
        if m_open >= 3:
            return
        m_open += 1
        audio.play("catch")
        show_toast(MORNING_GIFTS[m_open - 1], 5)
        if m_open == 3:
            gold = (240, 190, 55)
            m_player = mesh_from(elf_geo, scarf=gold)
            m_p_body = mesh_from(elf_geo, scarf=gold, part="body")
            mdone("abrir")

    def build_snowman():
        nonlocal m_snow
        if m_snow >= 3:
            return
        m_snow += 1
        audio.play("pop") if "pop" in getattr(audio, "sfx", {}) else audio.play("catch")
        if m_snow == 1:
            show_toast("Haces rodar una bola de nieve enorme... ¡la base!", 3.5)
        elif m_snow == 2:
            show_toast("...otra bola encima, con dos botones de carbón", 3.5)
        else:
            show_toast("¡Cabeza, nariz de zanahoria, sombrero y bufanda! ¡Qué muñeco tan majo!", 4.5)
            mdone("muneco")

    def talk_morning(npc):
        k = npc.key
        if k == "santa":
            say(npc, SANTA_MORNING, on_end=lambda: mdone("santa"))
        elif k in stall_by:
            st = stall_by[k]
            say(npc, [f"¡Buenos días y feliz Navidad! Para desayunar hoy hay {st['food']}... ¡invita la casa!"],
                on_end=lambda: (eat(st), mdone("desayuno"), m_greet_add(k)))
        else:
            line = MORNING_LINES.get(k) or MORNING_GENERIC[len(m_greet) % len(MORNING_GENERIC)]
            say(npc, [line], on_end=lambda: m_greet_add(k))

    def morning_rows():
        rows = []
        for q, lab in MORNING_QUESTS.items():
            if mq[q] == "done":
                prog = "¡hecho!"
            elif q == "abrir":
                prog = f"{m_open}/3 en el árbol"
            elif q == "vecinos":
                prog = f"{len(m_greet)}/6"
            elif q == "desayuno":
                prog = "en un puesto"
            elif q == "muneco":
                prog = f"{m_snow}/3 en la plaza"
            else:
                prog = "junto al trineo"
            rows.append((lab, mq[q], prog))
        return rows

    def morning_marks():
        mk_ = []
        if m_open < 3:
            mk_.append(((PLAZA[0], PLAZA[1]), "Abre tus regalos", "arbol"))
        if m_snow < 3 and snow_spot:
            mk_.append((snow_spot, "Muñeco de nieve", "obj"))
        if mq["desayuno"] != "done":
            for k_ in stall_by:
                mk_.append(((npc_by[k_].x, npc_by[k_].z), "", "obj"))
        if mq["santa"] != "done":
            mk_.append(((npc_by["santa"].x, npc_by["santa"].z), "Papá Noel", "!"))
        if mq["vecinos"] != "done":
            for n_ in npcs:
                if n_.key not in m_greet and n_.key != "santa" and n_.key not in room_of and n_.key not in stall_by:
                    mk_.append(((n_.x, n_.z), "", "!"))
        return mk_

    def draw_morning_card():
        a_in = clamp((4.6 - morning_card) / 0.6, 0, 1)
        a_out = clamp(morning_card / 0.9, 0, 1)
        a = min(a_in, a_out)
        if a <= 0:
            return
        if "mcard" not in _ENV_CACHE or _ENV_CACHE["mcard"].get_size() != (W, H):
            c = vgrad(W, H, [(0, (60, 90, 170)), (0.45, (176, 150, 205)), (0.7, (252, 190, 165)), (1, (255, 230, 200))])
            glow(c, W * 0.5, H * 0.72, 300, (120, 80, 40))
            pygame.draw.circle(c, (255, 236, 180), (int(W * 0.5), int(H * 0.72)), 60)
            pts = [(0, H)] + [(x, H * 0.76 + math.sin(x * 0.01) * 16) for x in range(0, W + 20, 20)] + [(W, H)]
            pygame.draw.polygon(c, (240, 244, 255), pts)
            for i in range(16):
                _pc_tree(c, 30 + i * W / 15.2, H * 0.79 + math.sin(i * 1.3) * 8, 60 + (i * 29) % 30, (40, 95, 80))
            pts = [(0, H)] + [(x, H * 0.88 + math.sin(x * 0.007 + 2) * 12) for x in range(0, W + 20, 20)] + [(W, H)]
            pygame.draw.polygon(c, (250, 252, 255), pts)
            text(c, "A la mañana siguiente...", 32, (255, 255, 255), (W / 2, H * 0.24))
            text(c, "25 de diciembre", 104, (255, 232, 170), (W / 2, H * 0.4), face=FONT_SCRIPT)
            text(c, "¡Feliz Navidad!", 34, (255, 255, 255), (W / 2, H * 0.55), bold=True)
            _ENV_CACHE["mcard"] = c
        c = _ENV_CACHE["mcard"]
        c.set_alpha(int(255 * a))
        screen.blit(c, (0, 0))
        c.set_alpha(None)

    def talk(npc):
        nonlocal briefed
        k = npc.key
        if morning:
            talk_morning(npc)
            return
        if k in LETTER_TO and try_deliver(npc):
            return
        if not briefed and k in ("cartero", "maquinista", "pastora", "ventisca"):
            say(npc, NEED_SANTA)
            return
        if k == "claus":
            say(npc, ["¡Hola, cielo! Acabo de sacar del horno galletas de jengibre para la Nochebuena.",
                      "Pasa a la panadería si quieres verlas. Y dicen que han visto huellas de reno en el bosque, al otro lado de las vías..."])
        elif k == "cartero":
            if quests["cartas"] == "new":
                quests["cartas"] = "active"
                letters.update(LETTER_TO.keys())
                say(npc, ["¡Uf, qué lío! Tengo cuatro cartas urgentes y se me ha congelado la nariz.",
                          "¿Me ayudas a repartirlas? Son para la Sra. Claus, el Jefe de estación, Lucas el patinador y la pastora Nieves.",
                          "Lucas siempre está patinando en el lago helado. ¡Gracias!"])
            elif quests["cartas"] == "active":
                falt = [LETTER_TO[x] for x in LETTER_TO if x not in delivered]
                say(npc, ["Te quedan por entregar: " + ", ".join(falt) + "."])
            else:
                say(npc, ["¡El mejor repartidor del Polo Norte! Si algún día quieres trabajo en Correos, ya sabes."])
        elif k == "jefe":
            left = [g for g in items if not g["got"] and g["where"] != "quest"]
            if quests["regalos"] == "active" and left:
                g = random.choice(left)
                say(npc, ["¡Tuuu, tuuu! ¿Buscas los regalos que se llevó la ventisca?", f"Una pista: busca {g['name'].lower()} {g['hint']}."])
            else:
                say(npc, ["¡Tuuu, tuuu! Bienvenido a la estación.",
                          "El tren da la vuelta a todo el pueblo. Súbete cuando esté parado en el andén: ¡es la forma más rápida de llegar al bosque!"])
        elif k == "maquinista":
            if quests["tren"] == "new":
                quests["tren"] = "active"
                say(npc, ["¡Chu-chuuu! Soy Humo, el maquinista. Hoy necesito un ayudante con buena puntería.",
                          f"Hay {NT} elfos esperando junto a las vías con el saco abierto, y el tren no puede parar en todos.",
                          "Sube al vagón de pasajeros cuando el tren esté parado y, en marcha, lánzales regalos con clic o F.",
                          "Ojo: el regalo sale con la velocidad del tren, así que lánzalo un poquito antes de llegar."])
            elif quests["tren"] == "active":
                n = sum(tg["done"] for tg in targets)
                say(npc, [f"Llevas {n} de {NT} sacos llenos. Los que faltan tienen un brillo dorado encima. ¡Al tren!"])
            else:
                say(npc, ["¡El mejor repartidor sobre raíles! Puedes subir al tren siempre que quieras."])
        elif k == "pastora":
            if quests["reno"] == "new":
                quests["reno"] = "active"
                say(npc, ["¡Ay, Copito! Mi reno más joven se ha escapado esta mañana persiguiendo copos de nieve.",
                          "Es blanquito y lleva bufanda roja. Se fue al bosque del suroeste: coge el tren hasta el Apeadero del Bosque y busca hacia el oeste.",
                          "Si quieres ir más rápido, monta en Trueno: está en el establo. Cuando encuentres a Copito, pulsa E a su lado y te seguirá."])
            elif quests["reno"] == "active":
                say(npc, ["¿Has visto a Copito? Baja del tren en el Apeadero del Bosque y camina hacia el oeste, entre los pinos."])
            else:
                say(npc, ["¡Copito está feliz en su establo! Mira cómo mueve la colita."])
        elif k == "ventisca":
            if quests["nieve"] == "done":
                say(npc, ["¡Campeón de bolas de nieve! Los pingüinos no se atreverán a volver... hasta el año que viene."])
            elif pg is not None:
                say(npc, ["¡Vamos, vamos! ¡Dales con las bolas de nieve!"])
            else:
                first = ("¡Alerta! Unos pingüinos traviesos quieren robar las galletas de Santa." if quests["nieve"] == "new"
                         else "¿La revancha? ¡Esos pingüinos se están riendo de nosotros!")
                quests["nieve"] = "active"
                say(npc, [first,
                          "Quédate detrás del muro del fuerte. Cuando asomen por los agujeros, lánzales bolas con clic (o F).",
                          "Necesitas acertar a 12 en 45 segundos. ¡Pero no le des a Santa si asoma! ¿Listo?"], on_end=start_penguins)
        elif k == "patinador":
            say(npc, ["¡Yujuuu! Patinar es lo mejor. Entra en el hielo: ¡verás cómo resbalas!"])
        elif k == "santa":
            if santa_awake:
                say(npc, ["¡Jo, jo, jo! Gracias otra vez. Esta noche el trineo es tuyo: ¡vuela por donde quieras! ¡Feliz Navidad!"])
            elif not greeted:
                say(npc, ["¡Jo, jo, jo! ¡Hola! ¿Has saludado ya a Chispa? Está dentro del Taller, la casa grande del centro.",
                          "Ve a verle primero y luego vuelve aquí: tengo un problema muy gordo..."])
            elif not briefed:
                briefed = True
                quests["regalos"] = "active"
                nq = NG - NL
                say(npc, [s.format(ng=NG, nl=NL, nq=nq) for s in SANTA_BRIEF], on_end=show_list_now)
            elif placed_n() < NG:
                lines = [f"Ya hay {placed_n()} de {NG} regalos bajo el árbol. ¡Sigue así!"]
                if carried_n():
                    lines.append(f"Llevas {carried_n()} en el saco: ve al gran árbol de la plaza y pulsa E para dejarlos.")
                left = [g for g in items if not g["got"]]
                if left:
                    g = random.choice(left)
                    lines.append(f"Una pista: {g['name'].lower()}, {g['hint']}." if g["where"] == "quest" else f"Una pista: busca {g['name'].lower()} {g['hint']}.")
                say(npc, lines)
            else:
                say(npc, FINAL_LINES, on_end=lambda: pending.append(("finale", None)))
        elif k in stall_by:
            st = stall_by[k]
            its_ = [x for x in items if x["stall"] == st["key"]]
            it = its_[0] if its_ else {"got": True, "name": ""}
            lines = [f"¡Hola! ¿Te apetece {st['food']}? ¡Invita la casa, que es Navidad!"]
            st["asked"] = st.get("asked", 0) + (1 if quests["regalos"] == "active" else 0)
            if quests["regalos"] == "active" and not it["got"] and st["asked"] < 2:
                lines.append("¿Regalos perdidos? Mmm... déjame pensar. Vuelve a preguntarme dentro de un rato, que ahora tengo mucha cola.")
                say(npc, lines, on_end=lambda: eat(st))
            elif quests["regalos"] == "active" and not it["got"]:
                lines.append(f"Por cierto... esta mañana encontré esto en la nieve: ¡{it['name'].lower()}! Seguro que es de la lista de Santa. Toma, llévatelo.")
                say(npc, lines, on_end=lambda: (eat(st), take_item(it)))
            else:
                if quests["regalos"] == "new" and not it["got"]:
                    lines.append("Esta mañana encontré un juguete en la nieve... Si alguien lo está buscando, que venga a verme.")
                say(npc, lines, on_end=lambda: eat(st))
        elif k in room_of:
            ri = room_of[k]
            lines = list(npc.lines[0])
            if quests["regalos"] == "active" and any(x["room"] == ri and not x["got"] for x in items):
                lines.append("¿Buscas los regalos de Santa? Yo que tú miraría bien por aquí dentro...")
            say(npc, lines)
        else:
            lines = npc.lines[npc.li % len(npc.lines)] if npc.lines else ["¡Felices fiestas!"]
            npc.li += 1
            say(npc, lines)

    def show_list_now():
        nonlocal list_auto
        list_auto = 5.0

    def talk_pino():
        nonlocal greeted
        if morning:
            if morning_done:
                say(None, ["¡Feliz Navidad, Elfi! ¿Damos una vuelta en el trineo de Santa? Está junto al establo."])
            else:
                left = [MORNING_QUESTS[q].lower() for q in MORNING_QUESTS if mq[q] != "done"]
                say(None, ["¡Feliz Navidad! Aún nos queda: " + ", ".join(left) + ".", "Pulsa M para ver en el mapa dónde está cada cosa."])
            return
        if not greeted:
            greeted = True
            say(None, INTRO_LINES)
        elif letter_got:
            say(None, ["¡Feliz Navidad! Pulsa L cuando quieras para volver a ver tu postal.",
                       "Y no te olvides: esta noche el trineo de Santa es tuyo. ¡Vuela por todo el pueblo!"])
        elif santa_awake:
            say(None, ["¡Has salvado la Navidad! Y antes de que te vayas... tengo algo para ti."], on_end=lambda: pending.append(("letter", None)))
        elif not briefed:
            say(None, ["¡Corre! Papá Noel te espera junto a su trineo, al lado del establo de los renos. ¡Él te lo explicará todo!"])
        elif placed_n() == NG:
            say(None, ["¡Todos los regalos bajo el árbol! ¡Corre a contárselo a Papá Noel!"])
        else:
            say(None, [f"Llevas {got_n()} de {NG} regalos recogidos y {placed_n()} bajo el gran árbol de la plaza.",
                       "Los vecinos con una exclamación dorada encima te darán un regalo si les ayudas. ¡Y pulsa TAB para ver la lista de Santa!"])

    # ----------------------------------------------------------- final 3D
    CIRC_A0, CIRC_R, CIRC_W = 2.82, 20.0, 0.55

    def circ(a):
        return PLAZA[0] + math.sin(a) * CIRC_R, PLAZA[1] + math.cos(a) * CIRC_R

    def sleigh_state(ft):
        """(x, y, z, yaw, pitch) del trineo durante el final."""
        x0, z0, a0 = SLEIGH_PARK
        if ft < 3:
            return x0, 0.0, z0 - 8 * ease(ft / 3), a0, 0.0
        cx0, cz0 = circ(CIRC_A0)
        circ_yaw0 = math.atan2(-math.cos(CIRC_A0), math.sin(CIRC_A0))
        if ft < 7:
            k = (ft - 3) / 4
            q = ease(k)
            x = lerp(x0, cx0, q)
            z = lerp(z0 - 8, cz0, q)
            app = math.atan2(cx0 - x0, cz0 - (z0 - 8))
            yw = angle_lerp(a0, app, min(1, k * 4)) if k < 0.5 else angle_lerp(app, circ_yaw0, (k - 0.5) * 2)
            return x, 16 * q, z, yw, 0.35 * math.sin(math.pi * k)
        if ft < 17:
            a = CIRC_A0 - (ft - 7) * CIRC_W
            x, z = circ(a)
            return x, 16 + 2 * math.sin(ft - 7), z, math.atan2(-math.cos(a), math.sin(a)), 0.0
        a = CIRC_A0 - 10 * CIRC_W
        x, z = circ(a)
        yw = math.atan2(-math.cos(a), math.sin(a))
        k = ft - 17
        return x + math.sin(yw) * k * 12, 16 + 2 * math.sin(10) + k * 7, z + math.cos(yw) * k * 12, yw, 0.35

    def start_finale():
        nonlocal finale, mount
        finale = {"t": 0.0}
        mount = None
        toast[1] = 0                  # el final empieza limpio, sin avisos pendientes
        sl.update(x=SLEIGH_PARK[0], z=SLEIGH_PARK[1], yaw=SLEIGH_PARK[2], y=0.0, vy=0.0, v=0.0)
        audio.play("whistle")

    def cam_boom(ox, oy, oz, yaw_, dist, hgt):
        fx, fz = math.sin(yaw_), math.cos(yaw_)
        near_c = [c for c in world.col if c[0] < ox + 13 and c[2] > ox - 13 and c[1] < oz + 13 and c[3] > oz - 13]
        dd = dist
        k = 0.8
        while k <= dist:
            x_, z_ = ox - fx * k, oz - fz * k
            if any(a - 0.3 < x_ < c + 0.3 and b - 0.3 < z_ < d + 0.3 for (a, b, c, d) in near_c):
                dd = max(1.3, k - 0.6)
                break
            k += 0.4
        return np.array([ox - fx * dd, oy + hgt * (0.6 + 0.4 * dd / dist), oz - fz * dd])

    def dismount():
        nonlocal mount, px, pz, vx, vz
        b = deer if mount == "reno" else sl
        fx, fz = math.sin(b["yaw"]), math.cos(b["yaw"])
        rx, rz = math.cos(b["yaw"]), -math.sin(b["yaw"])
        prev = mount
        mount = None
        side = 1.6 if prev == "reno" else 2.1
        for (ox, oz) in ((side, 0), (-side, 0), (0, -2.2), (side * 1.6, 1.0), (-side * 1.6, 1.0), (0, -3.5)):
            cx_, cz_ = b["x"] + rx * ox + fx * oz, b["z"] + rz * ox + fz * oz
            if not collide(cx_, cz_):
                px, pz = cx_, cz_
                vx = vz = 0.0
                b["v"] = 0.0
                audio.play("flip")
                return
        mount = prev
        show_toast("Aquí no hay sitio para bajar: muévete un poco", 2.5)

    grab(True)
    while True:
        dt = tick()
        t += dt
        frames += 1
        e_pressed = False
        throw = False
        jump_req = False
        menu_action = None
        for e in events():
            if e.type == pygame.KEYDOWN:
                if e.key == pygame.K_ESCAPE:
                    if show_map and not paused:
                        show_map = False
                    else:
                        paused = not paused
                        grab(not paused)
                elif e.key == pygame.K_q and paused:
                    return
                elif e.key == pygame.K_m and not paused and intro <= 0:
                    show_map = not show_map
                    if show_map:
                        audio.play("pop") if "pop" in getattr(audio, "sfx", {}) else None
                elif e.key == pygame.K_e:
                    e_pressed = True
                elif e.key == pygame.K_f:
                    throw = True
                elif e.key == pygame.K_TAB:
                    show_list = not (show_list or list_auto > 0)
                    list_auto = 0.0
                elif e.key in (pygame.K_F5, pygame.K_v):   # V: para teclados de Mac (F5 necesita fn)
                    view3 = not view3
                    show_toast("Tercera persona: así se ve a Elfi" if view3 else "Primera persona: ves con los ojos de Elfi", 2)
                elif e.key == pygame.K_n and intro <= 0:
                    day_target = 0.0 if day_target > 0.5 else 1.0
                    show_toast("Sale el sol sobre el Polo Norte..." if day_target > 0.5 else "Cae la noche y se encienden las luces...", 3)
                elif e.key == pygame.K_l and letter_got and not dlg.active:
                    pending.append(("letter", None))
                elif e.key in (pygame.K_SPACE, pygame.K_RETURN):
                    if dlg.active:
                        dlg.advance()
                    elif intro > 0:
                        intro = 0
                    elif finale and finale["t"] > 4:
                        finale["t"] = max(finale["t"], 22.5)
                    else:
                        jump_req = True
            elif e.type == pygame.MOUSEBUTTONDOWN:
                if paused:
                    for rr_, key_ in menu_hits:
                        if rr_.collidepoint(e.pos):
                            menu_action = key_
                elif not grabbed:
                    grab(True)
                elif dlg.active:
                    dlg.advance()
                elif e.button == 1:
                    throw = True
            elif e.type == pygame.MOUSEMOTION and grabbed and not paused and intro <= 0 and not dlg.active and not finale:
                yaw += e.rel[0] * 0.0028
                pitch = clamp(pitch - e.rel[1] * 0.0028, -1.2, 1.2)

        if menu_action == "continuar":
            paused = False
            grab(True)
        elif menu_action == "salir":
            return
        elif menu_action == "musica":
            audio.toggle()
        elif menu_action == "noche":
            day_target = 0.0 if day_target > 0.5 else 1.0
            show_toast("Sale el sol sobre el Polo Norte..." if day_target > 0.5 else "Cae la noche y se encienden las luces...", 3)
        elif menu_action == "tercera":
            view3 = not view3
        elif menu_action == "pantalla":
            toggle_fullscreen()
        elif menu_action == "manana":
            paused = False
            grab(True)
            start_morning()
        elif menu_action in OPTS:
            OPTS[menu_action] = not OPTS[menu_action]

        if start_m and frames > 2:
            start_m = False
            start_morning()
        if morning_card > 0:
            morning_card -= dt
        if morning and not m_said and morning_card <= 0.9:
            m_said = True
            say(None, MORNING_INTRO)

        # ---------------- modo test: recorrido automático por el pueblo
        if TEST:
            script = [(0, 36, math.pi, None), (0, 8.5, math.pi, None), (0, 6.7, math.pi, "e"), (0, 4.4, math.pi, None),
                      (2.2, -1.0, math.pi / 2, None), (9, -1, math.pi / 2, "e"), (2.0, 55.3, 0, "e"), (-2.5, 55.5, 0, "e"), (8.6, 13.2, math.pi / 2, "e"),
                      (-8.3, 9.3, -math.pi / 2, "e"), (0, 0, 0, "room:jugueteria"), (0, 0, 0, "item:tren"), (0, 0, 0, "exit"),
                      (0, 0, 0, "room:elfos"), (0, 0, 0, "walk"), (0, 0, 0, "exit"), (0, 0, 0, "room:sastreria"), (0, 0, 0, "item:muneca"), (0, 0, 0, "exit"),
                      (0, 0, 0, "room:panaderia"), (0, 0, 0, "walk"), (0, 0, 0, "exit"), (0, 0, 0, "stall:chocolate"),
                      (0, 0, 0, "item:patines"), (0, 0, 0, "arbol"), (0, 0, 0, "day"), (0, 0, 0, "reno"), (0, 0, 0, "galope"),
                      (0, 0, 0, "bajar"), (0, 0, 0, "trineo"), (0, 0, 0, "night"), (0, 0, 0, "tren"), (0, 0, 1.5, "throw"), (0, 0, 0, "fin_tren"),
                      (20.0, -5.5, math.pi / 2, "e"), (20.0, 29.0, math.pi / 2, "e"), (30, 29.5, 0, "peng"),
                      (0, 0, 2.5, "copito"), (-30, 16, 0.2, None), (0, 0, 0, "todo"), (9, -1, math.pi / 2, "e"), (0, 40, 0.0, None)]
            step = frames // 30
            if step < len(script):
                act = script[step][3] or ""
                if frames % 30 == 0:
                    while dlg.active:
                        dlg.chars = 1e9
                        dlg.advance()
                    intro = 0
                    pitch = 0.1 * math.sin(step)
                    if act in ("", "e", "throw", "peng"):
                        px, pz, yaw = script[step][:3]
                    if act == "e":
                        e_pressed = True
                    elif act == "copito":
                        px, pz, yaw = copito["x"] + 1.2, copito["z"] + 1.2, 2.5
                        e_pressed = True
                    elif act.startswith("room:"):
                        rm = [r_ for r_ in world.rooms if r_["kind"] == act[5:]][0]
                        px, pz = rm["out"]
                        yaw = rm["out_yaw"] + math.pi
                        e_pressed = True
                    elif act.startswith("item:"):
                        it = [i_ for i_ in items if i_["key"] == act[5:]][0]
                        if quests["regalos"] == "new":
                            quests["regalos"] = "active"
                        px, pz, yaw = it["x"] + 0.7, it["z"] + 0.3, -math.pi / 2
                    elif act == "exit" and cur_room is not None:
                        rm = world.rooms[cur_room]
                        px, pz, yaw = rm["exit"][0], rm["exit"][1] - 0.6, 0.0
                        e_pressed = True
                    elif act.startswith("stall:"):
                        n = npc_by["st_" + act[6:]]
                        sty = stall_by[n.key]["yaw"]
                        px, pz, yaw = n.x + math.sin(sty) * 1.7, n.z + math.cos(sty) * 1.7, sty + math.pi
                        e_pressed = True
                    elif act == "walk":
                        nm_ = world.rooms[cur_room]["name"] if cur_room is not None else "?"
                        if collide(px, pz):
                            raise RuntimeError(f"apareces dentro de un mueble en {nm_}")
                        if all(collide(px + dx_, pz + dz_) for dx_, dz_ in ((0, -0.3), (0.3, 0), (-0.3, 0), (0, 0.3))):
                            raise RuntimeError(f"no se puede caminar dentro de {nm_}")
                        print(f"[test] {nm_}: se puede caminar")
                    elif act == "arbol":
                        px, pz, yaw = 0.0, 28.0 - 4.2, 0.0
                        e_pressed = True
                    elif act == "day":
                        day = day_target = 1.0
                        px, pz, yaw = 0.0, 12.0, 0.0
                    elif act == "night":
                        day = day_target = 0.0
                    elif act == "reno":
                        px, pz, yaw = deer["x"] - 1.6, deer["z"], math.pi / 2
                        e_pressed = True
                    elif act == "galope":
                        deer["v"] = 9.0
                    elif act == "bajar":
                        e_pressed = True
                    elif act == "trineo":
                        px, pz, yaw = sl["x"] + 2.4, sl["z"], -math.pi / 2
                        e_pressed = True
                    elif act == "volar":
                        sl["y"], sl["v"] = 12.0, 14.0
                    elif act == "volar2":
                        yaw += 2.0
                        sl["y"], sl["v"] = 22.0, 16.0
                    elif act == "aterrizar":
                        sl.update(x=20.0, z=8.0, y=0.0, vy=0.0, v=0.0)
                    elif act == "tren":
                        riding = True
                        ride_prev_yaw = train.seat()[2]
                        if quests["tren"] == "new":
                            quests["tren"] = "active"
                        train.state, train.v = "run", 8.0
                    elif act == "fin_tren":
                        riding = False
                        px, pz = 0.0, 36.0
                    elif act == "todo":
                        for q in list(quests):
                            if quests[q] != "done" and q != "regalos":
                                complete(q)
                        for it in items:
                            it["got"] = True
                        place_gifts()
                if act in ("throw", "peng") and frames % 6 == 0:
                    throw = True
                if act == "peng" and frames % 30 == 1 and pg is None:
                    start_penguins()
            if step >= len(script) + 1 and finale is None and not santa_awake and not dlg.active:
                start_finale()
            if letter_got and mount == "trineo":
                if "fl0" not in det:
                    det["fl0"] = frames
                fl = frames - det["fl0"]
                if fl == 20:
                    sl["y"], sl["v"] = 14.0, 14.0
                if fl == 50:
                    yaw += 1.5
                    sl["y"], sl["v"] = 24.0, 16.0
            if letter_got and mount == "trineo" and frames - det.get("fl0", frames) > 80 and not morning:
                start_morning()
                det["m0"] = frames
            if morning and "m0" in det:
                mf = frames - det["m0"]
                if mf > 0 and mf % 30 == 0:
                    morning_card = min(morning_card, 0.5) if mf > 60 else morning_card
                    while dlg.active:
                        dlg.chars = 1e9
                        dlg.advance()
                    vec_ = [n_.key for n_ in npcs if n_.key not in room_of and n_.key not in stall_by and n_.key != "santa"][:6]
                    mscript = [("abrir", None)] * 3 + [("npc", k_) for k_ in vec_] + [("stall", "st_chocolate")] + [("muneco", None)] * 3 + [("npc", "santa")]
                    mi = mf // 30 - 3
                    if 0 <= mi < len(mscript):
                        kind_, arg_ = mscript[mi]
                        if kind_ == "abrir":
                            px, pz, yaw = PLAZA[0] + 1.0, PLAZA[1] - 4.4, 0.0
                        elif kind_ == "npc":
                            n_ = npc_by[arg_]
                            px, pz, yaw = n_.x - 1.3, n_.z, math.pi / 2
                        elif kind_ == "stall":
                            n_ = npc_by[arg_]
                            sty = stall_by[arg_]["yaw"]
                            px, pz, yaw = n_.x + math.sin(sty) * 1.7, n_.z + math.cos(sty) * 1.7, sty + math.pi
                        elif kind_ == "muneco":
                            px, pz, yaw = snow_spot[0] - 1.6, snow_spot[1] - 1.0, 1.0
                        e_pressed = True
            if morning_done and "m0" in det and not dlg.active and frames - det["m0"] > 30 * 21:
                print(f"[test] manana OK - regalos={m_open}/3, vecinos={len(m_greet)}, muneco={m_snow}/3, misiones_manana={sum(v == 'done' for v in mq.values())}/5")
                print(f"[test] OK - frames={frames}, caras 3D={world.nfaces}, casas={len(world.rooms)}, misiones={quests_done()}/{NQ}, "
                      f"bajo_arbol={placed_n()}/{NG}, vuelo={mount}, "
                      f"final={santa_awake}, carta={letter_got}, cartas={len(delivered)}, copito={copito['state']}, "
                      f"regalos={sum(g['got'] for g in items)}/{NG}, reno=({deer['x']:.1f},{deer['z']:.1f}), trineo=({sl['x']:.1f},{sl['z']:.1f})")
                return
            if morning and "m0" in det and frames - det["m0"] > 30 * 40:
                raise RuntimeError(f"la mañana no se completó: {mq}, vecinos={m_greet}")
            if frames > 9000:
                raise RuntimeError("el test no llegó al final")

        if e_pressed and dlg.active:
            dlg.advance()
            e_pressed = False
        dlg.update(dt)

        if paused:
            mx_, my_ = mouse_hud()
            r = pygame.Rect(W / 2 - 420, H / 2 - 290, 840, 580)
            panel(screen, r, (20, 30, 62), 246, radius=24)
            text(screen, "PAUSA", 52, (255, 230, 150), (W / 2, r.y + 40), bold=True)
            pygame.draw.line(screen, (240, 205, 115), (r.x + 30, r.y + 74), (r.right - 30, r.y + 74), 1)
            sw = [("musica", "Música", bool(getattr(audio, "music_on", False))), ("noche", "Noche", day_target < 0.5),
                  ("tercera", "Ver a Elfi (tercera persona)", view3), ("pantalla", "Pantalla completa", is_fullscreen()),
                  ("nombres", "Nombres sobre la gente", OPTS["nombres"])]
            if GPU:
                sw += [("luces", "Farolas y ventanas que iluminan", OPTS["luces"]), ("sombras", "Sombras", OPTS["sombras"])]
            menu_hits = []
            text(screen, "OPCIONES  (haz clic para cambiar)", 17, (255, 225, 160), (r.x + 40, r.y + 96), anchor="midleft", bold=True)
            for k, (key_, lab, on) in enumerate(sw):
                yy = r.y + 132 + k * 45
                row = pygame.Rect(r.x + 26, yy - 20, 430, 40)
                hov = row.collidepoint(mx_, my_)
                if hov:
                    highlight(screen, row)
                text(screen, lab, 21, (245, 245, 255), (row.x + 14, yy), anchor="midleft")
                draw_switch(screen, row.right - 76, yy, on, hov)
                menu_hits.append((row, key_))
            if not morning:
                bm = pygame.Rect(r.x + 40, r.y + 440, 400, 46)
                draw_button(screen, bm, "Ir a la mañana del 25 de diciembre", (190, 110, 40), bm.collidepoint(mx_, my_))
                menu_hits.append((bm, "manana"))
            cx0 = r.x + 492
            text(screen, "CONTROLES", 17, (255, 225, 160), (cx0, r.y + 96), anchor="midleft", bold=True)
            rows = [("WASD", "moverse"), ("Ratón", "mirar"), ("Shift", "correr"), ("E", "hablar · entrar · montar"),
                    ("Clic / F", "lanzar"), ("Espacio", "saltar / subir"), ("C", "bajar con el trineo"), ("TAB", "lista de Santa"),
                    ("M", "mapa de misiones"), ("L", "ver la postal"), ("V/F5", "cámara"), ("ESC", "este menú")]
            for k, (kk, lab) in enumerate(rows):
                yy = r.y + 130 + k * 30
                kw = keycap(screen, kk, cx0, yy, 24)
                text(screen, lab, 18, (225, 228, 245), (cx0 + kw + 10, yy), anchor="midleft")
            b1 = pygame.Rect(0, 0, 250, 50)
            b1.center = (W / 2 - 140, r.bottom - 44)
            b2 = pygame.Rect(0, 0, 250, 50)
            b2.center = (W / 2 + 140, r.bottom - 44)
            draw_button(screen, b1, "Continuar", (40, 130, 70), b1.collidepoint(mx_, my_))
            draw_button(screen, b2, "Salir del juego", (150, 40, 50), b2.collidepoint(mx_, my_))
            menu_hits += [(b1, "continuar"), (b2, "salir")]
            pygame.display.flip()
            continue

        # ---------------- día y noche
        day += (day_target - day) * min(1.0, dt * 0.7)
        if abs(day - day_target) < 0.002:
            day = day_target
        fog_now = lerpc(FOG, FOG_DAY, day)
        light_now = lerp(0.9, 1.12, day)
        glow_k = round(lerp(1.0, 0.3, day) * 8) / 8
        OPTS["_manana"] = morning
        if morning:
            fog_now = lerpc(fog_now, (240, 214, 202), 0.5 * day)
        boost = max(0.0, boost - dt)

        # ---------------- tren
        train.update(dt)
        if train.just_left:
            audio.play("whistle")

        # ---------------- cámara y movimiento
        keys = pygame.key.get_pressed()
        if intro > 0:
            intro -= dt
            k = 1 - intro / INTRO_T
            a0 = 2.2

            def orbit(kk):
                a = a0 + kk * 2.4
                return np.array([math.sin(a) * 70, 32 - kk * 10, 25 + math.cos(a) * 70])
            if k < 0.68:
                cam.pos = orbit(k)
                cam.look_at((0, 4, 22))
            else:
                q = ease((k - 0.68) / 0.32)
                p0 = orbit(0.68)
                tmp = Camera()
                tmp.pos = p0
                tmp.look_at((0, 4, 22))
                end_ = cam_boom(px, 0.0, pz, yaw, 3.6, 2.2) if view3 else np.array([px, 1.7, pz])
                cam.pos = p0 + (end_ - p0) * q
                cam.yaw = angle_lerp(tmp.yaw, yaw, q)
                cam.pitch = lerp(tmp.pitch, pitch - (0.12 if view3 else 0.0), q)
        elif finale:
            finale["t"] += dt
            ft = finale["t"]
            sx_, sy_, sz_, _, _ = sleigh_state(ft)
            cam.pos = np.array([PLAZA[0], 2.8, PLAZA[1] - 13]) if ft > 3 else np.array([SLEIGH_PARK[0] - 3, 2.4, SLEIGH_PARK[1] + 10])
            cam.look_at((sx_, sy_ + 1.2, sz_))
            if ft > 6 and random.random() < dt * 2.2:
                fireworks["rockets"].append([PLAZA[0] + random.uniform(-25, 25), 1.0, PLAZA[1] + random.uniform(-10, 30),
                                             random.uniform(-1, 1), random.uniform(17, 23), random.uniform(-1, 1),
                                             random.choice([(255, 80, 80), (80, 255, 120), (100, 160, 255), (255, 220, 80), (255, 120, 240), (255, 255, 255)])])
            if ft > 24:
                finale = None
                santa_awake = True
                px, pz, yaw, pitch = 9.0, 4.0, math.pi * 0.85, 0.0
                elfi_out = (px + math.sin(yaw) * 2.4, pz + math.cos(yaw) * 2.4)
                show_toast("¡FELIZ 25 DE DICIEMBRE!", 5)
                say(None, ["¡Lo has conseguido! ¡Santa ya vuela por todo el mundo repartiendo regalos!",
                           "He venido corriendo desde el taller porque tengo algo para ti...",
                           "Es un sobre muy especial, para mi pequeña elfa... ¡con una postal dentro! ¡Ábrelo!"], on_end=lambda: pending.append(("letter", None)))
        else:
            shift = keys[pygame.K_LSHIFT] or keys[pygame.K_RSHIFT]
            fwd = (keys[pygame.K_w] or keys[pygame.K_UP]) - (keys[pygame.K_s] or keys[pygame.K_DOWN])
            if dlg.active:
                vx = vz = 0.0
                deer["v"] = 0.0
                sl["v"] *= math.exp(-3 * dt)
            elif riding:
                pass
            elif mount == "reno":
                turn = (keys[pygame.K_d] or keys[pygame.K_RIGHT]) - (keys[pygame.K_a] or keys[pygame.K_LEFT])
                yaw += turn * 2.1 * dt
                vmax = (14.0 if shift else 9.5) * (1.25 if boost > 0 else 1.0)
                target = vmax if fwd > 0 else (-3.0 if fwd < 0 else 0.0)
                deer["v"] += clamp(target - deer["v"], -16 * dt, 9 * dt)
                nx_ = deer["x"] + math.sin(yaw) * deer["v"] * dt
                nz_ = deer["z"] + math.cos(yaw) * deer["v"] * dt
                if not collide(nx_, deer["z"], 0.5):
                    deer["x"] = nx_
                else:
                    deer["v"] *= 0.3
                if not collide(deer["x"], nz_, 0.5):
                    deer["z"] = nz_
                else:
                    deer["v"] *= 0.3
                g0 = floor_h(deer["x"], deer["z"])
                if keys[pygame.K_SPACE] and deer["y"] <= g0 + 0.02:
                    deer["vy"] = 7.5
                    audio.play("flip")
                deer["vy"] -= 22 * dt
                deer["y"] += deer["vy"] * dt
                if deer["y"] < g0:
                    deer["y"], deer["vy"] = g0, 0.0
                deer["yaw"] = yaw
                px, pz = deer["x"], deer["z"]
            elif mount == "trineo":
                turn = (keys[pygame.K_d] or keys[pygame.K_RIGHT]) - (keys[pygame.K_a] or keys[pygame.K_LEFT])
                yaw += turn * 1.5 * dt
                vmax = 26.0 if shift else 16.0
                if fwd > 0:
                    sl["v"] = min(vmax, sl["v"] + 9 * dt)
                elif fwd < 0:
                    sl["v"] = max(-4.0, sl["v"] - 12 * dt)
                else:
                    sl["v"] *= math.exp(-0.7 * dt)
                climb = keys[pygame.K_SPACE] - (keys[pygame.K_c] or keys[pygame.K_LCTRL])
                sl["vy"] += (climb * 8.0 - sl["vy"]) * min(1, dt * 3)
                sl["y"] = clamp(sl["y"] + sl["vy"] * dt, 0.0, 45.0)
                if sl["y"] <= 0.0 and sl["vy"] < 0:
                    sl["vy"] = 0.0
                nx_ = sl["x"] + math.sin(yaw) * sl["v"] * dt
                nz_ = sl["z"] + math.cos(yaw) * sl["v"] * dt
                low = sl["y"] < 5.5
                if abs(nx_) > 110 or (low and collide(nx_, sl["z"], 0.7)):
                    sl["v"] *= 0.2
                else:
                    sl["x"] = nx_
                if abs(nz_ - 12) > 110 or (low and collide(sl["x"], nz_, 0.7)):
                    sl["v"] *= 0.2
                else:
                    sl["z"] = nz_
                sl["yaw"] = yaw
                px, pz = sl["x"], sl["z"]
            else:
                yaw += (keys[pygame.K_RIGHT] - keys[pygame.K_LEFT]) * 2.2 * dt
                if keys[pygame.K_PAGEUP]:
                    pitch = clamp(pitch + dt, -1.2, 1.2)
                if keys[pygame.K_PAGEDOWN]:
                    pitch = clamp(pitch - dt, -1.2, 1.2)
                strafe = keys[pygame.K_d] - keys[pygame.K_a]
                spd = (7.5 if shift else 4.2) * (1.4 if boost > 0 else 1.0)
                fx, fz = math.sin(yaw), math.cos(yaw)
                rx, rz = math.cos(yaw), -math.sin(yaw)
                mvx, mvz = fx * fwd + rx * strafe, fz * fwd + rz * strafe
                ln = math.hypot(mvx, mvz)
                if ln > 0:
                    mvx, mvz = mvx / ln, mvz / ln
                if on_ice(px, pz):
                    vx += mvx * 6.0 * dt
                    vz += mvz * 6.0 * dt
                    damp = math.exp(-0.35 * dt)
                    vx, vz = vx * damp, vz * damp
                    sp_ = math.hypot(vx, vz)
                    if sp_ > 9:
                        vx, vz = vx / sp_ * 9, vz / sp_ * 9
                else:
                    vx, vz = mvx * spd, mvz * spd
                nx_, nz_ = px + vx * dt, pz + vz * dt
                stuck = collide(px, pz)
                if stuck or not collide(nx_, pz):
                    px = nx_
                else:
                    vx = -vx * 0.3
                if stuck or not collide(px, nz_):
                    pz = nz_
                else:
                    vz = -vz * 0.3
            # salto (solo a pie)
            if mount is None and not riding and not dlg.active:
                if jump_req and jump_y <= 0.0:
                    jump_v = 5.4
                    audio.play("pop")
                if jump_y > 0.0 or jump_v > 0.0:
                    jump_v -= 15.0 * dt
                    jump_y += jump_v * dt
                    if jump_y <= 0.0:
                        jump_y, jump_v = 0.0, 0.0
            else:
                jump_y, jump_v = 0.0, 0.0
            # paso, huellas y vaho de Elfi
            if mount is None and not riding:
                sp_walk = math.hypot(vx, vz) if not dlg.active else 0.0
                walk_ph += sp_walk * dt * 2.6
                out_ = not (-6 < px < 6 and -6 < pz < 6) and px < ROOM_X - 50
                if out_ and jump_y <= 0 and sp_walk > 0.3:
                    print_acc += sp_walk * dt
                    if print_acc > 0.45:
                        print_acc = 0.0
                        print_side = -print_side
                        prints.append([px + math.cos(yaw) * 0.11 * print_side, pz - math.sin(yaw) * 0.11 * print_side, yaw, t])
                        if len(prints) > 70:
                            prints.pop(0)
                breath_t -= dt
                if out_ and breath_t <= 0 and view3:
                    breath_t = random.uniform(1.6, 2.4)
                    fx_, fz_ = math.sin(yaw), math.cos(yaw)
                    for k_ in range(4):
                        breath.append([px + fx_ * 0.24, floor_h(px, pz) + jump_y + 1.08, pz + fz_ * 0.24, -k_ * 0.07,
                                       fx_ * 0.35 + vx * 0.8, fz_ * 0.35 + vz * 0.8])
            if riding:
                sxx, szz, syaw = train.seat()
                yaw += (syaw - ride_prev_yaw + math.pi) % (2 * math.pi) - math.pi
                ride_prev_yaw = syaw
                px, pz = sxx, szz
                cam.pos = np.array([px, 2.05, pz])
                cam.pitch = pitch
            elif mount == "reno" and not view3:
                cam.pos = np.array([px + math.sin(yaw) * 0.25, deer["y"] + 2.35, pz + math.cos(yaw) * 0.25])
                cam.pitch = pitch
            elif mount == "reno":
                cam.pos = cam_boom(px, deer["y"], pz, yaw, 5.2, 2.9)
                cam.pitch = clamp(pitch, -0.7, 0.5) - 0.2
            elif mount == "trineo" and not view3:
                ss_, cs_ = math.sin(yaw), math.cos(yaw)
                cam.pos = np.array([px - ss_ * 0.6, sl["y"] + 2.0, pz - cs_ * 0.6])
                cam.pitch = pitch
            elif mount == "trineo":
                if sl["y"] < 3.0:
                    cam.pos = cam_boom(px, sl["y"], pz, yaw, 9.5, 4.2)
                else:
                    cy_ = max(sl["y"] + 4.2, floor_h(px - math.sin(yaw) * 9.5, pz - math.cos(yaw) * 9.5) + 1.0)
                    cam.pos = np.array([px - math.sin(yaw) * 9.5, cy_, pz - math.cos(yaw) * 9.5])
                cam.pitch = clamp(pitch, -0.7, 0.5) - 0.22
            else:
                if train.blocks(px, pz):
                    r_, th_ = track_polar(px, pz)
                    nr = TRACK_R - 1.6 if r_ < TRACK_R else TRACK_R + 1.6
                    px = TRACK_C[0] + math.sin(th_) * nr
                    pz = TRACK_C[1] + math.cos(th_) * nr
                    show_toast("¡Cuidado con el tren!", 2)
                moving = math.hypot(vx, vz) > 0.5 and not on_ice(px, pz)
                bob = math.sin(t * 9) * 0.03 if moving else 0
                if view3:
                    in_house = (-6 < px < 6 and -6 < pz < 6) or px > ROOM_X - 50
                    dist_, hgt_ = (2.6, 1.75) if in_house else (3.6, 2.2)
                    if px > ROOM_X - 50:          # casas pequeñas: cámara más alta, mirando un poco hacia abajo
                        dist_, hgt_ = 2.9, 2.5
                    cam.pos = cam_boom(px, floor_h(px, pz) + jump_y * 0.55, pz, yaw, dist_, hgt_)
                    cam.pitch = clamp(pitch, -0.9, 0.6) - 0.12
                    # dentro de una casa la cámara no se sale por la puerta
                    if -6 < px < 6 and -6 < pz < 6:
                        cam.pos[0] = clamp(cam.pos[0], -5.55, 5.55)
                        cam.pos[2] = clamp(cam.pos[2], -5.55, 5.55)
                    elif px > ROOM_X - 50:
                        for rm in world.rooms:
                            if abs(px - rm["ox"]) < 20:
                                cam.pos[0] = clamp(cam.pos[0], rm["ox"] - rm["hw"] + 0.3, rm["ox"] + rm["hw"] - 0.3)
                                cam.pos[2] = clamp(cam.pos[2], rm["oz"] - rm["hd"] + 0.3, rm["oz"] + rm["hd"] - 0.3)
                                cam.pos[1] = min(cam.pos[1], rm["Hc"] - 0.3)
                                cam.pitch = clamp(pitch, -0.9, 0.5) - 0.32
                    dd_ = math.hypot(cam.pos[0] - px, cam.pos[2] - pz)
                    cam_close = dd_ < 1.6
                    if cam_close:     # tan cerca que taparía la vista: se mira por encima del hombro
                        cam.pos = np.array([px - math.sin(yaw) * 0.25, floor_h(px, pz) + 1.75 + jump_y, pz - math.cos(yaw) * 0.25])
                        cam.pitch = pitch
                else:
                    cam.pos = np.array([px, 1.7 + floor_h(px, pz) + (0 if jump_y > 0 else bob) + jump_y, pz])
                    cam.pitch = pitch
            cam.yaw = yaw

        inside = mount is None and -6 < px < 6 and -6 < pz < 6 and cam.pos[1] < 4
        near_door = mount is None and math.hypot(px, pz - 6) < 16 and cam.pos[1] < 6
        cur_room = None
        if px > ROOM_X - 50:
            for ri, rm in enumerate(world.rooms):
                if abs(px - rm["ox"]) < 20:
                    cur_room = ri
        outdoor = not inside and cur_room is None

        # ---------------- NPCs y Copito
        for n in npcs:
            n.update(dt, px, pz, dlg.active and dlg.who == n.key)
        if copito["state"] == "follow" and cur_room is None:
            dx, dz = px - copito["x"], pz - copito["z"]
            d = math.hypot(dx, dz)
            if d > 2.6:
                st_ = min(d - 2.6, (8.5 if mount else 5.5) * dt)
                copito["x"] += dx / d * st_
                copito["z"] += dz / d * st_
            if d > 30:      # si te alejas mucho (por ejemplo en el tren), Copito corre detrás
                copito["x"], copito["z"] = px - math.sin(yaw) * 3, pz - math.cos(yaw) * 3
            copito["yaw"] = angle_lerp(copito["yaw"], math.atan2(dx, dz), min(1, dt * 5))
            if math.hypot(copito["x"] - STABLE_HOME[0], copito["z"] - STABLE_HOME[1]) < 5:
                copito["state"] = "home"
                copito["x"], copito["z"] = COPITO_SLOT
                copito["yaw"] = -math.pi / 2
                if quests["reno"] != "done":
                    say(npc_by["pastora"], ["¡COPITO! ¡Estás bien! Gracias, gracias, gracias. Ya está en su sitio del establo."],
                        on_end=lambda: complete("reno"))
        elif copito["state"] == "lost":
            copito["wt"] -= dt
            if copito["wt"] <= 0:
                copito["wt"] = random.uniform(2, 5)
                hx, hz = copito["home"]
                copito["tx"], copito["tz"] = hx + random.uniform(-4, 4), hz + random.uniform(-4, 4)
            dx, dz = copito["tx"] - copito["x"], copito["tz"] - copito["z"]
            d = math.hypot(dx, dz)
            if d > 0.2:
                copito["x"] += dx / d * min(d, 1.0 * dt)
                copito["z"] += dz / d * min(d, 1.0 * dt)
                copito["yaw"] = angle_lerp(copito["yaw"], math.atan2(dx, dz), min(1, dt * 3))

        # ---------------- la lista de Santa
        det_level = None
        if quests["regalos"] == "active":
            can_pick = not riding and not (mount == "trineo" and sl["y"] > 1.5)
            for it in items:
                if not it["got"] and it["where"] in ("room", "open") and can_pick and math.hypot(px - it["x"], pz - it["z"]) < 1.3:
                    take_item(it)
            left = [it for it in items if not it["got"] and it["where"] != "quest"]
            if left and intro <= 0 and not finale:
                ref = world.rooms[cur_room]["out"] if cur_room is not None else (px, pz)
                ds = []
                for it in left:
                    if cur_room is not None and it["room"] == cur_room:
                        ds.append(math.hypot(px - it["x"], pz - it["z"]))
                    else:
                        ds.append(math.hypot(ref[0] - it["beacon"][0], ref[1] - it["beacon"][1]) + (4.0 if cur_room is not None else 0.0))
                det_level = None     # sin campanita: hay que buscar a ojo
        for tg in targets:
            tg["hop"] = max(0.0, tg["hop"] - dt)

        # ---------------- bolas de nieve
        if throw and intro <= 0 and not finale and not dlg.active:
            cpch = math.cos(cam.pitch + (0.2 if mount else 0.0))
            dirv = np.array([math.sin(yaw) * cpch, math.sin(cam.pitch + (0.2 if mount else 0.0)), math.cos(yaw) * cpch])
            p0 = cam.pos + dirv * (3.5 if mount == "reno" else 6.0 if mount == "trineo" else 0.6) + np.array([0, -0.25, 0])
            if view3 and mount is None and not riding:
                p0 = np.array([px, floor_h(px, pz) + 1.35, pz]) + dirv * 0.5
            vel = dirv * 19 + np.array([0, 3.0, 0])
            kind = "snow"
            if riding:
                vel = vel + train.velocity() * 0.8
                if quests["tren"] == "active":
                    kind = "gift"
            elif mount == "reno":
                vel = vel + np.array([math.sin(yaw) * deer["v"], 0, math.cos(yaw) * deer["v"]])
            elif mount == "trineo":
                vel = vel + np.array([math.sin(yaw) * sl["v"], sl["vy"], math.cos(yaw) * sl["v"]])
            balls.append([p0, vel, 3.0, kind])
            audio.play("throw")
        for b in balls[:]:
            b[1][1] -= 9.8 * dt
            b[0] = b[0] + b[1] * dt
            b[2] -= dt
            x, y, z = b[0]
            hit = False
            if b[3] == "gift":
                for tg in targets:
                    if not tg["done"] and (x - tg["x"]) ** 2 + (z - tg["z"]) ** 2 < 1.15 ** 2 and y < 1.7:
                        tg["done"] = True
                        tg["hop"] = 0.8
                        hit = True
                        n = sum(q["done"] for q in targets)
                        audio.play("star")
                        show_toast(f"¡Dentro del saco! «¡Gracias!»  {n}/{NT}", 3)
                        if n == NT:
                            complete("tren")
                        break
            hit = hit or y < floor_h(x, z) or b[2] <= 0
            if not hit:
                for (a, bb, c, d, hh) in world.ball_col:
                    if a < x < c and bb < z < d and y < hh:
                        hit = True
                        break
            if not hit and pg is not None and pg["t"] > 0:
                for i, hl in enumerate(pg["holes"]):
                    if hl and not hl["hit"]:
                        up = clamp(min(hl["t"] / 0.25, (hl["dur"] - hl["t"]) / 0.25), 0, 1)
                        hx, hz = PEN_HOLES[i]
                        cy_ = 0.8 - 1.5 * (1 - up)
                        if up > 0.45 and (x - hx) ** 2 + (y - cy_) ** 2 + (z - hz) ** 2 < 0.65 ** 2:
                            hl["hit"] = True
                            hl["dur"] = min(hl["dur"], hl["t"] + 0.4)
                            hit = True
                            if hl["kind"] == "peng":
                                pg["score"] += 1
                                audio.play("hit")
                            else:
                                pg["score"] = max(0, pg["score"] - 3)
                                audio.play("bad")
                                show_toast("¡Ay! ¡A Santa no! -3", 2)
                            break
            if not hit:
                for n in npcs:
                    if (x - n.x) ** 2 + (z - n.z) ** 2 < 0.36 and 0 < y < n.height + 0.2:
                        hit = True
                        n.hop = 0.6
                        audio.play("pop")
                        if n.key == "santa":
                            show_toast("Santa: «¡Jo, jo, jo! ¡Eso me ha hecho cosquillas!»", 3)
                        else:
                            show_toast(f"{n.name}: «{random.choice(HIT_LINES)}»", 2.5)
                        break
            if hit:
                b[2] = -99
                for _ in range(8):
                    splats.append([np.array([x, max(y, floor_h(x, z) + 0.05), z]), np.array([random.uniform(-2, 2), random.uniform(0.5, 3), random.uniform(-2, 2)]), 0.5])
        balls = [b for b in balls if b[2] > -50]
        for s_ in splats:
            s_[1][1] -= 9.8 * dt
            s_[0] = s_[0] + s_[1] * dt
            s_[2] -= dt
        splats = [s_ for s_ in splats if s_[2] > 0]

        # ---------------- guerra de bolas con los pingüinos
        if pg is not None:
            pg["t"] += dt
            if pg["t"] < 0:
                c = int(-pg["t"]) + 1
                if c != pg["last_count"]:
                    pg["last_count"] = c
                    audio.play("talk")
            elif finale:
                pg = None                       # en el final no se avisa de nada
            elif math.hypot(px - FORT[0], pz - FORT[1]) > 22:
                pg = None
                show_toast("Te has alejado del fuerte: la guerra de bolas se ha cancelado", 3.5)
            else:
                pg["spawn"] -= dt
                if pg["spawn"] <= 0 and pg["t"] < pg["dur"] - 1:
                    pg["spawn"] = random.uniform(0.55, 1.1)
                    free_ = [i for i in range(6) if pg["holes"][i] is None]
                    if free_:
                        i = random.choice(free_)
                        pg["holes"][i] = {"kind": "santa" if random.random() < 0.15 else "peng", "t": 0.0, "dur": random.uniform(1.6, 2.4), "hit": False}
                        audio.play("pop")
                for i, hl in enumerate(pg["holes"]):
                    if hl:
                        hl["t"] += dt
                        if hl["t"] > hl["dur"]:
                            pg["holes"][i] = None
                if TEST and frames % 20 == 0:
                    for hl in pg["holes"]:
                        if hl and hl["kind"] == "peng" and not hl["hit"]:
                            hl["hit"] = True
                            pg["score"] += 1
                            break
                if pg["score"] >= pg["goal"] or pg["t"] >= pg["dur"]:
                    ok = pg["score"] >= pg["goal"]
                    sc = pg["score"]
                    pg = None
                    if ok:
                        say(npc_by["ventisca"], [f"¡{sc} pingüinos! ¡Han salido corriendo hacia el mar! ¡Eres un héroe de la nieve!"],
                            on_end=lambda: complete("nieve"))
                    else:
                        say(npc_by["ventisca"], [f"¡Solo {sc} de 12! Esos pingüinos son muy rápidos. Habla conmigo para intentarlo otra vez."])

        # ---------------- interacciones
        prompt = None
        if intro <= 0 and not finale and not dlg.active:
            cands = []
            if riding:
                cands.append((0, "E", "Bajar del tren" + (f" (parada: {STOP_NAMES[train.at]})" if train.state == "stop" else ""), ("getoff", None)))
            elif mount == "reno":
                cands.append((0, "E", "Bajar de Trueno", ("dismount", None)))
            elif mount == "trineo":
                if sl["y"] < 0.6:
                    cands.append((0, "E", "Bajar del trineo", ("dismount", None)))
            elif inside:
                d = math.hypot(px - ELF_POS[0], pz - ELF_POS[1])
                if d < 2.4 and elfi_out is None:
                    cands.append((d, "E", "Hablar con Chispa", ("pino", None)))
            elif cur_room is not None:
                rm = world.rooms[cur_room]
                d = math.hypot(px - rm["exit"][0], pz - rm["exit"][1])
                if d < 1.9:
                    cands.append((d, "E", "Salir a la calle", ("exit", cur_room)))
                for n in npcs:
                    d = math.hypot(px - n.x, pz - n.z)
                    if d < 2.6:
                        cands.append((d, "E", f"Hablar con {n.name}", ("npc", n)))
            else:
                if door_target == 0 and math.hypot(px, pz - 6.4) < 3.2:
                    cands.append((0.5, "E", "Llamar a la puerta del Taller", ("door", None)))
                for n in npcs:
                    d = math.hypot(px - n.x, pz - n.z)
                    if d < 2.6:
                        cands.append((d, "E", f"Hablar con {n.name}", ("npc", n)))
                for ri, rm in enumerate(world.rooms):
                    d = math.hypot(px - rm["out"][0], pz - rm["out"][1])
                    if d < 2.6:
                        cands.append((d * 0.3, "E", f"Entrar en {rm['name']}", ("enter", ri)))
                for (dn, dx_, dz_, can) in world.doors:
                    if not can and math.hypot(px - dx_, pz - dz_) < 2.2 and not dn.startswith("ESTACI"):
                        cands.append((0.4, None, f"{dn}: la puerta está cerrada", ("wait", None)))
                if elfi_out:
                    d = math.hypot(px - elfi_out[0], pz - elfi_out[1])
                    if d < 2.6:
                        cands.append((d, "E", "Hablar con Chispa", ("pino", None)))
                d = math.hypot(px - copito["x"], pz - copito["z"])
                if d < 2.8 and copito["state"] == "lost":
                    cands.append((d, "E", "Acariciar al reno", ("copito", None)))
                d = math.hypot(px - deer["x"], pz - deer["z"])
                if d < 2.6:
                    cands.append((d + 0.2, "E", "Montar en Trueno el reno", ("mount", "reno")))
                d = math.hypot(px - sl["x"], pz - sl["z"])
                if d < 3.3:
                    if santa_awake:
                        cands.append((d + 0.2, "E", "Volar con el trineo de Santa", ("mount", "trineo")))
                    else:
                        cands.append((d + 0.6, None, "El trineo de Santa: al final podrás volar con él", ("wait", None)))
                d = math.hypot(px - PLAZA[0], pz - PLAZA[1])
                if d < TREE_R and briefed and carried_n():
                    cands.append((0.1, "E", f"Dejar {carried_n()} regalo{'s' if carried_n() > 1 else ''} bajo el árbol", ("tree", None)))
                if morning and d < TREE_R + 1.0 and m_open < 3:
                    cands.append((0.1, "E", f"Abrir un regalo con tu nombre ({m_open + 1}/3)", ("abrir", None)))
                if morning and snow_spot and m_snow < 3:
                    d_ = math.hypot(px - snow_spot[0], pz - snow_spot[1])
                    if d_ < 2.8:
                        cands.append((d_, "E", ("Hacer la base del muñeco de nieve", "Poner la segunda bola", "Ponerle cabeza, nariz y sombrero")[m_snow],
                                      ("muneco", None)))
                if train.state == "stop":
                    sxx, szz, _ = train.seat()
                    d = math.hypot(px - sxx, pz - szz)
                    if d < 4.5:
                        cands.append((d, "E", "Subir al tren", ("board", None)))
                elif on_platform(px, pz):
                    cands.append((5, None, "Espera en el andén: el tren está de camino", ("wait", None)))
            if cands:
                cands.sort(key=lambda c: c[0])
                prompt = (cands[0][1], cands[0][2])
                if e_pressed:
                    kind, arg = cands[0][3]
                    if kind == "tree":
                        place_gifts()
                    elif kind == "abrir":
                        open_gift()
                    elif kind == "muneco":
                        build_snowman()
                    elif kind == "door":
                        door_target = 1.7
                        audio.play("door")
                        show_toast("¡Toc, toc! La puerta se abre... huele a galletas recién hechas")
                    elif kind == "pino":
                        talk_pino()
                    elif kind == "npc":
                        talk(arg)
                    elif kind == "enter":
                        rm = world.rooms[arg]
                        px, pz = rm["in"]
                        if collide(px, pz):
                            for dz_ in (-0.4, -0.8, -1.2, 0.3):
                                for dx_ in (0.0, 0.6, -0.6, 1.2, -1.2):
                                    if not collide(rm["in"][0] + dx_, rm["in"][1] + dz_):
                                        px, pz = rm["in"][0] + dx_, rm["in"][1] + dz_
                                        break
                                else:
                                    continue
                                break
                        yaw, pitch = math.pi, 0.0
                        vx = vz = 0.0
                        audio.play("door")
                        show_toast(f"{rm['name']}", 2.5)
                    elif kind == "exit":
                        rm = world.rooms[arg]
                        px, pz = rm["out"]
                        yaw, pitch = rm["out_yaw"], 0.0
                        vx = vz = 0.0
                        audio.play("door")
                    elif kind == "copito":
                        copito["state"] = "follow"
                        if quests["reno"] == "new":
                            quests["reno"] = "active"
                        audio.play("catch")
                        dlg.start(["(El reno blanquito con bufanda roja te olisquea la mano...)",
                                   "¡Es Copito! Ahora te sigue (también si vas en tren o a lomos de Trueno). Llévalo al establo de los renos, al este del Taller."],
                                  speaker="Copito", portrait="reno")
                        dlg.who = "copito"
                    elif kind == "mount":
                        mount = arg
                        vx = vz = 0.0
                        pitch = 0.0
                        audio.play("catch")
                        if arg == "reno":
                            yaw = deer["yaw"]
                            px, pz = deer["x"], deer["z"]
                            show_toast("¡Arre, Trueno! W para galopar · ESPACIO para saltar · E para bajar", 4)
                        else:
                            yaw = sl["yaw"]
                            px, pz = sl["x"], sl["z"]
                            show_toast("¡A volar! W acelera · ESPACIO sube · C baja · E para bajar en el suelo", 4.5)
                    elif kind == "dismount":
                        dismount()
                    elif kind == "board":
                        riding = True
                        ride_prev_yaw = train.seat()[2]
                        show_toast("¡Al tren! Pulsa E cuando quieras bajar", 3)
                    elif kind == "getoff":
                        riding = False
                        sxx, szz, _ = train.seat()
                        _, th_ = track_polar(sxx, szz)
                        cx_, cz_ = sxx, szz
                        for nr in (TRACK_R - 2.2, TRACK_R + 2.2, TRACK_R - 3.5, TRACK_R + 3.5):
                            cx_ = TRACK_C[0] + math.sin(th_) * nr
                            cz_ = TRACK_C[1] + math.cos(th_) * nr
                            if not collide(cx_, cz_):
                                break
                        px, pz = cx_, cz_
                        vx = vz = 0.0
            if inside and not greeted and pz < 5.2:
                talk_pino()

        if pending and not dlg.active:
            kind, arg = pending.pop(0)
            if kind == "letter":
                grab(False)
                letter_scene(audio, screen.copy())
                grab(True)
                if not letter_got:
                    letter_got = True
                    say(None, ["(Chispa sonríe de oreja a oreja.)",
                               "¡Ah! Y Papá Noel ya ha vuelto de su vuelta al mundo... ¡y dice que esta noche su trineo es tuyo!",
                               "Súbete y vuela por todo el pueblo: ESPACIO para subir, C para bajar. ¡Feliz Navidad!"],
                        on_end=lambda: pending.append(("flight", None)))
                continue
            elif kind == "finale":
                start_finale()
            elif kind == "morning_end":
                say(None, MORNING_END)
                show_toast("¡FELIZ MAÑANA DE NAVIDAD!", 5)
            elif kind == "flight":
                elfi_out = None
                riding = False
                mount = "trineo"
                sl.update(x=SLEIGH_PARK[0], z=SLEIGH_PARK[1], yaw=SLEIGH_PARK[2], y=0.0, vy=0.0, v=0.0)
                px, pz, yaw, pitch = sl["x"], sl["z"], sl["yaw"], 0.0
                vx = vz = 0.0
                audio.play("whistle")
                show_toast("¡El trineo de Santa es tuyo! ESPACIO para despegar · W para acelerar · L para volver a ver la postal", 7)

        # ---------------- animaciones
        door_ang += (door_target - door_ang) * min(1, dt * 2.5)
        smoke_t -= dt
        if smoke_t <= 0:
            smoke_t = 0.22
            for src in world.smoke_srcs:
                smoke.append([src[0], src[1], src[2], 0.0])
            if train.state == "run":
                sp_ = train.stack_pos()
                smoke.append([sp_[0], sp_[1], sp_[2], 0.0])
        for s_ in smoke:
            s_[3] += dt
            s_[1] += 0.7 * dt
            s_[0] += 0.35 * dt + math.sin(t + s_[3]) * 0.1 * dt
        smoke = [s_ for s_ in smoke if s_[3] < 5]
        for b_ in breath:
            b_[3] += dt
            if b_[3] > 0:
                b_[0] += b_[4] * dt
                b_[2] += b_[5] * dt
                b_[1] += 0.12 * dt
                b_[4] *= math.exp(-2.5 * dt)
                b_[5] *= math.exp(-2.5 * dt)
        breath = [b_ for b_ in breath if b_[3] < 1.1]
        snow[:, 1] -= snow_v * dt
        snow[:, 0] += np.sin(t * 1.2 + snow_ph) * 0.4 * dt
        low = snow[:, 1] < cam.pos[1] - 3
        snow[low, 1] += 14
        high = snow[:, 1] > cam.pos[1] + 11
        snow[high, 1] -= 14
        snow[:, 0] = cam.pos[0] + ((snow[:, 0] - cam.pos[0] + 25) % 50) - 25
        snow[:, 2] = cam.pos[2] + ((snow[:, 2] - cam.pos[2] + 25) % 50) - 25
        for r in fireworks["rockets"][:]:
            r[0] += r[3] * dt
            r[1] += r[4] * dt
            r[2] += r[5] * dt
            r[4] -= 9.8 * dt
            if r[4] < 2:
                fireworks["rockets"].remove(r)
                audio.play("boom")
                for _ in range(70):
                    v = np.random.normal(size=3)
                    v = v / np.linalg.norm(v) * random.uniform(5, 8)
                    fireworks["parts"].append([r[0], r[1], r[2], v[0], v[1], v[2], random.uniform(1.4, 2.2), r[6]])
        for p_ in fireworks["parts"][:]:
            p_[0] += p_[3] * dt
            p_[1] += p_[4] * dt
            p_[2] += p_[5] * dt
            p_[3] *= 0.98
            p_[5] *= 0.98
            p_[4] = p_[4] * 0.98 - 3.0 * dt
            p_[6] -= dt
            if p_[6] <= 0:
                fireworks["parts"].remove(p_)

        # ---------------- composición de la escena
        cpx, cpz = cam.pos[0], cam.pos[2]

        def near(x, z, d=70):
            return (x - cpx) ** 2 + (z - cpz) ** 2 < d * d

        dyn = [world.door.transformed(door_ang, (-0.9, 0, 5.85))]
        nose_pos = None
        # Elfi (tú), visible en tercera persona
        if view3 and not cam_close and mount is None and not riding and not finale and (intro <= 0 or intro < INTRO_T * 0.32):
            moving_ = math.hypot(vx, vz) > 0.5
            fh_ = floor_h(px, pz)
            step_ = abs(math.sin(walk_ph)) * 0.05 if moving_ else abs(math.sin(t * 2)) * 0.012
            if jump_y > 0:
                step_ = jump_y
            base_y = fh_ + step_
            if jump_y > 0:                       # en el aire: piernas recogidas y brazos arriba
                leg_a, arm_a = (0.45, -0.25), (-2.3, -2.3)
            elif moving_:
                sw = math.sin(walk_ph) * 0.62
                leg_a, arm_a = (sw, -sw), (-sw * 0.8, sw * 0.8)
            else:
                br = math.sin(t * 2.2) * 0.04
                leg_a, arm_a = (0.0, 0.0), (br, -br)
            dyn.append(m_p_body.transformed(yaw, (px, base_y, pz)))
            for mm, aa in zip(m_p_legs, leg_a):
                dyn.append(mm.pitched(aa).transformed(yaw, (px, base_y + 0.5, pz)))
            for mm, aa in zip(m_p_arms, arm_a):
                dyn.append(mm.pitched(aa).transformed(yaw, (px, base_y + 0.9, pz)))
            if outdoor:
                dyn.append(m_shadow.transformed(0.0, (px, fh_, pz)))
        sp_P, sp_R, sp_C = [], [], []
        sparkle = []
        regalos_on = quests["regalos"] == "active"
        if inside or near_door:
            if elfi_out is None:
                dx, dz = cam.pos[0] - ELF_POS[0], cam.pos[2] - ELF_POS[1]
                eyaw = math.atan2(dx, dz) if (inside and math.hypot(dx, dz) < 9) else 0.0
                act_ = dlg.active and dlg.who == "pino"
                hop = abs(math.sin(t * (8 if act_ else 3))) * (0.07 if act_ else 0.03)
                dyn.append(m_pino.transformed(eyaw, (ELF_POS[0], hop, ELF_POS[1])))
            dyn.append(fire_mesh(t))
            if regalos_on:
                for i, it in enumerate(items):
                    if it["ins"] and not it["got"]:
                        dyn.append(it["m"].transformed(t * 0.9 + i, (it["x"], it["y"] + 0.03, it["z"])))
                        if inside and near(it["x"], it["z"], 3.0):
                            sparkle.append((it["x"], it["y"] + 1.0 + 0.1 * math.sin(t * 3 + i), it["z"]))
        markers = []
        if not inside:
            for n in npcs:
                if finale and n.key == "santa":
                    continue
                if near(n.x, n.z, 60):
                    dyn.append(n.mesh_now(t, px, pz))
                    if n.x < ROOM_X - 50 and near(n.x, n.z, 35):
                        dyn.append(m_shadow.transformed(0.0, (n.x, floor_h(n.x, n.z), n.z)))
                giver = [q for q, g in Q_GIVER.items() if g == n.key and quests[q] != "done"]
                mpos = (n.x, n.height + 0.9 + 0.1 * math.sin(t * 3) + floor_h(n.x, n.z), n.z)
                if (giver and quests[giver[0]] == "new" and (briefed or n.key == "santa") and (greeted or n.key != "santa")) \
                        or (n.key == "santa" and placed_n() == NG and not santa_awake) \
                        or (n.key == "ventisca" and giver and pg is None and briefed):
                    markers.append((mpos, "!"))
                elif n.key in letters and n.key not in delivered:
                    markers.append((mpos, "carta"))
        if outdoor and near(PLAZA[0], PLAZA[1], 80):
            for k, it in enumerate(x for x in items if x["placed"]):
                gx, gz, gy, gm = tree_slots[k]
                dyn.append(gm.transformed(gy, (gx, 0.0, gz)))
        if cur_room is not None and regalos_on:
            for i, it in enumerate(items):
                if it["room"] == cur_room and not it["got"]:
                    dyn.append(it["m"].transformed(t * 0.9 + i, (it["x"], it["y"] + 0.03 + 0.05 * abs(math.sin(t * 3 + i)), it["z"])))
                    if near(it["x"], it["z"], 3.0):
                        sparkle.append((it["x"], it["y"] + 1.0 + 0.1 * math.sin(t * 3 + i), it["z"]))
        if outdoor:
            if morning and m_snow and snow_spot and near(snow_spot[0], snow_spot[1], 60):
                dyn.append(m_snowman[m_snow - 1].transformed(math.pi * 0.85, (snow_spot[0], floor_h(*snow_spot), snow_spot[1])))
            for pr_ in prints:
                if t - pr_[3] < 30 and near(pr_[0], pr_[1], 40):
                    dyn.append(m_print.transformed(pr_[2], (pr_[0], floor_h(pr_[0], pr_[1]) + 0.005, pr_[1])))
            if near(copito["x"], copito["z"], 60):
                dyn.append(m_shadow_deer.transformed(copito["yaw"], (copito["x"], floor_h(copito["x"], copito["z"]), copito["z"])))
                dyn.append(m_copito.transformed(copito["yaw"], (copito["x"], floor_h(copito["x"], copito["z"]), copito["z"])))
            if near(TRACK_C[0], TRACK_C[1], 110):
                dyn += train.meshes_now()
                sp_P.append(np.array([train.lamp_pos()]))
                sp_R.append(np.array([0.22]))
                sp_C.append(np.array([[255.0, 240, 180]]))
            # Trueno (y tú encima)
            if near(deer["x"], deer["z"], 75):
                on_gr = deer["y"] <= floor_h(deer["x"], deer["z"]) + 0.02
                gal = abs(math.sin(t * 11)) * 0.12 if abs(deer["v"]) > 1 and on_gr else 0.0
                dyn.append(m_trueno.transformed(deer["yaw"], (deer["x"], deer["y"] + gal, deer["z"])))
                dyn.append(m_shadow_deer.transformed(deer["yaw"], (deer["x"], floor_h(deer["x"], deer["z"]), deer["z"])))
                if mount == "reno" and view3:
                    dyn.append(m_player.transformed(deer["yaw"], (deer["x"] - math.sin(deer["yaw"]) * 0.15, deer["y"] + gal + 0.82,
                                                                  deer["z"] - math.cos(deer["yaw"]) * 0.15)))
            if elfi_out:
                ex_, ez_ = elfi_out
                act_ = dlg.active and dlg.who == "pino"
                dyn.append(m_pino.transformed(math.atan2(px - ex_, pz - ez_), (ex_, floor_h(ex_, ez_) + abs(math.sin(t * (8 if act_ else 3))) * 0.05, ez_)))
            if finale:
                sx_, sy_, sz_, syaw_, spitch = sleigh_state(finale["t"])
                ms = m_sleigh_santa.pitched(spitch) if spitch else m_sleigh_santa
                dyn.append(ms.transformed(syaw_, (sx_, sy_, sz_)))
                cs, ss = math.cos(syaw_), math.sin(syaw_)
                for i, (ox, oz) in enumerate(TEAM):
                    gal = math.sin(t * 10 + i) * 0.15 if finale["t"] > 2.5 else 0
                    oy = oz * math.sin(spitch)
                    ozz = oz * math.cos(spitch)
                    dyn.append(m_reindeer[i].transformed(syaw_, (sx_ + ox * cs + ozz * ss, sy_ + oy + gal, sz_ - ox * ss + ozz * cs)))
                nose_pos = (sx_ + ss * NOSE_Z * math.cos(spitch), sy_ + NOSE_Y + NOSE_Z * math.sin(spitch), sz_ + cs * NOSE_Z * math.cos(spitch))
                sp_P.append(np.array([nose_pos]))
                sp_R.append(np.array([0.16]))
                sp_C.append(np.array([[255.0, 50, 40]]))
                if finale["t"] > 3:
                    trail = [(sx_ - ss * (1.5 + k * 0.9) + random.uniform(-0.3, 0.3), sy_ + 0.4 + random.uniform(-0.3, 0.3),
                              sz_ - cs * (1.5 + k * 0.9) + random.uniform(-0.3, 0.3)) for k in range(14)]
                    sp_P.append(np.array(trail))
                    sp_R.append(np.full(len(trail), 0.08))
                    sp_C.append(np.tile([255.0, 225, 120], (len(trail), 1)))
            elif near(sl["x"], sl["z"], 95):
                syaw_ = sl["yaw"]
                spitch = clamp(sl["vy"] * 0.04, -0.25, 0.3)
                ms = m_sleigh.pitched(spitch) if abs(spitch) > 0.01 else m_sleigh
                dyn.append(ms.transformed(syaw_, (sl["x"], sl["y"], sl["z"])))
                if sl["y"] < 30:
                    ss_, cs_ = math.sin(syaw_), math.cos(syaw_)
                    shx, shz = sl["x"] + ss_ * 2.3, sl["z"] + cs_ * 2.3
                    dyn.append(m_shadow_sleigh.transformed(syaw_, (shx, floor_h(shx, shz), shz)))
                cs, ss = math.cos(syaw_), math.sin(syaw_)
                moving_s = abs(sl["v"]) > 0.5 or sl["y"] > 0.2
                for i, (ox, oz) in enumerate(TEAM):
                    gal = math.sin(t * 10 + i) * 0.15 if moving_s else 0
                    oy = oz * math.sin(spitch)
                    ozz = oz * math.cos(spitch)
                    dyn.append(m_reindeer[i].transformed(syaw_, (sl["x"] + ox * cs + ozz * ss, sl["y"] + oy + gal, sl["z"] - ox * ss + ozz * cs)))
                if mount == "trineo" and view3:
                    dyn.append(m_player.transformed(syaw_, (sl["x"] - ss * 0.65, sl["y"] + 0.45 - 0.65 * math.sin(spitch), sl["z"] - cs * 0.65)))
                nose_pos = (sl["x"] + ss * NOSE_Z * math.cos(spitch), sl["y"] + NOSE_Y + NOSE_Z * math.sin(spitch), sl["z"] + cs * NOSE_Z * math.cos(spitch))
                sp_P.append(np.array([nose_pos]))
                sp_R.append(np.array([0.16]))
                sp_C.append(np.array([[255.0, 50, 40]]))
                if sl["y"] > 0.3:
                    trail = [(sl["x"] - ss * (1.5 + k * 0.9) + random.uniform(-0.3, 0.3), sl["y"] + 0.4 + random.uniform(-0.3, 0.3),
                              sl["z"] - cs * (1.5 + k * 0.9) + random.uniform(-0.3, 0.3)) for k in range(14)]
                    sp_P.append(np.array(trail))
                    sp_R.append(np.full(len(trail), 0.08))
                    sp_C.append(np.tile([255.0, 225, 120], (len(trail), 1)))
            for tg in targets:
                if near(tg["x"], tg["z"], 75):
                    jump = math.sin(tg["hop"] / 0.8 * math.pi) * 0.5 if tg["hop"] > 0 else abs(math.sin(t * 4 + tg["x"])) * 0.06
                    dyn.append(tg["m"].transformed(tg["face"], (tg["ex"], jump, tg["ez"])))
                    dyn.append((m_sack_full if tg["done"] else m_sack).transformed(tg["face"], (tg["x"], 0, tg["z"])))
            if quests["tren"] == "active":
                tp = [(tg["x"], 1.6 + 0.2 * math.sin(t * 4 + i), tg["z"]) for i, tg in enumerate(targets) if not tg["done"] and near(tg["x"], tg["z"], 90)]
                if tp:
                    sp_P.append(np.array(tp))
                    sp_R.append(np.full(len(tp), 0.3))
                    sp_C.append(np.tile([255.0, 215, 70], (len(tp), 1)))
            if regalos_on:
                for i, it in enumerate(items):
                    if it["got"] or it["where"] != "open" or it["ins"]:
                        continue
                    if near(it["x"], it["z"], 28):
                        dyn.append(it["m"].transformed(t * 0.9 + i, (it["x"], it["y"] + 0.04 + 0.06 * abs(math.sin(t * 3 + i)), it["z"])))
                        if near(it["x"], it["z"], 4.0):
                            sparkle.append((it["x"], it["y"] + 1.5 + 0.12 * math.sin(t * 3 + i), it["z"]))
            if pg is not None and pg["t"] > 0:
                for i, hl in enumerate(pg["holes"]):
                    if hl:
                        up = clamp(min(hl["t"] / 0.25, (hl["dur"] - hl["t"]) / 0.25), 0, 1)
                        if up > 0.05:
                            hx, hz = PEN_HOLES[i]
                            yy = -1.5 * (1 - up) - (0.2 if hl["hit"] else 0.0)
                            m = m_peng if hl["kind"] == "peng" else m_santa_small
                            dyn.append(m.transformed(math.pi + (0.8 if hl["hit"] else 0), (hx, yy, hz)))
            ns_ = int(NSNOW * Q["snow"])
            sp_P += [world.out_spr.P, snow[:ns_]]
            sp_R += [world.out_spr.R, np.full(ns_, 0.045)]
            sp_C += [world.out_spr.colors(t), np.tile([240.0, 245, 255], (ns_, 1))]
            vis_b = [b_ for b_ in breath if b_[3] > 0]
            if vis_b:
                sp_P.append(np.array([b_[:3] for b_ in vis_b]))
                sp_R.append(np.array([0.035 + 0.1 * math.sin(min(1.0, b_[3] / 1.1) * math.pi) for b_ in vis_b]))
                sp_C.append(np.tile([228.0, 234, 244], (len(vis_b), 1)))
            if smoke:
                sm = np.array(smoke)
                sp_P.append(sm[:, :3])
                sp_R.append(0.25 + sm[:, 3] * 0.22)
                sp_C.append(np.array([lerpc((175, 175, 190), fog_now, clamp(s_[3] / 5, 0, 1)) for s_ in smoke], float))
            if fireworks["rockets"]:
                sp_P.append(np.array([r[:3] for r in fireworks["rockets"]]))
                sp_R.append(np.full(len(fireworks["rockets"]), 0.15))
                sp_C.append(np.tile([255.0, 230, 180], (len(fireworks["rockets"]), 1)))
            if fireworks["parts"]:
                fp = fireworks["parts"]
                sp_P.append(np.array([p_[:3] for p_ in fp]))
                sp_R.append(np.full(len(fp), 0.18))
                sp_C.append(np.array([[c * clamp(p_[6] / 1.4, 0.15, 1) for c in p_[7]] for p_ in fp], float))
        if inside or near_door:
            sp_P.append(world.in_spr.P)
            sp_R.append(world.in_spr.R)
            sp_C.append(world.in_spr.colors(t))
            if elfi_out is None:
                sp_P.append(np.array([(ELF_POS[0] + 0.054, 1.8, ELF_POS[1])]))
                sp_R.append(np.array([0.05]))
                sp_C.append(np.array([(250.0, 250, 250)]))
        if cur_room is not None:
            sp_P.append(world.room_spr.P)
            sp_R.append(world.room_spr.R)
            sp_C.append(world.room_spr.colors(t))
        if sparkle:
            sp_P.append(np.array(sparkle))
            sp_R.append(np.full(len(sparkle), 0.11))
            sp_C.append(np.tile([255.0, 240, 150], (len(sparkle), 1)))
        allb = [b[0] for b in balls] + [s_[0] for s_ in splats]
        if allb:
            sp_P.append(np.array(allb))
            sp_R.append(np.array([0.2 if b[3] == "gift" else 0.11 for b in balls] + [0.04] * len(splats)))
            sp_C.append(np.array([(230, 40, 50) if b[3] == "gift" else (250, 252, 255) for b in balls] + [(250, 252, 255)] * len(splats), float))
        if not sp_P:
            sp_P, sp_R, sp_C = [np.zeros((0, 3))], [np.zeros(0)], [np.zeros((0, 3))]
        spr = (np.concatenate(sp_P), np.concatenate(sp_R), np.concatenate(sp_C))
        if cur_room is not None:
            mesh = Mesh.cat([world.mesh_rooms] + dyn)
        elif inside:
            mesh = Mesh.cat([world.mesh_in] + dyn)
        elif near_door:
            mesh = Mesh.cat([world.mesh_out_near] + dyn)
        else:
            mesh = Mesh.cat([world.mesh_out] + dyn)

        if cur_room is not None:
            ROOMC = (34, 24, 18)
            screen.fill(ROOMC)
            render(screen, cam, mesh, spr, ROOMC, 14, 60, sprite_far=22)
            glows = world.glows_room
            gk = 1.0
        else:
            draw_sky(screen, cam, sky_tall, stars_dir, t, sky_morning if morning else sky_day, day, fog_now)
            render(screen, cam, mesh, spr, FOG if inside else fog_now, 25 if inside else 22, 90 if inside else 95, light=1.0 if inside else light_now)
            glows = world.glows_in if inside else world.glows_out
            gk = 1.0 if inside else glow_k
        for (gp_, gr, gc) in glows:
            if cur_room is not None and not near(gp_[0], gp_[2], 15):
                continue
            pr = project(cam, gp_)
            if pr and pr[2] < Q["glow_d"]:
                glow(screen, pr[0], pr[1], clamp(gr * FOCAL / pr[2], 6, 400), tuple(int(c * gk) for c in gc))
        if inside:
            pr = project(cam, (0, 1.0, -4.6))
            if pr:
                f = 0.85 + 0.15 * math.sin(t * 11)
                glow(screen, pr[0], pr[1], clamp(3.0 * FOCAL / pr[2] * f, 6, 400), (int(120 * f), 60, 12))
        elif outdoor:
            pr = project(cam, train.lamp_pos())
            if pr and pr[2] < 70:
                glow(screen, pr[0], pr[1], clamp(2.5 * FOCAL / pr[2], 6, 300), tuple(int(c * glow_k) for c in (130, 110, 60)))
            for p_ in fireworks["parts"][::6]:
                pr = project(cam, p_[:3])
                if pr:
                    glow(screen, pr[0], pr[1], clamp(2.0 * FOCAL / pr[2], 4, 120), tuple(int(c * 0.25 * clamp(p_[6], 0, 1)) for c in p_[7]))
        env = "in" if inside else ("room" if cur_room is not None else "out")
        for lb in world.labels:
            if lb["where"] != env:
                continue
            if not near(lb["pos"][0], lb["pos"][2], lb["maxd"]):
                continue
            pr = project(cam, lb["pos"])
            if not pr:
                continue
            size = int(clamp(lb["size"] * 5.5 / pr[2], 13, lb["size"] * 1.6))
            text(screen, lb["text"], size, lb["col"], (pr[0], pr[1]), bold=True)
        if not inside and not finale and OPTS["nombres"]:
            for n in npcs:
                d = math.hypot(cpx - n.x, cpz - n.z)
                if d < 9:
                    pr = project(cam, (n.x, n.height + 0.45 + floor_h(n.x, n.z), n.z))
                    if pr:
                        pill(screen, n.name, int(clamp(100 / pr[2], 14, 24)), (pr[0], pr[1]))
            for (mp, mt) in markers:
                pr = project(cam, mp)
                if pr and pr[2] < 60:
                    sz = clamp(220 / pr[2], 16, 56) if mt == "!" else clamp(150 / pr[2], 12, 30)
                    draw_marker(screen, pr[0], pr[1], sz, mt)
            if outdoor and copito["state"] != "home" and near(copito["x"], copito["z"], 12):
                pr = project(cam, (copito["x"], 3.1 + floor_h(copito["x"], copito["z"]), copito["z"]))
                if pr:
                    pill(screen, "Copito", int(clamp(100 / pr[2], 14, 24)), (pr[0], pr[1]))
            if outdoor and mount != "trineo" and near(sl["x"], sl["z"], 18):
                cs_, ss_ = math.cos(sl["yaw"]), math.sin(sl["yaw"])
                for nm_, (ox, oz) in zip(TEAM_NAMES, TEAM):
                    rx_, rz_ = sl["x"] + ox * cs_ + oz * ss_, sl["z"] - ox * ss_ + oz * cs_
                    if (rx_ - px) ** 2 + (rz_ - pz) ** 2 < 49:
                        pr = project(cam, (rx_, sl["y"] + 3.0, rz_))
                        if pr:
                            pill(screen, nm_, int(clamp(100 / pr[2], 13, 22)), (pr[0], pr[1]),
                                 fg=(255, 150, 140) if nm_ == "Rodolfo" else (255, 255, 255))
            if outdoor and mount != "reno" and near(deer["x"], deer["z"], 12):
                pr = project(cam, (deer["x"], deer["y"] + 3.1, deer["z"]))
                if pr:
                    pill(screen, "Trueno", int(clamp(100 / pr[2], 14, 24)), (pr[0], pr[1]))

        # ---------------- HUD
        if intro <= 0 and not finale and Q["lvl"] > 0:     # en calidad mínima, sin bordes oscuros
            screen.blit(vignette, (0, 0), special_flags=pygame.BLEND_MULT)
        if intro > 0:
            a = clamp(min((INTRO_T - intro) / 1.2, intro / 1.2), 0, 1)
            for txt, sz, y, col, face in (("La Casita de Santa", 120, 100, (255, 230, 150), FONT_SCRIPT),
                                          ("El Pueblo del Polo Norte · 25 de diciembre", 34, 178, (230, 240, 255), None)):
                img = text_img(txt, sz, col, True, face).copy()
                sh = text_img(txt, sz, (60, 10, 10), True, face).copy()
                img.set_alpha(int(255 * a))
                sh.set_alpha(int(255 * a))
                screen.blit(sh, sh.get_rect(center=(W / 2 + 3, y + 4)))
                screen.blit(img, img.get_rect(center=(W / 2, y)))
            if int(t * 2) % 2 == 0:
                pill(screen, "ESPACIO para empezar", 24, (W / 2, H - 34), bg=(90, 20, 30), alpha=200)
        elif finale:
            ft = finale["t"]
            if ft > 5:
                a = clamp((ft - 5) / 1.5, 0, 1)
                s2 = 1 + 0.04 * math.sin(t * 3)
                img = pygame.transform.rotozoom(text_img("¡Feliz Navidad!", 130, (255, 225, 120), True, FONT_SCRIPT), 0, s2)
                sh = pygame.transform.rotozoom(text_img("¡Feliz Navidad!", 130, (120, 20, 20), True, FONT_SCRIPT), 0, s2)
                img.set_alpha(int(255 * a))
                sh.set_alpha(int(255 * a))
                screen.blit(sh, sh.get_rect(center=(W / 2 + 4, 98)))
                screen.blit(img, img.get_rect(center=(W / 2, 94)))
                text(screen, "25 de diciembre · ¡Has salvado la Navidad!", 36, (255, 255, 255), (W / 2, 172))
            if ft > 9:
                fp_ = pygame.Rect(W / 2 - 200, 200, 400, 30 + 32 * NQ)
                panel(screen, fp_, (20, 30, 62), 190)
                for k, q in enumerate(QUESTS):
                    draw_gift(screen, fp_.x + 20, fp_.y + 24 + k * 32, 20, 16, (200, 40, 50))
                    text(screen, QUESTS[q], 26, (230, 240, 255), (fp_.x + 52, fp_.y + 31 + k * 32), anchor="midleft")
            if ft > 4:
                pill(screen, "ESPACIO para saltar", 20, (W / 2, H - 22))
        else:
            if mount is None:
                draw_snowflake(screen, HW, HH, 5, (255, 255, 255), (25, 40, 90))
            # regalos + día/noche
            sp = pygame.Rect(16, 14, 300, 74)
            panel(screen, sp, (52, 22, 60), 205)
            bounce = abs(math.sin(t * 3)) * 3 if carried_n() else 0
            draw_gift(screen, sp.x + 16, sp.y + 26 - bounce, 42, 36, (200, 40, 50))
            gn, ln = got_n(), NG - got_n()
            text(screen, "REGALOS", 15, (255, 225, 160), (sp.x + 74, sp.y + 17), anchor="midleft", bold=True)
            r1 = text(screen, f"{gn}", 30, (255, 255, 255), (sp.x + 74, sp.y + 44), anchor="midleft", bold=True)
            text(screen, f"/ {NG} recogidos", 17, (230, 230, 255), (r1.right + 6, sp.y + 46), anchor="midleft")
            if not briefed:
                sub, subc = "habla con Chispa y Papá Noel", (200, 200, 230)
            elif placed_n() == NG:
                sub, subc = "¡todos bajo el árbol!", (150, 240, 160)
            elif carried_n():
                sub, subc = f"quedan {ln} · {carried_n()} en el saco para el árbol", (255, 215, 120)
            else:
                sub, subc = f"quedan {ln} · {placed_n()} bajo el árbol", (200, 220, 255)
            text(screen, sub, 14, subc, (sp.x + 74, sp.y + 63), anchor="midleft", bold=True)
            ix, iy = sp.right - 32, sp.y + 30
            bgc = lerpc((25, 35, 85), (110, 175, 240), day)
            pygame.draw.circle(screen, (240, 205, 115), (ix, iy), 21)
            pygame.draw.circle(screen, bgc, (ix, iy), 19)
            if day > 0.5:
                draw_sun(screen, ix, iy, 7)
            else:
                draw_moon(screen, ix, iy, 10, bgc)
            if morning:
                qp = pygame.Rect(W - 318, 14, 302, 48 + 30 * len(MORNING_QUESTS))
                panel(screen, qp, (70, 40, 60), 205)
                rows_ = morning_rows()
                text(screen, "MAÑANA DE NAVIDAD", 17, (255, 225, 160), (qp.x + 18, qp.y + 20), anchor="midleft", bold=True)
                text(screen, f"{sum(r_[1] == 'done' for r_ in rows_)} / {len(rows_)}", 17, (255, 225, 160), (qp.right - 18, qp.y + 20), anchor="midright", bold=True)
                pygame.draw.line(screen, (240, 205, 115), (qp.x + 16, qp.y + 36), (qp.right - 16, qp.y + 36), 1)
                for k, (lab, st, prog) in enumerate(rows_):
                    yk = qp.y + 56 + k * 30
                    if st == "done":
                        draw_gift(screen, qp.x + 17, yk - 7, 18, 15, (200, 40, 50))
                    else:
                        pygame.draw.circle(screen, (255, 215, 60), (qp.x + 26, yk), 9, 3)
                    text(screen, lab, 19, (255, 255, 255) if st != "done" else (200, 185, 190), (qp.x + 44, yk), anchor="midleft")
                    pimg = text_img(prog, 15, (60, 35, 10), True)
                    pr_ = pimg.get_rect(midright=(qp.right - 20, yk)).inflate(14, 6)
                    pygame.draw.rect(screen, (250, 215, 120), pr_, border_radius=pr_.h // 2)
                    screen.blit(pimg, pimg.get_rect(center=pr_.center))
            else:
                # misiones
                qp = pygame.Rect(W - 318, 14, 302, 48 + 30 * NQ)
                panel(screen, qp, (18, 34, 62), 205)
                text(screen, "MISIONES", 17, (255, 225, 160), (qp.x + 18, qp.y + 20), anchor="midleft", bold=True)
                text(screen, f"{quests_done()} / {NQ}", 17, (255, 225, 160), (qp.right - 18, qp.y + 20), anchor="midright", bold=True)
                pygame.draw.line(screen, (240, 205, 115), (qp.x + 16, qp.y + 36), (qp.right - 16, qp.y + 36), 1)
                for k, q in enumerate(QUESTS):
                    st = quests[q]
                    if st == "done":
                        prog = "¡hecho!"
                    elif st == "new":
                        prog = "busca la !" if briefed else ("ve con Papá Noel" if q == "regalos" and greeted else "habla con Chispa" if q == "regalos" else "luego")
                    elif q == "regalos":
                        prog = f"{placed_n()}/{NG} en el árbol"
                    elif q == "tren":
                        prog = f"{sum(tg['done'] for tg in targets)}/{NT} sacos"
                    elif q == "cartas":
                        prog = f"{len(delivered)}/4"
                    elif q == "reno":
                        prog = "te sigue" if copito["state"] == "follow" else "búscalo"
                    else:
                        prog = "¡en marcha!" if pg else "habla con Ventisca"
                    yk = qp.y + 56 + k * 30
                    if st == "done":
                        draw_gift(screen, qp.x + 17, yk - 7, 18, 15, (200, 40, 50))
                    elif st == "new":
                        pygame.draw.circle(screen, (90, 90, 115), (qp.x + 26, yk), 9)
                        text(screen, "!", 16, (230, 230, 240), (qp.x + 26, yk), shadow=False, bold=True)
                    else:
                        pygame.draw.circle(screen, (255, 215, 60), (qp.x + 26, yk), 9, 3)
                    text(screen, QUESTS[q], 19, (255, 255, 255) if st != "done" else (170, 200, 175), (qp.x + 44, yk), anchor="midleft")
                    pimg = text_img(prog, 15, (60, 35, 10) if st != "new" else (230, 230, 240), True)
                    pr_ = pimg.get_rect(midright=(qp.right - 20, yk)).inflate(14, 6)
                    pygame.draw.rect(screen, (250, 215, 120) if st != "new" else (70, 75, 100), pr_, border_radius=pr_.h // 2)
                    screen.blit(pimg, pimg.get_rect(center=pr_.center))
            pill(screen, "25 de diciembre · mañana de Navidad" if morning else "24 de diciembre · Nochebuena", 15,
                 (qp.centerx, qp.bottom + 16), fg=(255, 240, 210), bg=(70, 40, 60) if morning else (18, 34, 62), alpha=200)
            ly = sp.bottom + 12
            if det_level is not None:
                for lim, nm, col in ((7, "¡QUEMANDO!", (255, 80, 40)), (16, "¡Caliente!", (255, 150, 40)),
                                     (32, "Templado", (240, 220, 90)), (1e9, "Frío...", (120, 180, 255))):
                    if det_level < lim:
                        break
                rr = pygame.Rect(16, ly, 300, 70)
                panel(screen, rr, (18, 28, 55), 205, col)
                wob = math.sin(t * (4 + 40 / max(3, det_level))) * (6 if det_level < 16 else 2)
                draw_bell(screen, rr.x + 36 + wob * 0.3, rr.y + 38, 44, col)
                text(screen, "Campanita detectora", 17, (230, 230, 255), (rr.x + 72, rr.y + 20), anchor="midleft")
                text(screen, nm, 30, col, (rr.x + 72, rr.y + 46), anchor="midleft", bold=True)
                kw_ = keycap(screen, "TAB", rr.right - 92, rr.y + 20, 20)
                text(screen, "lista", 14, (200, 200, 230), (rr.right - 92 + kw_ + 6, rr.y + 20), anchor="midleft")
                ly = rr.bottom + 12
            if boost > 0:
                pill(screen, f"¡Energía navideña!  {int(boost)} s", 18, (16 + 150, ly + 12), fg=(255, 240, 200), bg=(150, 60, 20), alpha=210)
            # estado (tren, monturas, hielo)
            status = None
            if riding:
                status = "Lanza regalos a los sacos dorados con clic o F" if quests["tren"] == "active" else "¡Tuuu, tuuu! Vas en el tren del Polo Norte"
            elif mount == "reno":
                status = f"A lomos de Trueno · {abs(deer['v']) * 3.6:3.0f} km/h"
            elif mount == "trineo":
                status = f"Trineo de Santa · altura {sl['y']:3.0f} m · {abs(sl['v']) * 3.6:3.0f} km/h"
            elif on_ice(px, pz):
                status = "¡Patinando sobre hielo!"
            elif cur_room is not None:
                status = world.rooms[cur_room]["name"]
            if status:
                pill(screen, status, 22, (W / 2, 40), fg=(255, 235, 190), bg=(20, 30, 60), alpha=200)
            if pg is not None:
                if pg["t"] < 0:
                    text(screen, str(int(-pg["t"]) + 1), 130, (255, 255, 255), (W / 2, H / 2 - 80), bold=True)
                else:
                    pill(screen, f"Pingüinos: {pg['score']}/{pg['goal']}    Tiempo: {max(0, pg['dur'] - pg['t']):4.1f}", 30, (W / 2, 84),
                         fg=(255, 255, 255), bg=(30, 60, 120), alpha=210)
            # controles
            hint_t -= dt
            if not dlg.active:
                if mount == "reno":
                    keys_row(screen, [("W", "galopar"), ("A D", "girar"), ("Shift", "más rápido"), ("Espacio", "saltar"), ("E", "bajar")], W / 2, H - 24, 18)
                elif mount == "trineo":
                    keys_row(screen, [("W S", "acelerar / frenar"), ("A D", "girar"), ("Espacio", "subir"), ("C", "bajar"), ("E", "salir (en el suelo)")], W / 2, H - 24, 18)
                elif hint_t > 0:
                    keys_row(screen, [("WASD", "moverse"), ("E", "interactuar"), ("Clic", "lanzar"), ("TAB", "lista"), ("M", "mapa"), ("V", "cámara"), ("ESC", "menú")], W / 2, H - 24, 18)
            list_on = show_list or (list_auto > 0 and not dlg.active)
            if list_auto > 0 and not dlg.active:
                list_auto -= dt
            if prompt and not list_on:
                key, label = prompt
                img = text_img(label, 25, (255, 255, 255), True)
                kw = 40 if key else 0
                rr = pygame.Rect(0, 0, img.get_width() + kw + 46, 50)
                rr.center = (int(W / 2), H - 96)
                panel(screen, rr, (22, 70, 45), 228, (250, 215, 120), radius=25)
                if key:
                    keycap(screen, key, rr.x + 18, rr.centery, 30)
                screen.blit(img, img.get_rect(midleft=(rr.x + 18 + kw, rr.centery)))
            if list_on:
                lp = pygame.Rect(W / 2 - 300, 70, 600, 112 + 30 * NG)
                panel(screen, lp, (228, 208, 168), 248, (160, 40, 45), radius=18)
                text(screen, "La lista de Santa", 70, (160, 30, 40), (lp.centerx, lp.y + 40), shadow=False, face=FONT_SCRIPT)
                if not briefed:
                    text(screen, "Habla con Chispa y después con Papá Noel para empezar a buscar", 18, (110, 70, 40), (lp.centerx, lp.y + 78), shadow=False)
                else:
                    text(screen, f"Recogidos: {got_n()} de {NG}  ·  bajo el árbol: {placed_n()}  ·  quedan: {NG - got_n()}", 18, (110, 70, 40), (lp.centerx, lp.y + 78), shadow=False)
                for k, it in enumerate(items):
                    yk = lp.y + 110 + k * 30 + (8 if k >= NL else 0)
                    if k == NL:
                        pygame.draw.line(screen, (170, 120, 80), (lp.x + 30, yk - 19), (lp.right - 30, yk - 19), 1)
                    bx = pygame.Rect(lp.x + 30, yk - 11, 22, 22)
                    pygame.draw.rect(screen, (250, 244, 228), bx, border_radius=5)
                    pygame.draw.rect(screen, (140, 90, 50), bx, 2, border_radius=5)
                    col = (60, 38, 22) if not it["got"] else (120, 110, 95)
                    r_ = text(screen, it["name"], 21, col, (lp.x + 66, yk), anchor="midleft", shadow=False, bold=True)
                    if it["placed"]:
                        draw_gift(screen, r_.right + 12, yk - 8, 16, 14, (200, 40, 50))
                    if it["got"]:
                        pygame.draw.lines(screen, (30, 140, 60), False, [(bx.x + 4, bx.y + 11), (bx.x + 9, bx.y + 17), (bx.x + 19, bx.y + 4)], 4)
                        pygame.draw.line(screen, (150, 40, 45), (r_.x - 2, r_.centery), (r_.right + 2, r_.centery), 2)
                    elif briefed:
                        text(screen, it["hint"], 16, (130, 80, 45), (lp.right - 26, yk), anchor="midright", shadow=False)
                keycap(screen, "TAB", lp.centerx - 60, lp.bottom - 20, 22)
                text(screen, "cerrar la lista", 16, (110, 70, 40), (lp.centerx - 8, lp.bottom - 20), anchor="midleft", shadow=False)
            if not grabbed and not dlg.active:
                pill(screen, "Haz clic para controlar la cámara con el ratón", 22, (W / 2, HH + 44), fg=(255, 255, 210))
        if toast[1] > 0:
            toast[1] -= dt
            k = clamp(toast[1] / 0.35, 0, 1)
            img = text_img(toast[0], 24, (255, 246, 220), True)
            rr = img.get_rect(center=(int(W / 2), int(236 - (1 - k) * 30 if not finale else H - 70))).inflate(76, 22)
            panel(screen, rr, (140, 28, 40), 232, (250, 215, 120), radius=rr.h // 2)
            draw_star(screen, rr.x + 24, rr.centery, 9)
            draw_star(screen, rr.right - 24, rr.centery, 9)
            screen.blit(img, img.get_rect(center=rr.center))
        if show_map and not finale and intro <= 0:
            mk = []
            snpc = npc_by["santa"]
            if not greeted:
                mk.append((elfi_out or ELF_POS, "Habla con Chispa", "!"))
            elif not briefed:
                mk.append(((snpc.x, snpc.z), "Habla con Papá Noel", "!"))
            if briefed and placed_n() < NG:
                mk.append(((PLAZA[0], PLAZA[1]), f"Árbol: {placed_n()}/{NG} regalos", "arbol"))
            if placed_n() == NG and not santa_awake:
                mk.append(((snpc.x, snpc.z), "¡Avisa a Papá Noel!", "!"))
            for q_, g_ in Q_GIVER.items():
                if q_ == "regalos":
                    continue
                n_ = npc_by[g_]
                if quests[q_] == "new" and briefed:
                    mk.append(((n_.x, n_.z), QUESTS[q_], "!"))
                elif quests[q_] == "active":
                    if q_ == "tren":
                        for tg in targets:
                            if not tg["done"]:
                                mk.append(((tg["x"], tg["z"]), "", "saco"))
                        mk.append(((n_.x, n_.z), "Sube al tren aquí", "obj"))
                    elif q_ == "cartas":
                        for kk_ in LETTER_TO:
                            if kk_ not in delivered and kk_ in npc_by:
                                mk.append(((npc_by[kk_].x, npc_by[kk_].z), npc_by[kk_].name, "carta"))
                    elif q_ == "reno":
                        if copito["state"] == "follow":
                            mk.append((STABLE_HOME, "Lleva a Copito al establo", "obj"))
                        else:
                            mk.append((copito["home"], "Busca a Copito por aquí", "?"))
                    elif q_ == "nieve":
                        mk.append((FORT, "Fuerte de nieve", "obj") if pg else ((n_.x, n_.z), "Habla con Ventisca", "obj"))
            if morning:
                mk = morning_marks()
            if cur_room is not None:
                ppos_ = world.rooms[cur_room]["out"]
            elif mount == "trineo":
                ppos_ = (sl["x"], sl["z"])
            else:
                ppos_ = (px, pz)
            draw_map(screen, world, (ppos_[0], ppos_[1]), yaw, mk, t)
        if morning_card > 0:
            draw_morning_card()
        dlg.draw(screen, t)
        if t < 1.5:
            bf = pygame.Surface((W, H))
            bf.fill((0, 0, 0))
            bf.set_alpha(int(255 * (1 - t / 1.5)))
            screen.blit(bf, (0, 0))
        if not TEST and frames % 30 == 0:
            pygame.display.set_caption(f"La Casita de Santa - ¡Feliz Navidad!   ({clock.get_fps():.0f} fps)")
        pygame.display.flip()


# =============================================================================
def main():
    audio = Audio()
    audio.start_music()
    try:
        game(audio)
    except QuitGame:
        pass
    pygame.quit()


if __name__ == "__main__":
    main()
