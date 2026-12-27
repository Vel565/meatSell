"""Нарезка и деликатесы каталога: казы, сёмга, язык, грудка, ветчина, сервелат, холодец."""
import math
import bpy
import numpy as np
from kit import TAU, cells, fbm, grid_faces, lin, mesh, mix, ramp, step
from meats import PRODUCTS, flesh, group, loaf, oval, plate, rim, sausage, settle, slab, tie_end, with_fat


def warp(ob, f):
    """Изогнуть готовую сетку: f получает точки (n, 3) и возвращает новые"""
    co = np.empty(len(ob.data.vertices) * 3, dtype=np.float32)
    ob.data.vertices.foreach_get('co', co)
    ob.data.vertices.foreach_set('co', np.asarray(f(co.reshape(-1, 3).copy()), dtype=np.float32).ravel())
    ob.data.update()
    return ob


# ---------- Казы ----------
KAZY = [(0, '#2e0d08'), (0.3, '#57190e'), (0.55, '#7f2c17'), (0.8, '#a34a24'), (1, '#c9793d')]


def kazy_section(y, z, R, seed=0):
    """Крупные куски тёмной конины и желтоватый жир между ними"""
    q, c, par, h, grain = flesh(y, z, seed, [(0, '#4a1414'), (0.45, '#83302a'), (1, '#b55f4e')], 1.3, 2.2)
    k = np.stack([y + (fbm(q, 7, 3, seed + 1) - 0.5) * 0.16, z + (fbm(q, 7, 3, seed + 2) - 0.5) * 0.16], -1)
    _, edge, ident = cells(k * 7.0, seed + 3)
    c = c * (0.82 + 0.4 * ident)[..., None]
    fat = np.maximum(step(0.76, 0.78, ident), (1 - step(0.03, 0.10, edge + (fbm(q, 20, 2, seed) - 0.5) * 0.06)) * 0.75)
    rr = np.hypot(y, z) / np.maximum(R, 1e-6)
    fat = fat * (1 - step(0.92, 0.96, rr))
    c, par, h = with_fat(c, par, h * 0.5, fat, q, seed)
    c = mix(c, lin('#e3a746'), fat * 0.5)
    par[..., 2] += 0.2
    return rim(c, q, rr, '#5e1a12', '#2e0d08', 0.032, 0.86), par, h


def kazy():
    a = np.radians(np.linspace(-205, 25, 140))
    arc = np.stack([-0.32 + 0.98 * np.cos(a), 1.02 - 0.74 * np.sin(a), np.full_like(a, 0.27)], -1)
    _, P, path = sausage('ring', arc, 0.27, 7, stops=KAZY, wrinkle=0.8)
    tie_end(path, P, 13)
    tie_end(path, P, -14)
    t = np.linspace(0, 1, 60)[:, None]
    stick = np.array([-1.05, 0.10, 0.29]) * (1 - t) + np.array([0.42, -0.50, 0.29]) * t + np.array([0, 0.09, 0]) * np.sin(np.pi * t)
    _, P2, path2 = sausage('stick', stick, 0.29, 19, cut=kazy_section, stops=KAZY, wrinkle=0.8)
    tie_end(path2, P2, 13)
    for i in range(5):
        s = slab(f'slice{i}', 0.30, kazy_section, seed=20 + i, thick=0.07, m=420, front=170, stops=KAZY)
        settle(group(f'slice{i}', [s], loc=(0.80 + i * 0.25, -0.64 + i * 0.02, 0.2), rot=(0, math.radians(-66 + i * 2), math.radians(-48 + i * 6))), i * 0.008)


# ---------- Сёмга ----------
SALMON = [(0, '#c8441a'), (0.45, '#ec7232'), (1, '#fba468')]


def salmon_lines(u, q, seed, wide=0.11):
    """Белые прослойки: u — номер слоя"""
    d = np.abs(u - np.round(u)) + (fbm(q, 14, 2, seed + 4) - 0.5) * 0.07
    w = wide * (0.55 + 0.9 * fbm(q, 3, 2, seed + 6))
    return 1 - step(w * 0.35, w * 1.2, d)


