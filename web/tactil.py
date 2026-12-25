"""Controles táctiles para jugar en iPad / móvil (versión web).

Se activan solos al primer toque en la pantalla:
  · joystick (abajo a la izquierda) = caminar; empujar a tope = correr
  · arrastrar el dedo por el resto de la pantalla = mirar
  · tocar sin arrastrar = clic (lanzar bola, pasar diálogo, botones del menú)
  · botones: E (interactuar), saltar, bajar (trineo), y arriba: menú, mapa, cámara, lista
"""
import math

import pygame

_ON = [False]
_VKEYS = set()          # teclas "apretadas" por los botones táctiles
_TOUCH = {}             # finger_id -> dict(kind, x0, y0, x, y, t0, moved)
_JOY = {"id": None, "dx": 0.0, "dy": 0.0}
_W, _H = 1100, 680
_FONT = {}
_TIME = [0]


def setup(w, h):
    global _W, _H
    _W, _H = w, h


def _joy_center():
    return (150, _H - 150)


JOY_R = 92


def _buttons():
    """Lista de (nombre, centro, radio, etiqueta, tecla, mantener)."""
    r = 50
    bx, by = _W - 105, _H - 120
    return [
        ("saltar", (bx, by), r + 6, "Saltar", pygame.K_SPACE, True),
        ("e", (bx - 132, by + 28), r, "E", pygame.K_e, False),
        ("bajar", (bx + 8, by - 128), 36, "Bajar", pygame.K_c, True),
        ("esc", (48, 140), 30, "Menú", pygame.K_ESCAPE, False),
        ("mapa", (124, 140), 30, "Mapa", pygame.K_m, False),
        ("cam", (200, 140), 30, "Vista", pygame.K_v, False),
        ("lista", (276, 140), 30, "Lista", pygame.K_TAB, False),
    ]


def _hit_button(x, y):
    for b in _buttons():
        if (x - b[1][0]) ** 2 + (y - b[1][1]) ** 2 <= (b[2] + 10) ** 2:
            return b
    return None


def _post_key(key, down=True):
    t = pygame.KEYDOWN if down else pygame.KEYUP
    pygame.event.post(pygame.event.Event(t, key=key, mod=0, unicode="", scancode=0))


def _update_joy_keys():
    for k in (pygame.K_w, pygame.K_a, pygame.K_s, pygame.K_d, pygame.K_LSHIFT):
        _VKEYS.discard(k)
    dx, dy = _JOY["dx"], _JOY["dy"]
    m = math.hypot(dx, dy)
    if m < 0.25:
        return
    if dy < -0.38:
        _VKEYS.add(pygame.K_w)
    if dy > 0.38:
        _VKEYS.add(pygame.K_s)
    if dx < -0.38:
        _VKEYS.add(pygame.K_a)
    if dx > 0.38:
        _VKEYS.add(pygame.K_d)
    if m > 0.92 and dy < 0:
        _VKEYS.add(pygame.K_LSHIFT)


def filter_events(evs):
    """Convierte los toques en eventos de teclado/ratón que el juego ya entiende."""
    out = []
    for e in evs:
        if e.type in (pygame.FINGERDOWN, pygame.FINGERMOTION, pygame.FINGERUP):
            _ON[0] = True
            x, y = e.x * _W, e.y * _H
            fid = e.finger_id
            if e.type == pygame.FINGERDOWN:
                jx, jy = _joy_center()
                b = _hit_button(x, y)
                if b:
                    _TOUCH[fid] = {"kind": "btn", "b": b}
                    if b[5]:
                        _VKEYS.add(b[4])
                    out.append(pygame.event.Event(pygame.KEYDOWN, key=b[4], mod=0, unicode="", scancode=0))
                elif x < _W * 0.38 and y > _H * 0.45:
                    _TOUCH[fid] = {"kind": "joy"}
                    _JOY["id"] = fid
                    _JOY["c"] = (x, y) if math.hypot(x - jx, y - jy) > JOY_R * 1.3 else (jx, jy)
                    _JOY["dx"] = _JOY["dy"] = 0.0
                else:
                    _TOUCH[fid] = {"kind": "look", "x0": x, "y0": y, "x": x, "y": y,
                                   "t0": pygame.time.get_ticks(), "moved": 0.0}
            elif e.type == pygame.FINGERMOTION:
                tch = _TOUCH.get(fid)
                if not tch:
                    continue
                if tch["kind"] == "joy":
                    cx, cy = _JOY.get("c", _joy_center())
                    dx, dy = (x - cx) / JOY_R, (y - cy) / JOY_R
                    m = math.hypot(dx, dy)
                    if m > 1:
                        dx, dy = dx / m, dy / m
                    _JOY["dx"], _JOY["dy"] = dx, dy
                    _update_joy_keys()
                elif tch["kind"] == "look":
                    rx, ry = (x - tch["x"]) * 2.2, (y - tch["y"]) * 2.2
                    tch["moved"] += abs(x - tch["x"]) + abs(y - tch["y"])
                    tch["x"], tch["y"] = x, y
                    out.append(pygame.event.Event(pygame.MOUSEMOTION, pos=(int(x), int(y)), rel=(rx, ry), buttons=(0, 0, 0)))
            else:
                tch = _TOUCH.pop(fid, None)
                if not tch:
                    continue
                if tch["kind"] == "joy":
                    _JOY["id"] = None
                    _JOY["dx"] = _JOY["dy"] = 0.0
                    _update_joy_keys()
                elif tch["kind"] == "btn":
                    b = tch["b"]
                    _VKEYS.discard(b[4])
                    out.append(pygame.event.Event(pygame.KEYUP, key=b[4], mod=0, unicode="", scancode=0))
                elif tch["kind"] == "look":
                    if tch["moved"] < 14 and pygame.time.get_ticks() - tch["t0"] < 450:
                        _LAST_TAP[0] = (int(x), int(y))
                        out.append(pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=(int(x), int(y)), button=1, touch=False))
                        out.append(pygame.event.Event(pygame.MOUSEBUTTONUP, pos=(int(x), int(y)), button=1, touch=False))
            continue
        # los toques también llegan como ratón "de mentira": se ignoran (ya se tratan arriba)
        if _ON[0] and e.type in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP, pygame.MOUSEMOTION) and getattr(e, "touch", False):
            continue
        out.append(e)
    return out


