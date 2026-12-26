#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
LA CASITA DE SANTA  -  versión con el motor 3D Ursina (tarjeta gráfica)
======================================================================
El mismo juego que casita_navidena.py (eres Elfi: misiones, regalos, Chispa,
Papá Noel, el tren, Trueno, Rodolfo y los renos de Santa, el trineo, la carta...),
pero dibujado con Ursina/Panda3D:
luz del sol o de la luna con sombras de verdad, niebla, luces que brillan,
cielo con estrellas y mucha más fluidez.

Requisitos:  pip install ursina pygame numpy
Ejecutar:    python pueblo_ursina.py            (pantalla completa)
             python pueblo_ursina.py --ventana  (en una ventana)
             python pueblo_ursina.py --primera  (empezar en primera persona)
V (o F5) cambia entre primera y tercera persona.
Necesita casita_navidena.py en la misma carpeta (de ahí salen el pueblo,
los personajes y la historia).
"""
import inspect
import math
import os
import random
import sys

TEST = "--test" in sys.argv
WINDOWED = "--ventana" in sys.argv or TEST

# casita_navidena dibuja el HUD con pygame en una superficie invisible
os.environ["SDL_VIDEODRIVER"] = "dummy"
# el HUD tiene la misma forma que la pantalla (así los paneles llegan a las esquinas)
if not WINDOWED:
    try:
        from screeninfo import get_monitors
        _mons = get_monitors()
        _m = next((m for m in _mons if getattr(m, "is_primary", False)), _mons[0])
        os.environ["CASITA_W"] = str(int(min(1700, max(1000, round(680 * _m.width / _m.height)))))
    except Exception:
        pass
_argv = sys.argv
sys.argv = [sys.argv[0], "--ventana"] + (["--test"] if TEST else [])
import casita_navidena as cn          # noqa: E402
from casita_navidena import *         # noqa: E402,F401,F403
_ENV_CACHE, _pc_tree = cn._ENV_CACHE, cn._pc_tree   # nombres con _ que import * no trae
sys.argv = _argv

import numpy as np                    # noqa: E402
import pygame                         # noqa: E402
from panda3d.core import (loadPrcFileData, Geom, GeomNode, GeomTriangles, GeomVertexArrayFormat, GeomVertexData,  # noqa: E402
                          GeomVertexFormat, GeomEnums, InternalName, Shader as PShader, Texture as PTexture,
                          TransparencyAttrib, ColorBlendAttrib, BitMask32, DirectionalLight as PDirLight,
                          OrthographicLens, NodePath, TextureStage, OmniBoundingVolume, PTA_LVecBase4f, Filename, Vec3 as PVec3, Vec4 as PVec4, CullFaceAttrib)

loadPrcFileData("", ("sync-video false\n" if "--perf" in sys.argv else "sync-video true\n") + "framebuffer-multisample 1\nmultisamples 4\ntextures-power-2 none\n"
                    "audio-library-name null\nwindow-title La Casita de Santa\n")
if sys.platform == "darwin" or "--core" in sys.argv:
    # macOS solo da OpenGL moderno (perfil core 3.2+) si se pide; los shaders del pueblo son GLSL 150
    loadPrcFileData("", "gl-version 3 2\n")
if TEST:
    loadPrcFileData("", "window-type offscreen\nwin-size 1100 680\n")

from ursina import Ursina, Entity, camera, window, mouse, held_keys, application, Texture as UTexture  # noqa: E402

application.development_mode = False
_kw = {"size": (1280, 792)} if WINDOWED and not TEST else {}
if TEST:
    _kw = {"size": (1100, 680)}
app = Ursina(title="La Casita de Santa", borderless=False, fullscreen=not WINDOWED, vsync=True, **_kw)
try:                                    # antialiasing: bordes suaves en vez de escalones de píxeles
    from panda3d.core import AntialiasAttrib
    render.set_antialias(AntialiasAttrib.M_multisample)
except Exception:
    pass
for _attr in ("fps_counter", "exit_button", "cog_button", "entity_counter", "collider_counter"):
    _w = getattr(window, _attr, None)
    if _w is not None:
        try:
            _w.enabled = False
        except Exception:
            pass
try:
    window.color = (0, 0, 0, 1)
except Exception:
    pass
try:
    camera.overlay.enabled = False   # cuadro transparente de Ursina que no usamos (en Mac taparía todo de negro)
except Exception:
    pass

base = application.base
render = base.render
try:
    mouse.traverse_target = None
    mouse.update_step = 10 ** 9
    if not TEST:
        mouse.visible = False      # el puntero es un copo de nieve
except Exception:
    pass

# =============================================================================
#  Geometría: de los polígonos del juego a la tarjeta gráfica
# =============================================================================
_fmt_arr = GeomVertexArrayFormat()
_fmt_arr.addColumn(InternalName.getVertex(), 3, GeomEnums.NT_float32, GeomEnums.C_point)
_fmt_arr.addColumn(InternalName.getNormal(), 3, GeomEnums.NT_float32, GeomEnums.C_normal)
_fmt_arr.addColumn(InternalName.getColor(), 4, GeomEnums.NT_float32, GeomEnums.C_color)
_fmt_arr.addColumn(InternalName.getTexcoord(), 2, GeomEnums.NT_float32, GeomEnums.C_texcoord)
VFMT = GeomVertexFormat.registerFormat(GeomVertexFormat(_fmt_arr))


def _geom_node(name, verts, idx, usage=Geom.UH_static):
    """verts: (n, 12) float32 [pos3 normal3 color4 uv2]."""
    vd = GeomVertexData(name, VFMT, usage)
    vd.unclean_set_num_rows(len(verts))
    memoryview(vd.modify_array(0)).cast("B")[:] = np.ascontiguousarray(verts, np.float32).tobytes()
    prim = GeomTriangles(usage)
    prim.set_index_type(GeomEnums.NT_uint32)
    arr = prim.modify_vertices()
    arr.unclean_set_num_rows(len(idx))
    memoryview(arr).cast("B")[:] = np.ascontiguousarray(idx, np.uint32).tobytes()
    g = Geom(vd)
    g.add_primitive(prim)
    node = GeomNode(name)
    node.add_geom(g)
    return node


def _to_panda(a):
    """Ursina configura Panda con y hacia arriba: las coordenadas del juego valen tal cual."""
    return a


def mesh_arrays(m):
    V, N, C, E = m.V, m.N, m.C, m.E
    F = len(V)
    if F == 0:
        return np.zeros((0, 12), np.float32), np.zeros(0, np.uint32)
    pos = _to_panda(V).reshape(-1, 3)
    nrm = np.repeat(_to_panda(N), 4, axis=0)
    col = np.empty((F, 4))
    col[:, :3] = np.clip(C, 0, 255) / 255.0
    col[:, 3] = np.where(E, 0.5, 1.0)        # alfa 0.5 = cara que brilla sola
    col = np.repeat(col, 4, axis=0)
    uv = np.zeros((F * 4, 2))
    verts = np.hstack([pos, nrm, col, uv]).astype(np.float32)
    base_ = np.arange(F, dtype=np.uint32) * 4
    tri1 = np.stack([base_, base_ + 1, base_ + 2], 1)
    quad = np.any(np.abs(V[:, 3] - V[:, 2]) > 1e-9, axis=1)
    tri2 = np.stack([base_, base_ + 2, base_ + 3], 1)[quad]
    idx = np.concatenate([tri1.ravel(), tri2.ravel()]).astype(np.uint32)
    return verts, idx


def make_mesh_np(m, name="malla"):
    verts, idx = mesh_arrays(m)
    return NodePath(_geom_node(name, verts, idx))


# =============================================================================
#  Shaders
# =============================================================================
WORLD_VS = """#version 150
uniform mat4 p3d_ModelViewProjectionMatrix;
uniform mat4 p3d_ModelMatrix;
uniform mat4 p3d_ModelViewMatrix;
uniform mat3 p3d_NormalMatrix;
uniform struct { vec4 position; vec3 color; sampler2DShadow shadowMap; mat4 shadowViewMatrix; } p3d_LightSource[1];
in vec4 vertex; in vec3 normal; in vec4 p3d_Color;
out vec3 wpos; out vec3 wnrm; out vec4 vcol; out vec4 scoord;
void main() {
    gl_Position = p3d_ModelViewProjectionMatrix * vertex;
    wpos = (p3d_ModelMatrix * vertex).xyz;
    wnrm = normalize(mat3(p3d_ModelMatrix) * normal);
    vcol = p3d_Color;
    vec4 vp = p3d_ModelViewMatrix * vertex;
    scoord = p3d_LightSource[0].shadowViewMatrix * vp;
}
"""
WORLD_FS = """#version 150
uniform struct { vec4 position; vec3 color; sampler2DShadow shadowMap; mat4 shadowViewMatrix; } p3d_LightSource[1];
uniform vec3 sun_dir; uniform vec3 sun_col; uniform vec3 sky_amb; uniform vec3 ground_amb;
uniform vec3 fog_col; uniform vec2 fog_range; uniform vec3 cam_pos; uniform float emis_k; uniform float use_shadow;
uniform vec4 lp[20]; uniform vec4 lc[20]; uniform int nl;
in vec3 wpos; in vec3 wnrm; in vec4 vcol; in vec4 scoord;
out vec4 frag;
float shadow_at(vec4 sc) {
    float s = 0.0;
    for (int i = -1; i <= 1; i++) for (int j = -1; j <= 1; j++) {     // sombras suaves (9 muestras)
        vec4 c = sc; c.xy += vec2(float(i), float(j)) * 0.0011 * sc.w; c.z -= 0.0012 * sc.w;
        s += textureProj(p3d_LightSource[0].shadowMap, c);
    }
    return s / 9.0;
}
void main() {
    vec3 base = vcol.rgb;
    vec3 n = normalize(wnrm);
    vec3 col;
    if (vcol.a < 0.75) {
        col = base * emis_k;
    } else {
        float ndl = max(dot(n, sun_dir), 0.0);
        float sh = use_shadow > 0.5 ? shadow_at(scoord) : 1.0;
        vec3 amb = mix(ground_amb, sky_amb, n.y * 0.5 + 0.5);
        // farolas, ventanas, chimeneas... (luz cálida que cae sobre la nieve y las paredes)
        vec3 pl = vec3(0.0);
        for (int i = 0; i < 20; i++) {
            if (i >= nl) break;
            vec3 d = lp[i].xyz - wpos;
            float dist = length(d);
            float att = clamp(1.0 - dist / lp[i].w, 0.0, 1.0);
            att *= att;
            float nd = max(dot(n, d / max(dist, 0.001)), 0.0) * 0.8 + 0.2;
            pl += lc[i].rgb * att * nd;
        }
        col = base * (amb + sun_col * ndl * sh + pl);
        // un poco de brillo de nieve en las caras horizontales al sol
        col += vec3(0.05) * pow(max(n.y, 0.0), 8.0) * sh * length(sun_col);
    }
    // si una luz satura el color, se suaviza en vez de quemarse
    float mc = max(col.r, max(col.g, col.b));
    if (mc > 0.85) col *= (0.85 + (mc - 0.85) / (1.0 + (mc - 0.85) * 2.5)) / mc;
    float d = length(wpos - cam_pos);
    float f = clamp((d - fog_range.x) / (fog_range.y - fog_range.x), 0.0, 1.0);
    if (vcol.a < 0.75) f *= 0.4;
    frag = vec4(mix(col, fog_col, f), 1.0);
}
"""
SPRITE_VS = """#version 150
uniform mat4 p3d_ModelViewMatrix;
uniform mat4 p3d_ProjectionMatrix;
in vec4 vertex; in vec3 normal; in vec4 p3d_Color; in vec2 p3d_MultiTexCoord0;
out vec2 corner; out vec4 vcol; out float blink; out float vdist;
void main() {
    vec4 vp = p3d_ModelViewMatrix * vertex;
    vp.xy += p3d_MultiTexCoord0 * normal.x;
    gl_Position = p3d_ProjectionMatrix * vp;
    corner = p3d_MultiTexCoord0; vcol = p3d_Color; blink = normal.y; vdist = length(vp.xyz);
}
"""
SPRITE_FS = """#version 150
uniform float time; uniform vec3 fog_col; uniform vec2 fog_range; uniform float glow_mode; uniform float glow_k; uniform vec4 p3d_ColorScale;
in vec2 corner; in vec4 vcol; in float blink; in float vdist;
out vec4 frag;
void main() {
    float d = length(corner);
    if (d > 1.0) discard;
    float f = 1.0;
    if (blink >= 0.0) f = sin(time * 2.6 + blink) > -0.25 ? 1.0 : 0.25;
    if (glow_mode > 0.5) {
        float a = pow(1.0 - d, 2.2) * glow_k * p3d_ColorScale.a;
        frag = vec4(vcol.rgb * a, 1.0);
    } else {
        float a = smoothstep(1.0, 0.55, d) * vcol.a * p3d_ColorScale.a;
        float fg = clamp((vdist - fog_range.x) / (fog_range.y - fog_range.x), 0.0, 1.0) * 0.4;
        vec3 c = mix(vcol.rgb * f * (1.0 + 0.35 * (1.0 - d)), fog_col, fg);
        frag = vec4(c, a);
    }
}
"""
SKY_VS = """#version 150
uniform mat4 p3d_ModelViewProjectionMatrix;
in vec4 vertex;
out vec3 dir;
void main() { gl_Position = p3d_ModelViewProjectionMatrix * vertex; dir = normalize(vertex.xyz); }
"""
SKY_FS = """#version 150
uniform vec3 zenith; uniform vec3 horizon; uniform vec3 fog_col; uniform float time; uniform float night;
in vec3 dir;
out vec4 frag;
void main() {
    float h = clamp(dir.y, -0.2, 1.0);
    vec3 c = mix(horizon, zenith, pow(max(h, 0.0), 0.55));
    c = mix(c, fog_col, smoothstep(0.08, -0.05, h));
    // aurora boreal suave por la noche
    float band = exp(-pow((h - 0.38 - 0.05 * sin(dir.x * 3.0 + time * 0.2)) * 9.0, 2.0));
    float wave = 0.5 + 0.5 * sin(dir.x * 7.0 + dir.z * 5.0 + time * 0.35);
    c += vec3(0.08, 0.55, 0.35) * band * wave * night * 0.55;
    frag = vec4(c, 1.0);
}
"""
SNOW_VS = """#version 150
uniform mat4 p3d_ModelViewMatrix;
uniform mat4 p3d_ProjectionMatrix;
uniform vec3 cam_pos; uniform float time;
in vec4 vertex; in vec3 normal; in vec2 p3d_MultiTexCoord0;
out vec2 corner; out float vdist;
void main() {
    vec3 box = vec3(56.0, 15.0, 56.0);
    vec3 p = vertex.xyz;
    p.y -= time * normal.y;
    p.x += sin(time * 1.2 + normal.z) * 0.35;
    p.z += cos(time * 0.9 + normal.z * 1.7) * 0.25;
    vec3 rel = mod(p - cam_pos + vec3(28.0, 4.0, 28.0), box) - vec3(28.0, 4.0, 28.0);
    vec4 vp = p3d_ModelViewMatrix * vec4(cam_pos + rel, 1.0);
    vp.xy += p3d_MultiTexCoord0 * normal.x;
    gl_Position = p3d_ProjectionMatrix * vp;
    corner = p3d_MultiTexCoord0; vdist = length(vp.xyz);
}
"""
SNOW_FS = """#version 150
uniform vec3 snow_col; uniform vec2 fog_range;
in vec2 corner; in float vdist;
out vec4 frag;
void main() {
    float d = dot(corner, corner);
    if (d > 1.0) discard;
    float a = (1.0 - d) * (1.0 - clamp((vdist - 6.0) / (fog_range.y * 0.3), 0.0, 1.0));
    frag = vec4(snow_col, a * 0.95);
}
"""
SH_WORLD = PShader.make(PShader.SL_GLSL, WORLD_VS, WORLD_FS)
SH_SNOW = PShader.make(PShader.SL_GLSL, SNOW_VS, SNOW_FS)
SH_SPRITE = PShader.make(PShader.SL_GLSL, SPRITE_VS, SPRITE_FS)
SH_SKY = PShader.make(PShader.SL_GLSL, SKY_VS, SKY_FS)
# HUD y viñeta: shader propio (GLSL 150) para que también se vean en Mac, donde los shaders antiguos de Ursina no compilan
UI_VS = """#version 150
uniform mat4 p3d_ModelViewProjectionMatrix;
in vec4 p3d_Vertex; in vec2 p3d_MultiTexCoord0;
out vec2 uv;
void main() { gl_Position = p3d_ModelViewProjectionMatrix * p3d_Vertex; uv = p3d_MultiTexCoord0; }
"""
UI_FS = """#version 150
uniform sampler2D p3d_Texture0; uniform vec4 p3d_ColorScale;
in vec2 uv; out vec4 frag;
void main() { frag = texture(p3d_Texture0, uv) * p3d_ColorScale; }
"""
SH_UI = PShader.make(PShader.SL_GLSL, UI_VS, UI_FS)


def sprite_arrays(P, R, C, blink=None, alpha=None):
    n = len(P)
    if n == 0:
        return np.zeros((0, 12), np.float32), np.zeros(0, np.uint32)
    pos = np.repeat(_to_panda(np.asarray(P, float)), 4, axis=0)
    nrm = np.zeros((n * 4, 3))
    nrm[:, 0] = np.repeat(np.asarray(R, float), 4)
    nrm[:, 1] = np.repeat(np.full(n, -1.0) if blink is None else np.asarray(blink, float), 4)
    col = np.ones((n * 4, 4))
    col[:, :3] = np.repeat(np.clip(np.asarray(C, float), 0, 255) / 255.0, 4, axis=0)
    if alpha is not None:
        col[:, 3] = np.repeat(alpha, 4)
    uv = np.tile(np.array([[-1, -1], [1, -1], [1, 1], [-1, 1]], float), (n, 1))
    verts = np.hstack([pos, nrm, col, uv]).astype(np.float32)
    b = np.arange(n, dtype=np.uint32) * 4
    idx = np.stack([b, b + 1, b + 2, b, b + 2, b + 3], 1).ravel()
    return verts, idx


class DynSprites:
    """Sprites que cambian cada fotograma (nieve, humo, bolas, chispas...)."""

    def __init__(self, parent, glow_mode=False):
        self.np = parent.attach_new_node("sprites_din")
        self.np.set_shader(SH_SPRITE)
        self.np.set_shader_input("glow_mode", 1.0 if glow_mode else 0.0)
        self._setup_blend(self.np, glow_mode)
        self.child = None

    @staticmethod
    def _setup_blend(np_, glow_mode):
        np_.set_depth_write(False)
        np_.set_bin("fixed", 20 if glow_mode else 10)
        np_.set_two_sided(True)
        np_.hide(BitMask32.bit(1))
        if glow_mode:
            np_.set_transparency(TransparencyAttrib.M_none, 1)
            np_.set_attrib(ColorBlendAttrib.make(ColorBlendAttrib.M_add, ColorBlendAttrib.O_one, ColorBlendAttrib.O_one))
        else:
            np_.set_transparency(TransparencyAttrib.M_alpha)

    def set(self, P, R, C, alpha=None):
        if self.child is not None:
            self.child.remove_node()
            self.child = None
        if len(P) == 0:
            return
        verts, idx = sprite_arrays(P, R, C, alpha=alpha)
        self.child = self.np.attach_new_node(_geom_node("spr", verts, idx, Geom.UH_stream))


# =============================================================================
#  El motor: mundo fijo + modelos que se mueven
# =============================================================================
class Inst:
    __slots__ = ("base", "yaw", "off", "pitch")

    def __init__(self, base_, yaw, off, pitch=0.0):
        self.base, self.yaw, self.off, self.pitch = base_, yaw, off, pitch


class Pitched:
    __slots__ = ("base", "pitch")

    def __init__(self, base_, pitch):
        self.base, self.pitch = base_, pitch

    def transformed(self, yaw, off):
        return Inst(self.base, yaw, off, self.pitch)


class FireInst:
    pass


_orig_transformed = cn.Mesh.transformed
cn.Mesh.transformed = lambda self, yaw, off: Inst(self, yaw, off)
cn.Mesh.pitched = lambda self, pitch: Pitched(self, pitch)


def fire_mesh(t):          # sustituye a la hoguera que se reconstruía cada fotograma
    return FireInst


class Engine:
    def __init__(self):
        self.root = render.attach_new_node("pueblo")
        self.root.set_shader(SH_WORLD)
        self.root.set_two_sided(True)
        self.models = {}       # id(base mesh) -> NodePath modelo
        self.pools = {}        # id -> [NodePath]
        self.dyn_root = self.root.attach_new_node("dinamicos")
        self.spr_root = render.attach_new_node("sprites")
        self.spr_root.set_shader(SH_SPRITE)
        self.dyn_spr = DynSprites(self.spr_root)
        self.dyn_glow = DynSprites(self.spr_root, glow_mode=True)
        self.t = 0.0
        # sol / luna con sombras
        self.sun = PDirLight("sol")
        self.sun.set_color((1, 1, 1, 1))
        self.sun.set_shadow_caster(True, 2048, 2048)
        lens = OrthographicLens()
        lens.set_film_size(80, 80)
        lens.set_near_far(1, 260)
        self.sun.set_lens(lens)
        self.sun.set_camera_mask(BitMask32.bit(1))
        self.sun_np = render.attach_new_node(self.sun)
        self.root.set_light(self.sun_np)
        # cielo
        self.sky = self._make_sky()
        self.stars = None
        self.sunmoon = None
        base.cam.node().set_camera_mask(BitMask32.bit(0))
        self.rig = NodePath("camara")          # NodePath normal de Panda (sin las conversiones de Ursina)
        self.rig.reparent_to(render)
        base.cam.reparent_to(self.rig)
        base.cam.set_pos_hpr(0, 0, 0, 0, 0, 0)
        self.lens = base.cam.node().get_lens()
        self.lens.set_near_far(0.08, 700)

    # ---------------------------------------------------------------- cielo
    def _make_sky(self):
        verts, idx = [], []
        lat, lon = 16, 32
        for i in range(lat + 1):
            th = -0.25 * math.pi + (0.75 * math.pi) * i / lat
            for j in range(lon + 1):
                ph = 2 * math.pi * j / lon
                verts.append([math.cos(th) * math.cos(ph) * 500, math.sin(th) * 500, math.cos(th) * math.sin(ph) * 500,
                              0, 1, 0, 1, 1, 1, 1, 0, 0])
        for i in range(lat):
            for j in range(lon):
                a = i * (lon + 1) + j
                b = a + lon + 1
                idx += [a, b, a + 1, a + 1, b, b + 1]
        np_ = render.attach_new_node(_geom_node("cielo", np.array(verts), np.array(idx)))
        np_.set_shader(SH_SKY)
        np_.set_bin("background", 0)
        np_.set_depth_write(False)
        np_.set_two_sided(True)
        np_.set_light_off()
        np_.hide(BitMask32.bit(1))
        return np_

    def setup(self, world):
        self.world = world
        static = cn.Mesh.cat([world.mesh_out_near, world.mesh_rooms])
        self.static = self.root.attach_new_node("pueblo_fijo")
        cen = static.V.mean(axis=1)
        CELL = 22.0
        keys = np.floor(cen[:, 0] / CELL).astype(np.int64) * 100000 + np.floor(cen[:, 2] / CELL).astype(np.int64)
        for k in np.unique(keys):
            sel = keys == k
            sub = cn.Mesh(*(getattr(static, a)[sel] for a in cn.Mesh.__slots__))
            make_mesh_np(sub, "trozo").reparent_to(self.static)
        # nieve que cae (se mueve sola en la tarjeta gráfica)
        rs = np.random.RandomState(7)
        NS = 2800
        P = np.column_stack([rs.uniform(0, 56, NS), rs.uniform(0, 15, NS), rs.uniform(0, 56, NS)])
        verts, idx = sprite_arrays(P, rs.uniform(0.035, 0.06, NS), np.full((NS, 3), 255.0))
        verts[:, 4] = np.repeat(rs.uniform(0.9, 1.8, NS), 4)       # velocidad de caída
        verts[:, 5] = np.repeat(rs.uniform(0, 6.28, NS), 4)        # fase del vaivén
        self.snow = render.attach_new_node(_geom_node("nieve", verts, idx))
        self.snow.set_shader(SH_SNOW)
        self.snow.set_transparency(TransparencyAttrib.M_alpha)
        self.snow.set_depth_write(False)
        self.snow.set_bin("fixed", 12)
        self.snow.set_two_sided(True)
        self.snow.hide(BitMask32.bit(1))
        self.snow.node().set_bounds(OmniBoundingVolume())
        self.snow.node().set_final(True)
        # luces que iluminan: (x, y, z, alcance) y color
        def lights_of(gl, kind):
            out = []
            for (pos, r, col) in gl:
                c = np.array(col, float)
                c = c / max(1.0, c.max())
                if kind == "out":
                    if r >= 6:          # el gran árbol de la plaza
                        rng_, k_ = 15.0, 0.9
                        c = np.array([1.0, 0.82, 0.55])
                    elif r >= 2.45:     # farolas
                        rng_, k_ = 10.0, 1.05
                    elif r >= 2.0:      # ventanas grandes del taller
                        rng_, k_ = 6.5, 0.75
                    else:               # ventanas y puestos
                        rng_, k_ = 5.2, 0.65
                else:
                    rng_, k_ = (r * 3.4, 1.0) if r < 3 else (9.0, 1.0)
                out.append([pos[0], pos[1], pos[2], rng_, c[0] * k_, c[1] * k_, c[2] * k_])
            return np.array(out, float).reshape(-1, 7)
        self.lights = {"out": lights_of(world.glows_out, "out"), "in": lights_of(world.glows_in, "in"),
                       "room": lights_of(world.glows_room, "room")}
        self.lp = PTA_LVecBase4f.empty_array(20)
        self.lc = PTA_LVecBase4f.empty_array(20)
        # luces de Navidad, guirnaldas... (parpadean en el shader)
        for s_ in (world.out_spr, world.in_spr, world.room_spr):
            verts, idx = sprite_arrays(s_.P, s_.R * 1.15, s_.C, s_.blink)
            self.spr_root.attach_new_node(_geom_node("luces", verts, idx))
        # halos de luz de ventanas y farolas (aditivos)
        gl = world.glows_out + world.glows_in + world.glows_room
        gnp = self.spr_root.attach_new_node("halos")
        gnp.set_shader_input("glow_mode", 1.0)
        DynSprites._setup_blend(gnp, True)
        P = [g[0] for g in gl]
        R = [g[1] * 0.75 for g in gl]
        C = [tuple(min(255, c * 2.2) for c in g[2]) for g in gl]
        verts, idx = sprite_arrays(P, R, C)
        gnp.attach_new_node(_geom_node("halos", verts, idx))
        self.halos = gnp
        hp = self.spr_root.attach_new_node("halos_bombillas")
        hp.set_shader_input("glow_mode", 1.0)
        DynSprites._setup_blend(hp, True)
        for s_, kr, kc in ((world.out_spr, 4.0, 0.42), (world.in_spr, 2.0, 0.25), (world.room_spr, 2.0, 0.25)):
            if len(s_.P):
                verts, idx = sprite_arrays(s_.P, s_.R * kr, np.asarray(s_.C, float) * kc, s_.blink)
                hp.attach_new_node(_geom_node("halos_b", verts, idx))
        self.bulb_halos = hp
        sprn = self.spr_root
        DynSprites._setup_blend(sprn, False)
        sprn.set_shader_input("glow_mode", 0.0)
        # estrellas, sol y luna
        rs = np.random.RandomState(4)
        d = rs.normal(size=(700, 3))
        d[:, 1] = np.abs(d[:, 1]) + 0.05
        d /= np.linalg.norm(d, axis=1)[:, None]
        self.star_dirs = d * 420
        verts, idx = sprite_arrays(self.star_dirs, rs.uniform(0.6, 1.6, 700), np.tile([255.0, 250, 235], (700, 1)), rs.uniform(0, 6.3, 700))
        self.stars = render.attach_new_node(_geom_node("estrellas", verts, idx))
        self.stars.set_shader(SH_SPRITE)
        self.stars.set_shader_input("glow_mode", 0.0)
        DynSprites._setup_blend(self.stars, False)
        self.stars.set_bin("background", 2)
        self.stars.set_transparency(TransparencyAttrib.M_alpha)
        self.sunmoon = DynSprites(render, glow_mode=False)
        self.sunmoon.np.set_bin("background", 3)
        self.sunglow = DynSprites(render, glow_mode=True)
        self.sunglow.np.set_bin("background", 4)
        # hoguera animada
        self.fire = make_mesh_np(cn.fire_mesh(0.0), "hoguera")
        self.fire.reparent_to(self.root)
        self.fire.hide()

    def model(self, m):
        k = id(m)
        if k not in self.models:
            self.models[k] = make_mesh_np(m, "modelo")
            self.pools[k] = []
        return k

    # ---------------------------------------------------------------- un fotograma
    def frame(self, dyn, spr, mode, fog, light, day, glow_k, t, cam, extra_glows):
        self.t = t
        used = {}
        fire_on = False
        for it in dyn:
            if it is FireInst:
                fire_on = True
                continue
            if not isinstance(it, Inst):
                continue
            k = self.model(it.base)
            n = used.get(k, 0)
            pool = self.pools[k]
            if n >= len(pool):
                pool.append(self.models[k].instance_to(self.dyn_root))
            np_ = pool[n]
            np_.show()
            x, y, z = it.off
            np_.set_pos_hpr(float(x), float(y), float(z), -math.degrees(it.yaw), math.degrees(it.pitch), 0)
            used[k] = n + 1
        for k, pool in self.pools.items():
            for np_ in pool[used.get(k, 0):]:
                np_.hide()
        if fire_on:
            self.fire.show()
            self.fire.set_sy(0.85 + 0.25 * abs(math.sin(t * 9)))
        else:
            self.fire.hide()
        # sprites dinámicos
        P, R, C = spr
        self.dyn_spr.set(P, R, C)
        if extra_glows:
            self.dyn_glow.set([g[0] for g in extra_glows], [g[1] for g in extra_glows], [g[2] for g in extra_glows])
        else:
            self.dyn_glow.set([], [], [])
        # cámara (mismas cuentas que el juego original)
        self.rig.set_pos_hpr(float(cam.pos[0]), float(cam.pos[1]), float(cam.pos[2]),
                             -math.degrees(cam.yaw), math.degrees(cam.pitch), 0)
        ar = base.get_aspect_ratio()
        vf = 2 * math.degrees(math.atan(HH / FOCAL))
        hf = 2 * math.degrees(math.atan(math.tan(math.radians(vf / 2)) * ar))
        self.lens.set_fov(hf, vf)
        # luz y niebla según el sitio
        night = 1.0 - day
        if mode == "room":
            sun_k, amb_sky, amb_gr, fogc, fr, sky = 0.0, (1.05, 0.9, 0.75), (0.75, 0.6, 0.48), (34, 24, 18), (16, 70), False
        elif mode == "in":
            sun_k, amb_sky, amb_gr, fogc, fr, sky = 0.15, (1.05, 0.92, 0.78), (0.78, 0.62, 0.5), cn.FOG, (28, 95), True
        else:
            sun_k = 1.0
            amb_sky = tuple(lerp(a, b, day) for a, b in zip((0.34, 0.40, 0.62), (0.62, 0.68, 0.80)))
            amb_gr = tuple(lerp(a, b, day) for a, b in zip((0.22, 0.24, 0.36), (0.48, 0.50, 0.56)))
            fogc, fr, sky = fog, (24, 115), True
        sun_dir = np.array([0.45, 0.62, 0.64]) if day > 0.5 else np.array([-0.35, 0.55, 0.76])
        sun_dir = sun_dir / np.linalg.norm(sun_dir)
        sun_col = np.array([1.0, 0.93, 0.80]) * lerp(0.45, 0.95, day) * light * sun_k + np.array([0.0, 0.03, 0.10]) * night * sun_k
        if night > 0.5:
            sun_col = np.array([0.30, 0.36, 0.55]) * lerp(1.0, 0.6, day) * sun_k
        manana = bool(cn.OPTS.get("_manana")) and day > 0.5     # amanecer del 25 de diciembre
        if manana:
            sun_dir = np.array([-0.55, 0.3, 0.78])
            sun_dir = sun_dir / np.linalg.norm(sun_dir)
            sun_col = np.array([1.0, 0.8, 0.6]) * 1.02 * light * sun_k
            if mode == "out":
                amb_sky, amb_gr = (0.70, 0.62, 0.68), (0.56, 0.49, 0.48)
        pd = _to_panda(sun_dir)
        fc = tuple(c / 255.0 for c in fogc)
        r = self.root
        r.set_shader_input("sun_dir", PVec3(*pd))
        r.set_shader_input("sun_col", PVec3(*sun_col))
        r.set_shader_input("sky_amb", PVec3(*amb_sky))
        r.set_shader_input("ground_amb", PVec3(*amb_gr))
        r.set_shader_input("fog_col", PVec3(*fc))
        r.set_shader_input("fog_range", (fr[0], fr[1]))
        r.set_shader_input("cam_pos", PVec3(float(cam.pos[0]), float(cam.pos[1]), float(cam.pos[2])))
        r.set_shader_input("emis_k", 1.15 if night > 0.5 or mode != "out" else 1.0)
        shadows_on = cn.OPTS["sombras"]
        if shadows_on != getattr(self, "_shadows_on", True):
            self.sun.set_shadow_caster(shadows_on, 2048, 2048)
            self._shadows_on = shadows_on
        r.set_shader_input("use_shadow", 1.0 if (sun_k > 0.5 and shadows_on) else 0.0)
        # luces que iluminan (las más cercanas a la cámara)
        L = self.lights.get(mode)
        if extra_glows:
            ex = np.array([[g[0][0], g[0][1], g[0][2], g[1] * 3.2,
                            g[2][0] / 255 * 2.2, g[2][1] / 255 * 2.2, g[2][2] / 255 * 2.2] for g in extra_glows], float)
            L = np.vstack([L, ex]) if L is not None and len(L) else ex
        nl = 0
        if cn.OPTS["luces"] and L is not None and len(L):
            strength = lerp(1.0, 0.18, day) if mode == "out" else 0.9
            d2 = (L[:, 0] - cam.pos[0]) ** 2 + (L[:, 2] - cam.pos[2]) ** 2 - L[:, 3] ** 2
            sel = L[np.argsort(d2)[:20]]
            sel = sel[d2[np.argsort(d2)[:20]] < 55 ** 2]
            nl = len(sel)
            buf = np.zeros((20, 4), np.float32)
            buf[:nl] = sel[:, :4]
            memoryview(self.lp).cast("B")[:] = buf.tobytes()
            buf = np.zeros((20, 4), np.float32)
            buf[:nl, :3] = sel[:, 4:7] * strength
            memoryview(self.lc).cast("B")[:] = buf.tobytes()
        r.set_shader_input("lp", self.lp)
        r.set_shader_input("lc", self.lc)
        r.set_shader_input("nl", int(nl))
        self.bulb_halos.set_shader_input("glow_k", float(lerp(0.15, 1.0, glow_k)) if cn.OPTS["luces"] else 0.0)
        for s_ in (self.spr_root, self.stars, self.sunmoon.np, self.sunglow.np):
            s_.set_shader_input("time", t)
            s_.set_shader_input("fog_col", PVec3(*fc))
            s_.set_shader_input("fog_range", (fr[0], fr[1]))
            s_.set_shader_input("glow_k", 1.0)
        self.halos.set_shader_input("glow_k", float(glow_k) * (0.9 if mode != "room" else 1.0))
        self.dyn_glow.np.set_shader_input("glow_k", 1.0)
        # el sol sigue al jugador para que las sombras sean nítidas
        cx, cz = float(cam.pos[0]), float(cam.pos[2])
        self.sun_np.set_pos(cx + pd[0] * 120, pd[1] * 120, cz + pd[2] * 120)
        self.sun_np.look_at(cx, 0, cz)
        # nieve
        if mode == "out":          # en la calle siempre nieva
            self.snow.show()
            self.snow.set_shader_input("cam_pos", PVec3(float(cam.pos[0]), float(cam.pos[1]), float(cam.pos[2])))
            self.snow.set_shader_input("time", t)
            self.snow.set_shader_input("fog_range", (fr[0], fr[1]))
            sc = lerp(0.62, 1.0, day)
            self.snow.set_shader_input("snow_col", PVec3(sc * 0.95, sc * 0.97, sc))
        else:
            self.snow.hide()
        # cielo
        self.sky.set_pos(cx, float(cam.pos[1]), cz)
        self.sky.show() if sky and mode == "out" else self.sky.hide()
        zen = lerpc((6, 10, 32), (52, 110, 200), day)
        hor = lerpc((30, 42, 85), (175, 205, 238), day)
        if manana:
            zen, hor = (84, 124, 204), (252, 196, 164)
        self.sky.set_shader_input("zenith", PVec3(*[c / 255 for c in zen]))
        self.sky.set_shader_input("horizon", PVec3(*[c / 255 for c in hor]))
        self.sky.set_shader_input("fog_col", PVec3(*fc))
        self.sky.set_shader_input("time", t)
        self.sky.set_shader_input("night", night)
        base.set_background_color(*fc, 1)
        show_sky = sky and mode == "out"
        if show_sky:
            self.stars.show()
            self.stars.set_pos(cx, float(cam.pos[1]), cz)
            self.stars.set_alpha_scale(clamp(night * 1.3 - 0.2, 0, 1))
            if night < 0.02:
                self.stars.hide()
            sd = sun_dir * 400 + np.array([cx, cam.pos[1], cz])
            if manana:
                self.sunmoon.set([sd], [30.0], [(255, 226, 168)])
                self.sunglow.set([sd], [150.0], [(170, 100, 50)])
            elif day > 0.5:
                self.sunmoon.set([sd], [22.0], [(255, 246, 215)])
                self.sunglow.set([sd], [90.0], [(120, 100, 60)])
            else:
                self.sunmoon.set([sd], [16.0], [(235, 238, 255)])
                self.sunglow.set([sd], [60.0], [(40, 50, 80)])
            self.sunmoon.np.show()
            self.sunglow.np.show()
        else:
            self.stars.hide()
            self.sunmoon.np.hide()
            self.sunglow.np.hide()


engine = Engine()

# =============================================================================
#  Entrada (teclado y ratón de Ursina convertidos a eventos tipo pygame)
# =============================================================================
_Q = []
KEYMAP = {"escape": pygame.K_ESCAPE, "q": pygame.K_q, "m": pygame.K_m, "e": pygame.K_e, "f": pygame.K_f, "tab": pygame.K_TAB,
          "n": pygame.K_n, "l": pygame.K_l, "space": pygame.K_SPACE, "enter": pygame.K_RETURN, "f11": pygame.K_F11, "f5": pygame.K_F5, "v": pygame.K_v,
          "w": pygame.K_w, "a": pygame.K_a, "s": pygame.K_s, "d": pygame.K_d, "c": pygame.K_c}
HELD = {pygame.K_w: ("w",), pygame.K_s: ("s",), pygame.K_a: ("a",), pygame.K_d: ("d",), pygame.K_UP: ("up arrow",),
        pygame.K_DOWN: ("down arrow",), pygame.K_LEFT: ("left arrow",), pygame.K_RIGHT: ("right arrow",),
        pygame.K_LSHIFT: ("left shift", "shift"), pygame.K_RSHIFT: ("right shift",), pygame.K_SPACE: ("space",),
        pygame.K_c: ("c",), pygame.K_LCTRL: ("left control", "control"), pygame.K_PAGEUP: ("page up",), pygame.K_PAGEDOWN: ("page down",)}


class _Catcher(Entity):
    def input(self, key):
        _Q.append(key)


_catcher = _Catcher()


class _Held:
    def __getitem__(self, k):
        return any(held_keys[n] for n in HELD.get(k, ()))


class _Ev:
    def __init__(self, type_, **kw):
        self.type = type_
        self.__dict__.update(kw)


_test_counter = [0]
_grab = [False]


def events():
    out = []
    if TEST:
        _test_counter[0] += 1
        if _test_counter[0] % 7 == 0:
            out.append(_Ev(pygame.KEYDOWN, key=pygame.K_SPACE, mod=0, unicode=" "))
    while _Q:
        k = _Q.pop(0)
        if k in KEYMAP:
            if k == "f11":
                window.fullscreen = not window.fullscreen
                continue
            out.append(_Ev(pygame.KEYDOWN, key=KEYMAP[k], mod=0, unicode=k))
        elif k in ("left mouse down", "right mouse down"):
            out.append(_Ev(pygame.MOUSEBUTTONDOWN, button=1 if k.startswith("left") else 3, pos=mouse_hud()))
    if _grab[0] and not TEST:
        v = mouse.velocity
        if v[0] or v[1]:
            out.append(_Ev(pygame.MOUSEMOTION, rel=(v[0] * 900, -v[1] * 900), pos=(0, 0)))
    return out


GPU = True


def mouse_hud():
    """Posición del ratón en las coordenadas del HUD (W x H)."""
    try:
        mx, my = mouse.x, mouse.y
    except Exception:
        return (-1, -1)
    k = _hud_fit()
    return (int((mx / (W / H * k) + 0.5) * W), int((0.5 - my / k) * H))


def _hud_fit():
    """Escala del HUD para que quepa entero en la ventana (nunca se corta por los lados)."""
    try:
        return min(1.0, base.get_aspect_ratio() / (W / H))
    except Exception:
        return 1.0


def is_fullscreen():
    return bool(window.fullscreen)


def toggle_fullscreen():
    if not TEST:
        window.fullscreen = not window.fullscreen


def set_grab(on):
    _grab[0] = on
    if TEST:
        return
    mouse.locked = on
    mouse.visible = False          # el puntero es un copo de nieve dibujado en el HUD


def tick():
    if TEST:
        return 1 / 60
    return min(max(globalClock_dt(), 1e-4), 1 / 20)


def globalClock_dt():
    from panda3d.core import ClockObject
    return ClockObject.get_global_clock().get_dt()


# =============================================================================
#  HUD: se dibuja con pygame (mismas pantallas que el juego) y se pinta encima
# =============================================================================
screen = pygame.Surface((W, H), pygame.SRCALPHA)
_hud_tex = PTexture("hud")
_hud_tex.setup_2d_texture(W, H, PTexture.T_unsigned_byte, PTexture.F_rgba8)
_hud_tex.set_minfilter(PTexture.FT_linear)
_hud_tex.set_magfilter(PTexture.FT_linear)
_hud = Entity(parent=camera.ui, model="quad", texture=UTexture(_hud_tex), scale=(W / H, 1), z=-1)
_hud.set_transparency(TransparencyAttrib.M_alpha)
_hud.set_shader(SH_UI, 100)
_shots = {"n": 0, "dir": None}
# viñeta (bordes oscuros) en la tarjeta gráfica: se sube una vez y no cuesta nada cada fotograma
_vig_tex = PTexture("vineta")
_vig_tex.setup_2d_texture(256, 160, PTexture.T_unsigned_byte, PTexture.F_rgba8)
_yy, _xx = np.mgrid[0:160, 0:256]
_dv = np.sqrt(((_xx - 127.5) / 127.5) ** 2 + ((_yy - 79.5) / 79.5) ** 2)
_va = np.zeros((160, 256, 4), np.uint8)
_va[..., 3] = (np.clip((_dv - 0.62) / 0.75, 0, 1) ** 1.7 * 150).astype(np.uint8)
_vig_tex.set_ram_image(_va.tobytes())
_vig_tex.set_minfilter(PTexture.FT_linear)
_vig_tex.set_magfilter(PTexture.FT_linear)
_vig = Entity(parent=camera.ui, model="quad", texture=UTexture(_vig_tex), scale=(1.78, 1), z=-0.5)
_vig.set_transparency(TransparencyAttrib.M_alpha)
_vig.set_shader(SH_UI, 100)
_vig_on = [False]


def vignette_on():
    _vig_on[0] = True


_hud_tex.set_ram_image(bytes(W * H * 4))
_hud.scale_y = -1                 # pygame guarda las filas de arriba abajo: se da la vuelta al cuadro
_hud.set_two_sided(True)
# HUD y viñeta van en la capa 2D normal de Panda (aspect2d, el doble de grande que camera.ui):
# en Mac (OpenGL core) lo que se dibuja en la capa ui de Ursina borra el mundo 3D de debajo
_ui2d = base.aspect2d.attach_new_node("hud2d")
_ui2d.set_scale(2)
for _n, _b in ((_vig, 0), (_hud, 10)):
    _n.reparent_to(_ui2d)
    _n.set_bin("fixed", _b)
    _n.set_depth_test(False)
    _n.set_depth_write(False)


_perf = {"on": "--perf" in sys.argv, "t": 0.0, "lg": 0.0, "rd": 0.0, "n": 0}


_snow_cur = None


def present():
    global _snow_cur
    if not _grab[0] and not TEST:
        if _snow_cur is None:
            _snow_cur = cn.snow_cursor_surface(8)
        mx_, my_ = mouse_hud()
        screen.blit(_snow_cur, (mx_ - _snow_cur.get_width() // 2, my_ - _snow_cur.get_height() // 2))
    if _perf["on"]:
        import time as _tm
        _t0 = _tm.perf_counter()
        if _perf["t"]:
            _perf["lg"] += _t0 - _perf["t"]
    # la superficie de pygame ya está en orden BGRA, el mismo que usa Panda: copia directa
    memoryview(_hud_tex.modify_ram_image())[:] = memoryview(screen.get_view("0")).cast("B")
    _vig.scale_x = max(1.0, base.get_aspect_ratio())
    k_ = _hud_fit()
    _hud.scale = (W / H * k_, -k_)
    _vig.enabled = _vig_on[0]
    _vig_on[0] = False
    base.taskMgr.step()
    if _perf["on"]:
        _t1 = _tm.perf_counter()
        _perf["rd"] += _t1 - _t0
        _perf["t"] = _t1
        _perf["n"] += 1
        if _perf["n"] % 120 == 0:
            print(f"[perf] juego {_perf['lg'] / 0.12:5.1f} ms  dibujo {_perf['rd'] / 0.12:5.1f} ms", flush=True)
            _perf["lg"] = _perf["rd"] = 0.0
    if TEST and _shots["dir"]:
        _shots["n"] += 1
        if _shots["n"] % 25 == 12:
            base.win.save_screenshot(Filename.from_os_specific(os.path.join(_shots["dir"], f"u{_shots['n']:05d}.png")))


# =============================================================================
#  La carta y el bucle del juego (los mismos del juego original, adaptados)
# =============================================================================
def _adapt(src, reps):
    for old, new in reps:
        if old == "@@ESCENA@@":      # trozo que dibujaba la escena con el procesador
            i = src.index("        if cur_room is not None:\n            mesh = Mesh.cat")
            j = src.index("        env = \"in\" if inside else")
            src = src[:i] + new + src[j:]
            continue
        if src.count(old) < 1:
            raise SystemExit(f"no encuentro en el código original: {old[:70]!r}")
        src = src.replace(old, new)
    return src


_letter_src = _adapt(inspect.getsource(cn.letter_scene), [
    ("    dim = pygame.transform.smoothscale(pygame.transform.smoothscale(bg, (W // 12, H // 12)), (W, H))\n", ""),
    ("    dim.blit(ov, (0, 0))\n", ""),
    ("        screen.blit(dim, (0, 0))\n", "        screen.fill((12, 6, 24, 205))\n"),
    ("        pygame.display.flip()\n", "        present()\n"),
])
exec(compile(_letter_src, "carta_ursina", "exec"), globals())

_game_src = _adapt(inspect.getsource(cn.game), [
    ("    world = World()\n", "    world = World()\n    engine.setup(world)\n"),
    ("        dt = tick()\n", "        dt = tick()\n        screen.fill((0, 0, 0, 0))\n"),
    ("keys = pygame.key.get_pressed()", "keys = _Held()"),
    ("            pygame.display.set_caption(f\"La Casita de Santa - ¡Feliz Navidad!   ({clock.get_fps():.0f} fps)\")\n", "            pass\n"),
    ("pygame.display.flip()", "present()"),
    ("            screen.blit(vignette, (0, 0), special_flags=pygame.BLEND_MULT)\n", "            vignette_on()\n"),
    # las luces fijas ya están en la tarjeta gráfica
    ("            ns_ = int(NSNOW * Q[\"snow\"])\n            sp_P += [world.out_spr.P, snow[:ns_]]\n"
     "            sp_R += [world.out_spr.R, np.full(ns_, 0.045)]\n"
     "            sp_C += [world.out_spr.colors(t), np.tile([240.0, 245, 255], (ns_, 1))]\n",
     "            pass\n"),
    ("            sp_P.append(world.in_spr.P)\n            sp_R.append(world.in_spr.R)\n            sp_C.append(world.in_spr.colors(t))\n", "            pass\n"),
    ("            sp_P.append(world.room_spr.P)\n            sp_R.append(world.room_spr.R)\n            sp_C.append(world.room_spr.colors(t))\n", "            pass\n"),
    # en vez de dibujar con el procesador, el motor pinta la escena
    ("@@ESCENA@@", """        xg = []
        if inside:
            f_ = 0.85 + 0.15 * math.sin(t * 11)
            xg.append(((0, 1.0, -4.6), 2.6 * f_, (230, 120, 30)))
        elif outdoor:
            xg.append((tuple(train.lamp_pos()), 2.0, tuple(int(c * glow_k * 1.6) for c in (130, 110, 60))))
            for p_ in fireworks["parts"][::5]:
                xg.append((tuple(p_[:3]), 2.2, tuple(int(c * 0.5 * clamp(p_[6], 0, 1)) for c in p_[7])))
        if outdoor and nose_pos is not None:
            xg.append((tuple(nose_pos), 1.1, (int(170 * (0.55 + 0.45 * glow_k)), 25, 18)))
        engine.frame(dyn, spr, "room" if cur_room is not None else ("in" if inside else "out"), fog_now, light_now, day, glow_k, t, cam, xg)
"""),
    ("                letter_scene(audio, screen.copy())\n", "                letter_scene(audio, None)\n"),
])
if TEST:
    _game_src = _game_src.replace("if frames > 9000:", "if frames > 12000:")
exec(compile(_game_src, "juego_ursina", "exec"), globals())


def main():
    if TEST and sys.argv[-1].startswith("--shots="):
        _shots["dir"] = sys.argv[-1].split("=", 1)[1]
    audio = Audio()
    audio.start_music()
    try:
        game(audio)
    except QuitGame:
        pass
    pygame.quit()
    application.quit() if hasattr(application, "quit") else None
    os._exit(0)


if __name__ == "__main__":
    main()