def salmon_color(u, q, seed):
    fib = fbm(np.stack([u * 5, q[..., 0] * 16, q[..., 1] * 16], -1), 1, 3, seed + 2)
    c = ramp(0.5 + (fib - 0.5) * 0.6 + (fbm(q, 3, 3, seed + 8) - 0.5) * 0.9, SALMON)
    line = salmon_lines(u, q, seed)
    damp = step(0.35, 0.6, fbm(q, 5, 3, seed + 17))
    par = np.stack([0.34 - 0.1 * damp, np.full_like(u, 0.7), 0.4 + 0.5 * damp], -1)
    return mix(c, lin('#fde0bd'), line * 0.82), par, line, fib


def salmon_section(y, z, R, seed=0):
    """Тонкий ломтик наискосок: вытянутые дуги"""
    q = np.stack([y, z, np.full_like(y, seed * 3.1)], -1)
    w = (fbm(q, 2.4, 3, seed) - 0.5) * 0.2
    u = np.hypot(y * 0.45 + w, z + 0.62) * 9.0
    c, par, line, fib = salmon_color(u, q, seed)
    # Тёмная полоска у бывшей кожи
    brown = step(0.12, 0.03, (z + 0.30 + w * 0.3)) * step(0.5, 0.2, np.abs(y))
    c = mix(c, lin('#a5603c'), brown * 0.55)
    return c, par, 0.004 * (fib - 0.5) + 0.003 * line


def salmon_side(X, P, L, pinch):
    """Филе: сверху мясо «ёлочкой», снизу и по бокам серебристая кожа"""
    y, z = P[..., 1], P[..., 2]
    q = P * 1.0
    w = (fbm(q, 2.2, 3, 3) - 0.5) * 0.10
    u = (X + 0.55 * np.abs(y - 0.05) + w) * 7.2
    c, par, line, fib = salmon_color(u, q, 4)
    # Продольная бороздка посередине
    mid = np.exp(-((y - 0.05 + w * 0.3) / 0.018) ** 2)
    c = mix(c, lin('#c4552a'), mid * 0.6)
    glaze = fbm(P, 4, 3, 9)
    c = mix(c, lin('#a8431a'), step(0.52, 0.75, glaze) * 0.35)
    skin = step(0.035, -0.015, z + (fbm(P, 8, 2, 5) - 0.5) * 0.05)
    sc, _, sid = cells(np.stack([X * 26, y * 26 + z * 30], -1), 2)
    silver = ramp(0.35 + 0.5 * sid - 0.4 * sc + step(-0.05, -0.2, z) * 0.2, [(0, '#2d3336'), (0.5, '#7f8a8c'), (1, '#d5d9d4')])
    c = mix(c, silver, skin)
    par = par * (1 - skin[..., None]) + np.array([0.3, 0.05, 0.5]) * skin[..., None]
    return c, par


def salmon_cut(y, z, R, seed=0):
    """Торец филе"""
    q = np.stack([y, z, np.full_like(y, 1.7)], -1)
    w = (fbm(q, 3, 3, 2) - 0.5) * 0.14
    u = (np.abs(y - 0.05) * 0.75 + (z + 0.25) * 1.0 + w) * 8.5
    c, par, line, fib = salmon_color(u, q, 5)
    rr = np.hypot(y, z) / np.maximum(R, 1e-6)
    low = step(0.02, -0.06, z)
    c = mix(c, lin('#9a5a3a'), step(0.78, 0.92, rr) * low * 0.7)
    c = mix(c, lin('#596164'), step(0.955, 0.985, rr) * low)
    return c, par, 0.004 * (fib - 0.5)


