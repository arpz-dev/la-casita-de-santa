"""Controles táctiles para jugar en el móvil o la tablet (versión web).

Salen solos en pantallas táctiles (o al primer toque):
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


def _js_window():
    """El objeto window del navegador (solo existe en la versión web)."""
    try:
        import platform as _pf
        return _pf.window
    except Exception:
        return None


def setup(w, h):
    global _W, _H
    _W, _H = w, h
    win = _js_window()
    try:                 # móvil o tablet: los controles salen desde el principio
        if win is not None and int(win.navigator.maxTouchPoints) > 0:
            _ON[0] = True
    except Exception:
        pass


_PORTRAIT = {"t": -1.0, "on": False}


def _portrait():
    """¿Pantalla en vertical? (se mira dos veces por segundo, preguntar al navegador cuesta)."""
    now = pygame.time.get_ticks() / 1000.0
    if now - _PORTRAIT["t"] > 0.5:
        _PORTRAIT["t"] = now
        win = _js_window()
        try:
            _PORTRAIT["on"] = win is not None and int(win.innerHeight) > int(win.innerWidth) * 1.15
        except Exception:
            _PORTRAIT["on"] = False
    return _PORTRAIT["on"]


def _draw_rotate(surf):
    def fn(sf):
        sf.fill((14, 22, 52))
        cx, cy = _W // 2, _H // 2 - 40
        pygame.draw.rect(sf, (255, 225, 140), (cx - 46, cy - 80, 92, 160), 6, border_radius=16)
        pygame.draw.circle(sf, (255, 225, 140), (cx, cy + 62), 7)
        pygame.draw.arc(sf, (230, 60, 70), (cx - 120, cy - 120, 240, 240), 0.3, 1.3, 8)
        pygame.draw.polygon(sf, (230, 60, 70), [(cx + 118, cy - 30), (cx + 98, cy - 2), (cx + 132, cy + 2)])
        for txt, sz, y in (("Gira el dispositivo", 72, cy + 150), ("El pueblo se ve mejor en horizontal", 40, cy + 210)):
            tx = _font(sz).render(txt, True, (255, 255, 255))
            sf.blit(tx, tx.get_rect(center=(cx, y)))
    if "girar" not in _SPR:             # opaca: una capa transparente a pantalla completa es carísima en el navegador
        sf = pygame.Surface((_W, _H))
        fn(sf)
        _SPR["girar"] = sf
    surf.blit(_SPR["girar"], (0, 0))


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


_DBG = {"on": None, "last": 0, "ema": 0.0}


PERF = None


def debug_on():
    if _DBG["on"] is None:
        win = _js_window()
        try:
            _DBG["on"] = win is not None and "fps" in str(win.location.search)
        except Exception:
            _DBG["on"] = False
    return _DBG["on"]


_PROF = {"n": 0, "p": None}


class _MiniPerfil:
    """Perfilador mínimo con sys.setprofile (el Python del navegador no trae cProfile)."""

    def __init__(self):
        import time
        self.now = time.perf_counter
        self.pila, self.tot, self.n = [], {}, {}

    def __call__(self, frame, event, arg):
        t = self.now()
        if event == "call" or event == "c_call":
            if event == "call":
                k = f"{frame.f_code.co_name}:{frame.f_code.co_firstlineno}"
            else:
                k = "C " + getattr(arg, "__qualname__", str(arg))
            self.pila.append([k, t, 0.0])
        elif self.pila:
            k, t0, hijos = self.pila.pop()
            el = t - t0
            self.tot[k] = self.tot.get(k, 0.0) + el - hijos
            self.n[k] = self.n.get(k, 0) + 1
            if self.pila:
                self.pila[-1][2] += el


def _perfil():
    """?fps&perfil: perfila los fotogramas 450 a 550 y lo escribe en la consola del navegador."""
    import sys
    _PROF["n"] += 1
    n = _PROF["n"]
    if n == 450:
        _PROF["p"] = _MiniPerfil()
        sys.setprofile(_PROF["p"])
    elif n == 550 and _PROF["p"]:
        sys.setprofile(None)
        p = _PROF["p"]
        filas = sorted(p.tot.items(), key=lambda kv: -kv[1])[:45]
        txt = "\n".join(f"{v * 10:8.2f} ms/fot  {p.n[k] / 100:8.1f}/fot  {k}" for k, v in filas)
        _js_window().console.log("PERFIL\n" + txt)


def _draw_fps(surf):
    """Con ?fps en la dirección se ven los fotogramas por segundo y la calidad elegida."""
    if not debug_on():
        return
    try:
        if "perfil" in str(_js_window().location.search):
            _perfil()
    except Exception as ex:
        _js_window().console.log("PERFIL error " + repr(ex))
    now = pygame.time.get_ticks()
    ms = now - _DBG["last"]
    _DBG["last"] = now
    if 0 < ms < 1000:
        _DBG["ema"] = ms if _DBG["ema"] <= 0 else _DBG["ema"] * 0.9 + ms * 0.1
    import sys
    m = sys.modules.get("__main__")
    q = getattr(m, "Q", {}).get("lvl", -1)
    names = getattr(m, "Q_NAMES", [])
    lab = f"{1000 / max(_DBG['ema'], 1):.0f} fps · calidad {names[q] if 0 <= q < len(names) else '?'}"
    tx = _font(26).render(lab, True, (255, 255, 120), (0, 0, 0))
    surf.blit(tx, (_W // 2 - tx.get_width() // 2, 6))
    if PERF:
        lab = "  ".join(f"{k} {v:.0f}ms" for k, v in sorted(PERF.items()) if v >= 0.5)
        tx = _font(24).render(lab, True, (255, 255, 120), (0, 0, 0))
        surf.blit(tx, (_W // 2 - tx.get_width() // 2, 30))


def draw(surf):
    """Dibuja el joystick y los botones encima del juego (solo si se ha tocado la pantalla).
    Las piezas se dibujan una vez y luego solo se copian: así no frena el juego."""
    _draw_fps(surf)
    if _ON[0] and _portrait():
        _draw_rotate(surf)
        return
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