_LAST_TAP = [(-1, -1)]


def mouse_pos():
    """Posición del puntero: con dedos, el último toque (para resaltar botones del menú)."""
    if _ON[0]:
        return _LAST_TAP[0]
    return pygame.mouse.get_pos()


class _Keys:
    def __init__(self, real):
        self.real = real

    def __getitem__(self, k):
        return bool(self.real[k]) or (k in _VKEYS)

    def __len__(self):
        return len(self.real)


_real_get_pressed = pygame.key.get_pressed


def get_pressed():
    return _Keys(_real_get_pressed())


def _font(sz):
    if sz not in _FONT:
        _FONT[sz] = pygame.font.Font(None, sz)
    return _FONT[sz]


_SPR = {}


def _sprite(key, fn, size):
    if key not in _SPR:
        sf = pygame.Surface(size, pygame.SRCALPHA)
        fn(sf)
        _SPR[key] = sf
    return _SPR[key]


def _btn_sprite(lab, r, on):
    def fn(sf):
        c = (r + 4, r + 4)
        pygame.draw.circle(sf, (200, 40, 50, 200) if on else (20, 30, 60, 130), c, r)
        pygame.draw.circle(sf, (255, 225, 140, 200), c, r, 3)
        f = _font(40 if len(lab) == 1 else (26 if r > 40 else 22))
        tx = f.render(lab, True, (255, 255, 255))
        sf.blit(tx, tx.get_rect(center=c))
    return _sprite(("b", lab, r, on), fn, (2 * r + 8, 2 * r + 8))


def draw(surf):
    """Dibuja el joystick y los botones encima del juego (solo si se ha tocado la pantalla).
    Las piezas se dibujan una vez y luego solo se copian: así no frena el juego."""
    if not _ON[0]:
        return
    cx, cy = _JOY.get("c", _joy_center()) if _JOY["id"] is not None else _joy_center()

    def base(sf):
        pygame.draw.circle(sf, (255, 255, 255, 38), (JOY_R + 2, JOY_R + 2), JOY_R)
        pygame.draw.circle(sf, (255, 255, 255, 120), (JOY_R + 2, JOY_R + 2), JOY_R, 3)

    def knob(sf):
        pygame.draw.circle(sf, (255, 255, 255, 150), (40, 40), 38)
        pygame.draw.circle(sf, (200, 40, 50, 160), (40, 40), 38, 4)
    surf.blit(_sprite("base", base, (2 * JOY_R + 4, 2 * JOY_R + 4)), (int(cx) - JOY_R - 2, int(cy) - JOY_R - 2))
    kx, ky = cx + _JOY["dx"] * JOY_R * 0.7, cy + _JOY["dy"] * JOY_R * 0.7
    surf.blit(_sprite("knob", knob, (80, 80)), (int(kx) - 40, int(ky) - 40))
    pressed = {t["b"][0] for t in _TOUCH.values() if t["kind"] == "btn"}
    for name, (bx, by), r, lab, key, hold in _buttons():
        surf.blit(_btn_sprite(lab, r, name in pressed), (int(bx) - r - 4, int(by) - r - 4))