def semga():
    def outline(t):
        """Плоское снизу, выпуклое сверху"""
        r = oval(0.66, 0.20, 3.0)(t)
        return r
    prof = lambda u: 0.72 + 0.28 * step(0.0, 0.55, u)
    ob, P, x = loaf('side', 2.35, 1.0, salmon_cut, seed=5, shape=outline, back=0.30, rough=0.32, m=1400, n=900, skin=salmon_side, profile=prof, front=200)
    settle(group('side', [ob], loc=(-1.22, 0.98, 0.2), rot=(0, 0, math.radians(-16))), 0)
    for i in range(6):
        s = slab(f'slice{i}', 0.50, salmon_section, seed=3 + i * 0.7, thick=0.026, bend=0.16, shape=oval(1.35, 0.62, 2.3), stops=[(0, '#c8602c'), (1, '#f0a066')], m=700)
        warp(s, lambda v, k=i: np.stack([v[:, 0] + 0.03 * np.sin(v[:, 1] * 7 + k * 1.7), v[:, 1], v[:, 2]], -1))
        settle(group(f'slice{i}', [s], loc=(-0.42 + i * 0.31, -0.52 - 0.03 * i, 0.2), rot=(0, math.radians(-77 + i * 2), math.radians(-72 + i * 7))), i * 0.012)


# ---------- Язык ----------
TONGUE = [(0, '#5a2415'), (0.3, '#8d4526'), (0.6, '#b56c42'), (1, '#dba274')]


def tongue_section(y, z, R, seed=0):
    """Нежное ровное мясо, к середине светлее и с прожилками"""
    q, c, par, h, grain = flesh(y, z, seed, [(0, '#97544a'), (0.45, '#c08375'), (1, '#e3b5a2')], 1.7, 1.4)
    rr = np.hypot(y, z) / np.maximum(R, 1e-6)
    rays = fbm(np.stack([np.arctan2(z, y) * 9, rr * 3, rr * 0 + seed], -1), 1, 3, seed)
    core = step(0.62, 0.15, rr)
    m = (1 - step(0.008, 0.04, np.abs(fbm(q, 5, 3, seed + 20) - 0.5))) * core * 0.6 + step(0.56, 0.7, rays) * step(0.35, 0.6, rr) * 0.22
    c, par, h = with_fat(c, par, h * 0.35, np.clip(m, 0, 1), q, seed)
    par[..., 2] += 0.12
    return rim(c, q, rr, '#a8503c', '#7a3a20', 0.04, 0.78), par, h


def papillae(X, P):
    """Сосочки сверху: мелкие бугорки, у корня крупнее"""
    d, _, ident = cells(np.stack([X * 30, P[..., 1] * 30], -1), 6)
    return (1 - step(0.1, 0.5, d)) * (0.5 + ident) * 0.011 * step(-0.1, 0.15, P[..., 2])


def yazyk():
    tip = lambda u: 0.40 + 0.60 * step(0.0, 0.85, u)
    ob, P, x = loaf('tongue', 2.15, 0.52, tongue_section, seed=8, shape=oval(1.22, 0.78, 2.3), stops=TONGUE, back=0.5, rough=0.42, profile=tip, shift=0.04, bump=papillae)
    warp(ob, lambda v: np.stack([v[:, 0], v[:, 1] + 0.22 * np.clip(1 - v[:, 0] / 1.6, 0, None) ** 2, v[:, 2] + 0.26 * np.clip(1 - v[:, 0] / 1.4, 0, None) ** 2], -1))
    settle(group('tongue', [ob], loc=(-1.0, 0.95, 0.5), rot=(0, 0, math.radians(-50))))
    for i in range(5):
        s = slab(f'slice{i}', 0.50 - i * 0.012, tongue_section, seed=8 + i * 0.03, thick=0.10, bend=0.03, shape=oval(1.22, 0.78, 2.3), stops=TONGUE)
        settle(group(f'slice{i}', [s], loc=(0.62 + i * 0.27, -0.52 - i * 0.09, 0.3), rot=(0, math.radians(-64 + i * 3), math.radians(-62 + i * 6))), i * 0.012)


# ---------- Куриная грудка ----------
ROAST = [(0, '#8a3f0f'), (0.25, '#bd6a1e'), (0.5, '#dc9738'), (0.75, '#edb85f'), (1, '#f7d695')]


def breast_section(y, z, R, seed=0):
    """Белое мясо: длинные волокна, сок, золотистый край"""
    q, c, par, h, grain = flesh(y, z, seed, [(0, '#dcae86'), (0.45, '#f1d6b6'), (1, '#fdf1e0')], 0.75, 1.0)
    w = fbm(q, 3, 3, seed + 5) - 0.5
    fib = fbm(np.stack([(y + 0.6 * z + w * 0.3) * 24, (z - 0.4 * y) * 4, y * 0 + seed], -1), 1, 3, seed + 3)
    c = mix(c, lin('#c9976b'), step(0.56, 0.74, fib) * 0.35)
    split = np.exp(-((z + 0.10 + 0.25 * y + w * 0.35) / 0.010) ** 2) * step(-0.25, 0.1, y)
    c = mix(c, lin('#b98557'), split * 0.7)
    rr = np.hypot(y, z) / np.maximum(R, 1e-6)
    c = mix(c, lin('#e5a067'), step(0.80, 0.97, rr) * 0.55)
    return mix(c, lin('#a5571a'), step(0.955, 0.985, rr + w * 0.03)), par, h * 0.8 - 0.006 * split


def breast_profile(u):
    k = [0, .12, .3, .55, .8, 1]
    v = [.42, .62, .86, 1.0, 1.0, .96]
    return np.interp(u, k, v)


def egg(a, b):
    """Овал, у которого один край толще"""
    base = oval(a, b, 2.1)
    return lambda t: base(t) * (1 + 0.10 * np.cos(t) + 0.06 * np.sin(2 * t))


def kurinaya_grudka():
    form = egg(1.28, 0.70)
    ob, P, x = loaf('breast', 1.75, 0.52, breast_section, seed=12, shape=form, stops=ROAST, shift=0.02, back=0.55, rough=0.75, profile=breast_profile)
    warp(ob, lambda v: np.stack([v[:, 0], v[:, 1] + 0.12 * np.clip(1 - v[:, 0] / 1.2, 0, None) ** 2, v[:, 2]], -1))
    settle(group('breast', [ob], loc=(-0.85, 0.80, 0.4), rot=(0, 0, math.radians(-48))))
    # Вторая грудка целиком, позади
    ob2, _, _ = loaf('whole', 1.75, 0.50, breast_section, seed=17, shape=form, stops=ROAST, back=0.5, rough=0.75, front=20,
                     profile=lambda u: breast_profile(u) * np.sqrt(np.clip(1 - np.clip((u - 0.72) / 0.28, 0, 1) ** 2.2, 0, 1)))
    settle(group('whole', [ob2], loc=(0.05, 1.45, 0.4), rot=(0, 0, math.radians(-14))))
    for i in range(5):
        s = slab(f'slice{i}', 0.51, breast_section, seed=12 + i * 0.03, thick=0.10, bend=0.03, shape=form, stops=ROAST)
        settle(group(f'slice{i}', [s], loc=(0.55 + i * 0.28, -0.50 - i * 0.08, 0.3), rot=(0, math.radians(-62 + i * 3), math.radians(-60 + i * 6))), i * 0.012)


# ---------- Ветчина куриная ----------
HAM = [(0, '#a9562c'), (0.3, '#cc8148'), (0.6, '#e3a56c'), (1, '#f3cb9c')]


def ham_section(y, z, R, seed=0):
    """Ровный розовый срез: прессованные кусочки, редкие поры"""
    q, c, par, h, grain = flesh(y, z, seed, [(0, '#dc9a88'), (0.45, '#efbba9'), (1, '#fadbcb')], 1.0, 1.2)
    k = np.stack([y + (fbm(q, 6, 2, seed + 1) - 0.5) * 0.16, z + (fbm(q, 6, 2, seed + 2) - 0.5) * 0.16], -1)
    _, edge, ident = cells(k * 5.2, seed + 3)
    c = c * (0.94 + 0.12 * ident)[..., None]
    c = mix(c, lin('#fbe6d6'), (1 - step(0.01, 0.07, edge)) * 0.45)
    d, _, pid = cells(np.stack([y, z], -1) * 17, seed + 8)
    pore = (1 - step(0.10, 0.17, d)) * step(0.80, 0.84, pid)
    c = mix(c, lin('#b26a58'), pore * 0.6)
    par[..., 2] += 0.2
    rr = np.hypot(y, z) / np.maximum(R, 1e-6)
    return rim(c, q, rr, '#e08a6c', '#a9562c', 0.028, 0.9), par, h * 0.3 - pore * 0.008


def vetchina():
    plate('ham', 2.05, 0.57, ham_section, 41, slices=5, thick=0.055, step_x=0.215, start=0.58, shape=oval(1.06, 0.94, 3.0), stops=HAM, back=0.26, rough=0.22, net=(0.17, 16), tie=0.05)


# ---------- Сервелат ----------
SERV = [(0, '#3f120b'), (0.3, '#6b2114'), (0.55, '#92351f'), (0.8, '#b3522f'), (1, '#cf7d4a')]


def servelat_section(y, z, R, seed=0):
    """Плотный фарш с мелким частым шпиком"""
    q, c, par, h, grain = flesh(y, z, seed, [(0, '#96382c'), (0.45, '#bd5a48'), (1, '#d98672')], 2.0, 1)
    k = np.stack([y + (fbm(q, 14, 2, seed + 1) - 0.5) * 0.05, z + (fbm(q, 14, 2, seed + 2) - 0.5) * 0.05], -1)
    fat = np.zeros_like(y)
    for sc, off in ((21, 0), (31, 5)):
        d, _, ident = cells(k * sc, seed + off)
        fat = np.maximum(fat, (1 - step(0.24, 0.32, d / (0.5 + 0.7 * ident))) * step(0.52, 0.56, ident))
    rr = np.hypot(y, z) / np.maximum(R, 1e-6)
    fat = fat * (1 - step(0.94, 0.97, rr))
    c, par, h = with_fat(c, par, h * 0.4, fat * 0.92, q, seed)
    return rim(c, q, rr, '#8c2a1c', '#3f120b', 0.022, 0.9), par, h


def servelat():
    t = np.linspace(0, 1, 60)[:, None]
    whole = np.array([-1.15, 1.35, 0.34]) * (1 - t) + np.array([1.05, 0.98, 0.34]) * t
    _, P, path = sausage('whole', whole, 0.34, 51, stops=SERV, wrinkle=0.55)
    tie_end(path, P, 14)
    tie_end(path, P, -15)
    stick = np.array([-1.1, 0.52, 0.36]) * (1 - t) + np.array([0.42, -0.28, 0.36]) * t
    _, P2, path2 = sausage('stick', stick, 0.36, 57, cut=servelat_section, stops=SERV, wrinkle=0.55)
    tie_end(path2, P2, 14)
    for i in range(6):
        s = slab(f'slice{i}', 0.36, servelat_section, seed=58 + i, thick=0.042, m=480, front=200, stops=SERV)
        settle(group(f'slice{i}', [s], loc=(0.60 + i * 0.24, -0.62 + i * 0.0, 0.2), rot=(0, math.radians(-68 + i * 2), math.radians(-52 + i * 6))), i * 0.008)


# ---------- Холодец ----------
def jelly():
    """Прозрачное желе: янтарный бульон, тень от него светлая"""
    mat = bpy.data.materials.new('jelly')
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    new = nt.nodes.new
    out, glass, clear, pick, path, vol, haze, both = (new(f'ShaderNode{n}') for n in ('OutputMaterial', 'BsdfPrincipled', 'BsdfTransparent', 'MixShader', 'LightPath', 'VolumeAbsorption', 'VolumeScatter', 'AddShader'))
    glass.inputs['Base Color'].default_value = (1, 0.95, 0.86, 1)
    glass.inputs['Roughness'].default_value = 0.13
    glass.inputs['IOR'].default_value = 1.34
    glass.inputs['Transmission Weight'].default_value = 1
    clear.inputs['Color'].default_value = (0.93, 0.80, 0.58, 1)
    vol.inputs['Color'].default_value = (*lin('#f0b45a'), 1)
    vol.inputs['Density'].default_value = 1.25
    haze.inputs['Color'].default_value = (*lin('#fbd9a0'), 1)
    haze.inputs['Density'].default_value = 1.5
    haze.inputs['Anisotropy'].default_value = 0.55
    nt.links.new(path.outputs['Is Shadow Ray'], pick.inputs[0])
    nt.links.new(glass.outputs[0], pick.inputs[1])
    nt.links.new(clear.outputs[0], pick.inputs[2])
    nt.links.new(pick.outputs[0], out.inputs['Surface'])
    nt.links.new(vol.outputs[0], both.inputs[0])
    nt.links.new(haze.outputs[0], both.inputs[1])
    nt.links.new(both.outputs[0], out.inputs['Volume'])
    return mat


def outward(V, F):
    """Стеклу важно, куда смотрят грани"""
    a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    return F if np.sum(a * np.cross(b, c)) > 0 else F[:, ::-1]


def ball(n, m):
    u = np.linspace(0, np.pi, n)[:, None]
    v = np.linspace(0, TAU, m, endpoint=False)[None]
    return np.stack([np.sin(u) * np.cos(v), np.sin(u) * np.sin(v), np.cos(u) * np.ones_like(v)], -1)


def aspic(name, size, count, mat, seed=0):
    """Брусок желе с кусочками мяса; у срезов кусочки обрезаны вровень"""
    half = np.array(size) / 2
    D = ball(260, 420)
    r = np.sum(np.abs(D / half) ** 16, -1) ** (-1 / 16)
    P = D * r[..., None]
    P = P * (1 + 0.02 * (fbm(P, 2.2, 2, seed) - 0.5)[..., None])
    V = P.reshape(-1, 3)
    obs = [mesh(name, V, outward(V, grid_faces(260, 420)), (1, 1, 1), (0.05, 0, 0), jelly() if mat is None else mat)]
    rnd = np.random.default_rng(seed)
    for i in range(count):
        S = ball(46, 64)
        dims = np.array([rnd.uniform(0.11, 0.25), rnd.uniform(0.045, 0.10), rnd.uniform(0.03, 0.06)])
        long = S[..., 0]
        fib = fbm(np.stack([S[..., 1] * 9, S[..., 2] * 9, long * 1.2 + i * 3.7], -1), 1, 3, seed + i)
        lump = fbm(S + i * 5.1, 1.6, 3, seed + 2)
        B = S * dims * (0.72 + 0.35 * lump + 0.34 * fib)[..., None]
        a, b = rnd.uniform(0, TAU), rnd.uniform(-0.5, 0.5)
        ca, sa, cb, sb = math.cos(a), math.sin(a), math.cos(b), math.sin(b)
        B = B @ (np.array([[ca, -sa, 0], [sa, ca, 0], [0, 0, 1]]) @ np.array([[cb, 0, sb], [0, 1, 0], [-sb, 0, cb]])).T
        at = np.array([rnd.uniform(-1, 1), rnd.uniform(-1, 1), -1 + 1.75 * rnd.random() ** 1.25]) * (half - 0.06)
        lim = half - rnd.uniform(0.006, 0.03, 3)
        B = np.clip(B + at, -lim, lim)
        c = ramp(0.5 + (fib - 0.5) * 1.3 + (lump - 0.5) * 0.7 + rnd.uniform(-0.15, 0.15), [(0, '#6b4236'), (0.45, '#a3735f'), (1, '#dcbba4')])
        par = np.broadcast_to(np.array([0.45, 0.4, 0.2]), B.shape)
        obs.append(mesh(f'{name}-meat{i}', B, grid_faces(46, 64), c.reshape(-1, 3), par.reshape(-1, 3)))
    return obs


def holodec():
    sc = bpy.context.scene
    for k in ('max_bounces', 'transmission_bounces', 'transparent_max_bounces'):
        setattr(sc.cycles, k, 20)
    mat = jelly()
    settle(group('block', aspic('block', (1.55, 1.25, 0.72), 150, mat, 4), loc=(-0.42, 0.80, 0.4), rot=(0, 0, math.radians(-38))), 0.004)
    for i in range(2):
        settle(group(f'slice{i}', aspic(f'slice{i}', (0.22, 1.2, 0.72), 62, mat, 21 + i * 7), loc=(0.72 + i * 0.42, -0.42 - i * 0.16, 0.3), rot=(0, math.radians(-60 + i * 4), math.radians(-46 + i * 6))), 0.004 + i * 0.012)


PRODUCTS.update({'holodec': holodec, 'kazy': kazy, 'semga': semga, 'yazyk': yazyk, 'kurinaya-grudka': kurinaya_grudka, 'vetchina': vetchina, 'servelat': servelat})
