"""Продукция: форма, корочка и срез. Ось куска — X, срез смотрит в +X."""
import math
import bpy
import numpy as np
from kit import (frames, resample, spline, TAU, SCENE, area, camera, cells, fbm, food, grid_faces, lin, mesh, mix, noise, normals, plain, ramp, reset, ridge, rope, step)


def group(name, obs, loc=(0, 0, 0), rot=(0, 0, 0)):
    e = bpy.data.objects.new(name, None)
    bpy.data.scenes[SCENE].collection.objects.link(e)
    for o in obs:
        o.parent = e
    e.location = loc
    e.rotation_euler = rot
    return e


def settle(e, gap=0.0):
    """Опустить группу на стол: нижняя точка на высоте gap"""
    bpy.context.view_layer.update()
    low = 9.0
    for o in e.children:
        if o.type == 'MESH':
            co = np.empty(len(o.data.vertices) * 3, dtype=np.float32)
            o.data.vertices.foreach_get('co', co)
            mw = np.array(o.matrix_world)
            low = min(low, float((co.reshape(-1, 3) @ mw[2, :3] + mw[2, 3]).min()))
    e.location.z += gap - low
    return e


# ---------- Корочка ----------
SMOKED = [(0.0, '#3d1206'), (0.25, '#7a2b0c'), (0.5, '#ad4f14'), (0.75, '#d07d22'), (1.0, '#e8ab4a')]


def crust(P, seed=0, stops=SMOKED, shift=0.0):
    """Цвет и свойства копчёной корочки: пятна дыма, подтёки жира, тёмные складки"""
    big = fbm(P, 2.2, 4, seed)
    fine = fbm(P, 14, 4, seed + 3)
    speck = fbm(P, 46, 2, seed + 5)
    t = 0.5 + (big - 0.5) * 1.7 + (fine - 0.5) * 0.9 + shift
    c = ramp(t, stops)
    c = mix(c, lin('#2a0d05'), step(0.62, 0.8, speck) * 0.45)
    wet = step(0.35, 0.65, fbm(P, 5, 3, seed + 8))
    par = np.stack([0.5 - 0.2 * wet, np.full_like(t, 0.22), 0.12 + 0.6 * wet], -1)
    return c, par


# ---------- Срез рулета ----------
def roll_section(y, z, R, seed=0, meat=None, fat=None, turns=2.6):
    """Спираль мяса и сала. y, z — точки среза, R — радиус края. Возвращает цвет, свойства, рельеф"""
    meat = meat or [(0, '#a3442f'), (0.45, '#cf7a5e'), (1, '#eeb394')]
    fat = fat or [(0, '#e6b883'), (0.5, '#f3d5a8'), (1, '#fbe8c8')]
    q = np.stack([y, z, np.full_like(y, seed * 3.1)], -1)
    wy = y + (fbm(q, 2.6, 3, seed) - 0.5) * 0.26
    wz = z + (fbm(q, 2.6, 3, seed + 9) - 0.5) * 0.26
    r = np.hypot(wy, wz) / np.maximum(R, 1e-6)
    a = np.arctan2(wz, wy)
    ph = r * turns - a / TAU
    f = ph - np.floor(ph)
    d = np.minimum(f, 1 - f)
    width = 0.025 + 0.17 * step(0.35, 0.78, fbm(q, 3.2, 3, seed + 21))
    band = 1 - step(width * 0.55, width * 1.3, d + (fbm(q, 18, 3, seed + 4) - 0.5) * 0.12)
    # Волокна: вытянуты вдоль слоя
    fib = fbm(np.stack([r * 34, a * 7, np.floor(ph) * 5.0], -1), 1, 3, seed + 2)
    _, edge, ident = cells(np.stack([wy + (fbm(q, 16, 2, seed + 30) - 0.5) * 0.08, wz + (fbm(q, 16, 2, seed + 31) - 0.5) * 0.08], -1) * 13, seed)
    grain = 1 - step(0.0, 0.14, edge)
    pores = fbm(q, 70, 2, seed + 14)
    tone = 0.5 + (fib - 0.5) * 0.6 + (ident - 0.5) * 0.3 + (fbm(q, 4, 3, seed + 6) - 0.5) * 0.9 + (pores - 0.5) * 0.45
    c = ramp(tone, meat)
    # Тонкие прожилки жира между пучками волокон
    vein = grain * step(0.52, 0.72, fbm(q, 5, 3, seed + 12))
    c = mix(c, lin('#f2cfa8'), vein * 0.5)
    c = mix(c, ramp(fbm(q, 9, 3, seed + 7), fat), band)
    # Дым окрашивает край
    rr = np.hypot(y, z) / np.maximum(R, 1e-6)
    c = mix(c, lin('#b0452a'), step(0.8, 0.95, rr) * 0.4 * (1 - band))
    c = mix(c, lin('#6e260c'), step(0.945, 0.985, rr + (fbm(q, 12, 2, seed) - 0.5) * 0.03))
    damp = step(0.42, 0.62, fbm(q, 6, 3, seed + 17))
    par = np.stack([0.52 - 0.1 * damp, 0.5 + 0.3 * band, 0.08 + 0.4 * damp], -1)
    h = 0.004 * band + 0.006 * (fib - 0.5) + 0.004 * (pores - 0.5)
    return c, par, h


def radius(theta, x, R, seed, lumps=0.07):
    p = np.stack([np.cos(theta), np.sin(theta), x * 0.9], -1)
    return R * (1 + (fbm(p, 1.3, 3, seed) - 0.5) * 2 * lumps)


def net_lines(X, T, net):
    """Где нити сетки прижимают мясо: net = (шаг колец, число продольных нитей)"""
    gap, k = net
    a = np.abs((X / gap) % 1 - 0.5) * 2
    b = np.abs((T / TAU * k + 0.12 * np.sin(X / gap * math.pi)) % 1 - 0.5) * 2
    return np.maximum(step(0.55, 1, 1 - np.minimum(1, (1 - a) * 1.0)), step(0.6, 1, b)), a, b


def netting(P, x, net, r=0.0095):
    """Эластичная сетка поверх куска"""
    gap, k = net
    obs = []
    L, m = x[-1], P.shape[1]
    out = P * [0, 1, 1]
    out = out / np.maximum(1e-6, np.linalg.norm(out, axis=2, keepdims=True))
    Q = P + out * r * 0.6
    for c in np.arange(gap * 0.5 * 0 + gap, L - 0.02, gap):
        i = int(np.argmin(np.abs(x - c)))
        q = Q[i].copy()
        q[:, 0] += 0.012 * np.cos(np.linspace(0, TAU * k, m))
        obs.append(rope(np.vstack([q, q[:2]]), r))
    rows = np.arange(6, len(x) - 3, 3)
    for j in range(k):
        t = (j + 0.5 - 0.12 * np.sin(x[rows] / gap * math.pi)) / k
        obs.append(rope(Q[rows, (t * m).astype(int) % m], r))
    return obs


def oval(a, b, p=2.6):
    """Край в виде скруглённого прямоугольника"""
    return lambda t: (np.abs(np.cos(t) / a) ** p + np.abs(np.sin(t) / b) ** p) ** (-1 / p)


def loaf(name, L, R, section, seed=0, ties=(), n=640, m=760, front=260, stops=SMOKED, shift=0.0, back=0.42, squash=1.0, shape=None, tie=0.105, rough=1.0, gloss=1.0, net=None, profile=None, bump=None, skin=None):
    """Кусок от скруглённого зада (x=0) до ровного среза (x=L)"""
    th = np.linspace(0, TAU, m, endpoint=False)
    x = np.linspace(0, L, n)
    X, T = np.meshgrid(x, th, indexing='ij')
    rad = radius(T, X, R, seed) * (shape(T) if shape else 1)
    pinch = np.zeros_like(X)
    for t in ties:
        pinch += np.exp(-np.abs((X - t) / 0.055) ** 1.6)
    rad = rad * (1 - tie * pinch)
    if profile:
        rad = rad * profile(X / L)
    if net:
        rad = rad * (1 - 0.036 * net_lines(X, T, net)[0])
    end = np.sqrt(np.clip(1 - np.clip(1 - X / back, 0, 1) ** 2.4, 0, 1))
    rad = rad * end
    P = np.stack([X, rad * np.cos(T), rad * np.sin(T) * squash], -1)
    N = normals(P)
    wr = ridge(P * [1, 2.2, 2.2], 3.2, 3, seed + 1)
    puck = np.exp(-np.abs((X[..., None] - np.array(ties)[None, None]) / 0.16) ** 2).sum(-1) if len(ties) else 0
    pleat = noise(np.stack([T * 9, X * 1.5, np.full_like(X, seed)], -1)) - 0.5
    disp = (fbm(P, 9, 4, seed + 2) - 0.5) * 0.026 - step(0.82, 1.0, wr) * 0.022 + pleat * puck * 0.045 + (fbm(P, 34, 3, seed + 4) - 0.5) * 0.012
    if bump:
        disp = disp * 1.0 + bump(X, P) / max(rough, 1e-3)
    fade = step(0, 0.05, L - X) * step(0, 0.03, X) * step(0, 0.35 * R, rad)
    P = P + N * (disp * fade * rough)[..., None]
    if skin:
        c, par = skin(X, P, L, pinch)
    else:
        c, par = crust(P, seed, stops, shift)
        c = mix(c, lin('#3a1206'), np.clip(pinch * 0.55 + step(0.86, 1.0, wr) * 0.5, 0, 0.75))
    par[..., 2] *= gloss
    # Срез: сходится от края к центру
    k = np.linspace(1, 0, front)[1:, None]
    ey, ez = P[-1, :, 1][None], P[-1, :, 2][None]
    y, z = ey * k, ez * k
    fc, fp, h = section(y, z, np.hypot(ey, ez) * np.ones_like(k), seed)
    round_ = 0.014 * step(0.965, 1.0, k)
    F = np.stack([L + h - round_, y, z], -1)
    V = np.concatenate([P, F])
    ob = mesh(name, V, grid_faces(len(V), m), np.concatenate([c, fc]).reshape(-1, 3), np.concatenate([par, fp]).reshape(-1, 3))
    ob['len'] = L
    return ob, P, x


def slab(name, R, section, seed=0, thick=0.085, m=640, front=220, stops=SMOKED, bend=0.0, squash=1.0, shape=None):
    """Ломтик: два среза и ободок корочки"""
    th = np.linspace(0, TAU, m, endpoint=False)
    rad = radius(th, np.zeros_like(th), R, seed) * (shape(th) if shape else 1)
    ey, ez = rad * np.cos(th), rad * np.sin(th) * squash
    k = np.linspace(0, 1, front)[:, None]
    y, z = ey[None] * k, ez[None] * k
    RR = np.hypot(ey, ez)[None] * np.ones_like(k)
    c, par, h = section(y, z, RR, seed)
    round_ = 0.018 * step(0.95, 1.0, k)
    wave = (fbm(np.stack([y, z, y * 0], -1), 1.6, 2, seed + 40) - 0.5) * 0.05
    curve = bend * (y ** 2) + wave
    A = np.stack([-thick / 2 - h + round_ + curve, y, z], -1)
    B = np.stack([thick / 2 + h - round_ + curve, y, z], -1)[::-1]
    s = np.linspace(0, 1, 9)[1:-1, None]
    bul = 1 + 0.012 * np.sin(np.pi * s)
    M = np.stack([A[-1, :, 0][None] * (1 - s) + B[0, :, 0][None] * s, ey[None] * bul, ez[None] * bul], -1)
    mc, mp = crust(M + seed, seed, stops)
    V = np.concatenate([A, M, B])
    C = np.concatenate([c, mc, c[::-1]])
    Q = np.concatenate([par, mp, par[::-1]])
    return mesh(name, V, grid_faces(len(V), m), C.reshape(-1, 3), Q.reshape(-1, 3))


def ring(P, x, at, r=0.02, seed=0):
    """Виток шпагата, лежащий по поверхности куска"""
    i = int(np.argmin(np.abs(x - at)))
    c = P[i]
    out = c * [0, 1, 1]
    out = out / np.linalg.norm(out, axis=1, keepdims=True)
    q = c + out * r * 0.55
    th = np.linspace(0, TAU, len(q))
    q = q + np.stack([0.02 * np.sin(th * 2 + seed), th * 0, th * 0], -1)
    return rope(np.vstack([q, q[:2]]), r)


def along(P, x, theta, r=0.02):
    """Шпагат вдоль куска"""
    j = int(theta / TAU * P.shape[1]) % P.shape[1]
    q = P[8:-4, j] * 1.0
    ker = np.ones(25) / 25
    q = np.stack([np.convolve(np.pad(q[:, k], 12, mode='edge'), ker, 'valid') for k in range(3)], -1)
    out = q * [0, 1, 1]
    out = out / np.linalg.norm(out, axis=1, keepdims=True)
    return rope(q + out * r * 1.1, r)


# ---------- Стол ----------
def board(z=0.0, dark=True):
    """Доска с волокнами, продольные планки"""
    n, m = 900, 620
    xs, ys = np.linspace(-6, 6, n), np.linspace(-4, 7, m)
    X, Y = np.meshgrid(xs, ys, indexing='ij')
    plank = np.floor((Y + 0.35) / 1.55)
    f = (Y + 0.35) / 1.55 - plank
    q = np.stack([X * 0.35 + plank * 7.7, Y * 2.4, plank * 3.1], -1)
    warp = fbm(q, 0.9, 3, 1)
    rings = 0.5 + 0.5 * np.sin((Y * 5 + warp * 16 + plank * 2) * 2.2)
    fine = fbm(np.stack([X * 2.0, Y * 62, plank], -1), 1, 3, 4)
    t = 0.2 + 0.4 * rings + (fine - 0.5) * 0.9 + (_plank_tone(plank) - 0.5) * 0.35
    stops = [(0, '#1d120c'), (0.5, '#3f2819'), (1, '#6b4830')] if dark else [(0, '#8a5a35'), (0.5, '#b98457'), (1, '#dcb083')]
    c = ramp(t, stops)
    gap = 1 - step(0.0, 0.012, np.minimum(f, 1 - f))
    c = c * (1 - 0.9 * gap)[..., None]
    P = np.stack([X, Y, z - 0.03 * gap - 0.012 * (1 - fine)], -1)
    par = np.stack([0.62 - 0.12 * fine, X * 0, X * 0 + 0.05], -1)
    f4 = grid_faces(n, m, closed=False)[:, ::-1]
    return mesh('board', P, f4, c.reshape(-1, 3), par.reshape(-1, 3))


def _plank_tone(p):
    return noise(np.stack([p * 1.7 + 0.5, p * 0 + 0.3, p * 0 + 0.7], -1))


def pepper(spots, seed=0):
    """Горошины перца"""
    rng = np.random.default_rng(seed)
    obs = []
    for x, y in spots:
        n, m, r = 40, 56, rng.uniform(0.028, 0.04)
        u = np.linspace(0.001, math.pi - 0.001, n)
        U, T = np.meshgrid(u, np.linspace(0, TAU, m, endpoint=False), indexing='ij')
        S = np.stack([np.sin(U) * np.cos(T), np.sin(U) * np.sin(T), -np.cos(U)], -1)
        w = ridge(S + rng.uniform(0, 9), 2.6, 2)
        P = S * (r * (0.86 + 0.18 * w))[..., None]
        ob = mesh('pepper', P, grid_faces(n, m), ramp(w, [(0, '#0d0806'), (1, '#4a3222')]).reshape(-1, 3), [0.6, 0, 0.1])
        ob.location = (x, y, r * 0.95)
        obs.append(ob)
    return obs


def studio(warm=1.0):
    """Большое окно сзади-слева, тёплый контровой блик и мягкая подсветка спереди"""
    area((-3.2, 3.4, 4.2), (0, 0, 0.4), (3.4, 2.4), 420 * warm, (1.0, 0.93, 0.84), 'key')
    area((3.8, 2.4, 2.2), (0, 0, 0.5), (1.0, 2.4), 150, (1.0, 0.8, 0.58), 'rim')
    area((1.5, -4.5, 3.0), (0, 0, 0.4), (3.5, 2.5), 110, (0.92, 0.96, 1.0), 'fill')


# ---------- Срезы цельных кусков ----------
FAT = [(0, '#e6b883'), (0.5, '#f3d5a8'), (1, '#fbe8c8')]


def flesh(y, z, seed, stops, scale=1.0, streak=6.0):
    """Мясо поперёк волокон: пучки, поры, влажные пятна"""
    q = np.stack([y, z, np.full_like(y, seed * 3.1)], -1)
    wy = y + (fbm(q, 14, 2, seed + 30) - 0.5) * 0.09
    wz = z + (fbm(q, 14, 2, seed + 31) - 0.5) * 0.09
    _, edge, ident = cells(np.stack([wy * 0.8, wz], -1) * 12 * scale, seed)
    grain = 1 - step(0.0, 0.14, edge)
    pores = fbm(q, 70, 2, seed + 14)
    fib = fbm(q * [streak, 1, 1], 7, 4, seed + 2)
    tone = 0.5 + (fib - 0.5) * 0.7 + (ident - 0.5) * 0.3 + (fbm(q, 3, 3, seed + 6) - 0.5) * 0.9 + (pores - 0.5) * 0.45
    c = ramp(tone, stops)
    damp = step(0.42, 0.62, fbm(q, 6, 3, seed + 17))
    par = np.stack([0.52 - 0.1 * damp, np.full_like(y, 0.5), 0.08 + 0.4 * damp], -1)
    h = 0.006 * (fib - 0.5) + 0.005 * (pores - 0.5)
    return q, c, par, h, grain


def rim(c, q, rr, ring_color, skin, width=0.045, ring_from=0.8):
    """Дымное кольцо и корочка по краю среза"""
    c = mix(c, lin(ring_color), step(ring_from, 0.96, rr) * 0.45)
    return mix(c, lin(skin), step(1 - width * 1.5, 1 - width * 0.4, rr + (fbm(q, 12, 2, 3) - 0.5) * 0.03))


def with_fat(c, par, h, mask, q, seed):
    c = mix(c, ramp(fbm(q, 8, 3, seed + 7), FAT), mask)
    par = par.copy()
    par[..., 1] += 0.3 * mask
    return c, par, h * (1 - 0.6 * mask) + 0.003 * mask


def chicken_section(y, z, R, seed=0):
    """Куриный рулет: в спирали курага и чернослив"""
    c, par, h = roll_section(y, z, R, seed, meat=[(0, '#cf9468'), (0.45, '#eec39a'), (1, '#fbe3c6')], fat=[(0, '#b9692c'), (0.5, '#dc9a55'), (1, '#f0c386')], turns=2.1)
    q = np.stack([y, z, np.full_like(y, seed * 3.1)], -1)
    rr = np.hypot(y, z) / np.maximum(R, 1e-6)
    ph = rr * 2.1 - np.arctan2(z, y) / TAU + (fbm(q, 3, 2, seed + 3) - 0.5) * 0.5
    near = 1 - step(0.16, 0.30, np.abs(ph - np.round(ph)))
    k = np.stack([y + (fbm(q, 9, 2, seed + 1) - 0.5) * 0.07, z + (fbm(q, 9, 2, seed + 2) - 0.5) * 0.07], -1)
    d, _, ident = cells(k * 6.5, seed + 31)
    bit = (1 - step(0.27, 0.36, d / (0.6 + 0.6 * ident))) * step(0.42, 0.46, ident) * near * (1 - step(0.80, 0.88, rr))
    fruit = np.where((ident > 0.72)[..., None], ramp(fbm(q, 16, 3, seed + 5), [(0, '#241018'), (1, '#5d2c33')]), ramp(fbm(q, 16, 3, seed + 5), [(0, '#c4560f'), (1, '#f59a35')]))
    c = mix(c, fruit, bit)
    par = par.copy()
    par[..., 0] -= 0.14 * bit
    par[..., 2] += 0.5 * bit
    return c, par, h + 0.006 * bit


def lean_section(y, z, R, seed=0):
    """Карбонат: почти без сала, тонкая светлая кромка сверху"""
    q, c, par, h, grain = flesh(y, z, seed, [(0, '#c4705a'), (0.45, '#e29d83'), (1, '#f6cdb2')], 0.9)
    c = mix(c, lin('#f7dfc2'), grain * step(0.5, 0.75, fbm(q, 4, 3, seed + 12)) * 0.35)
    w = (fbm(q, 3, 3, seed + 5) - 0.5) * 0.12
    rr = np.hypot(y, z) / np.maximum(R, 1e-6)
    fat = step(0.875, 0.905, rr + w * 0.35) * step(-0.05, 0.12, z + w)
    c, par, h = with_fat(c, par, h, fat, q, seed)
    return rim(c, q, rr, '#cb6544', '#8a3a10', 0.035, 0.84), par, h


def neck_section(y, z, R, seed=0):
    """Шейка горячего копчения: мраморные прожилки"""
    q, c, par, h, grain = flesh(y, z, seed, [(0, '#95482f'), (0.45, '#c47c5c'), (1, '#e6b391')], 0.9)
    m = np.abs(fbm(q, 3.1, 3, seed + 20) - 0.5) + (fbm(q, 20, 2, seed + 6) - 0.5) * 0.02
    th = 0.006 + 0.034 * step(0.4, 0.7, fbm(q, 2.2, 2, seed + 22))
    fat = 1 - step(th * 0.5, th * 1.4, m)
    fat = np.clip(fat + grain * step(0.55, 0.7, fbm(q, 5, 3, seed + 12)) * 0.5, 0, 1)
    c, par, h = with_fat(c, par, h, fat, q, seed)
    rr = np.hypot(y, z) / np.maximum(R, 1e-6)
    return rim(c, q, rr, '#b23f2a', '#47190a', 0.055, 0.74), par, h


def beef_section(y, z, R, seed=0):
    """Говядина: тёмное мясо, розовое дымное кольцо, перечная корка"""
    q, c, par, h, grain = flesh(y, z, seed, [(0, '#5a2018'), (0.45, '#8e4234'), (1, '#bb7560')], 1.1, 3)
    c = mix(c, lin('#d9a582'), grain * step(0.55, 0.75, fbm(q, 4, 3, seed + 12)) * 0.45)
    m = np.abs(fbm(q, 2.3, 3, seed + 20) - 0.5) + (fbm(q, 20, 2, seed + 6) - 0.5) * 0.012
    c, par, h = with_fat(c, par, h, (1 - step(0.004, 0.017, m)) * 0.8, q, seed)
    rr = np.hypot(y, z) / np.maximum(R, 1e-6)
    return rim(c, q, rr, '#b03a34', '#1f0d07', 0.06, 0.78), par, h


# ---------- Колбасы ----------
CASING = [(0, '#4a120a'), (0.3, '#7c2212'), (0.55, '#a5381b'), (0.8, '#c4562a'), (1, '#dd8445')]


def sausage(name, path, R, seed=0, cut=None, stops=CASING, wrinkle=1.0, m=420, tip=1.0):
    """Батон в оболочке вдоль кривой. cut — функция среза на конце, иначе оба конца сужены"""
    path = resample(path, 0.0075)
    n = len(path)
    s = np.linspace(0, 1, n) * n * 0.0075
    L = s[-1]
    u, v = frames(path)
    T = np.linspace(0, TAU, m, endpoint=False)
    S, TT = np.meshgrid(s, T, indexing='ij')
    e = 0.34 * tip * R / 0.24
    a = np.sqrt(np.clip(1 - np.clip(1 - s / e, 0, 1) ** 2.2, 0, 1))
    b = np.ones(n) if cut else np.sqrt(np.clip(1 - np.clip(1 - (L - s) / e, 0, 1) ** 2.2, 0, 1))
    end = np.maximum(a * b, 0.012 if not cut else 0.0)
    if cut:
        end = np.maximum(a, 0.012)
    q = np.stack([np.cos(TT), np.sin(TT), S * 1.2], -1)
    rad = R * end[:, None] * (1 + (fbm(q, 1.1, 3, seed) - 0.5) * 0.11)
    P = path[:, None] + rad[..., None] * (np.cos(T)[None, :, None] * u[:, None] + np.sin(T)[None, :, None] * v[:, None])
    N = normals(P)
    # Морщинки оболочки: тонкие, вытянуты вдоль
    w = ridge(np.stack([np.cos(TT) * 3.2, np.sin(TT) * 3.2, S * 1.7], -1), 1.6, 3, seed + 3)
    pleat = np.abs(np.sin(TT * 9 + fbm(q, 2, 2, seed) * 5))
    near = 1 - step(0.12, 0.95, end)[:, None]
    fatbump = step(0.6, 0.75, fbm(P, 15, 2, seed + 9))
    disp = -step(0.84, 1.0, w) * 0.012 * wrinkle + (fbm(P, 20, 3, seed + 4) - 0.5) * 0.010 * wrinkle + fatbump * 0.004 - pleat * near * 0.03
    P = P + N * (disp * np.minimum(1, end[:, None] * 1.5))[..., None]
    t = 0.5 + (fbm(P, 3.0, 4, seed) - 0.5) * 1.3 + (fbm(P, 18, 3, seed + 2) - 0.5) * 0.6
    c = ramp(t, stops)
    c = mix(c, lin('#d98a56'), fatbump * 0.4)
    c = mix(c, lin('#2c0a05'), np.clip(step(0.86, 1.0, w) * 0.45 * wrinkle + near * pleat * 0.4, 0, 0.7))
    wet = step(0.35, 0.65, fbm(P, 4, 3, seed + 8))
    par = np.stack([0.42 - 0.12 * wet, np.full_like(t, 0.25), 0.25 + 0.5 * wet], -1)
    if not cut:
        return mesh(name, P, grid_faces(n, m), c.reshape(-1, 3), par.reshape(-1, 3)), P, path
    k = np.linspace(1, 0, 160)[1:, None]
    edge = P[-1] - path[-1]
    ey, ez = edge @ u[-1], edge @ v[-1]
    y, z = ey[None] * k, ez[None] * k
    fc, fp, h = cut(y, z, np.hypot(ey, ez)[None] * np.ones_like(k), seed)
    tan = path[-1] - path[-4]
    tan = tan / np.linalg.norm(tan)
    F = path[-1] + y[..., None] * u[-1] + z[..., None] * v[-1] + (h - 0.012 * step(0.95, 1, k))[..., None] * tan
    V = np.concatenate([P, F])
    return mesh(name, V, grid_faces(len(V), m), np.concatenate([c, fc]).reshape(-1, 3), np.concatenate([par, fp]).reshape(-1, 3)), P, path


def sausage_section(y, z, R, seed=0):
    """Фарш с кусочками шпика"""
    q, c, par, h, grain = flesh(y, z, seed, [(0, '#74211a'), (0.45, '#a8402f'), (1, '#cf7257')], 1.6, 1)
    k = np.stack([y + (fbm(q, 9, 2, seed + 1) - 0.5) * 0.09, z + (fbm(q, 9, 2, seed + 2) - 0.5) * 0.09], -1)
    fat = np.zeros_like(y)
    for sc, lim, off in ((13, 0.33, 0), (24, 0.3, 5)):
        d, _, ident = cells(k * sc, seed + off)
        fat = np.maximum(fat, (1 - step(lim * 0.8, lim, d / (0.45 + 0.75 * ident))) * step(0.3, 0.34, ident))
    rr = np.hypot(y, z) / np.maximum(R, 1e-6)
    fat = fat * (1 - step(0.93, 0.965, rr))
    c, par, h = with_fat(c, par, h, fat, q, seed)
    return rim(c, q, rr, '#8c2a1c', '#4a120a', 0.03, 0.85), par, h


def tie_end(path, P, at, r=0.016, turns=3):
    """Перевязка на конце батона"""
    i = at if at >= 0 else len(path) + at
    c = path[i]
    tan = path[min(len(path) - 1, i + 1)] - path[max(0, i - 1)]
    tan = tan / np.linalg.norm(tan)
    e = P[i] - c
    pts = []
    for k in range(turns):
        w = np.linspace(k, k + 1, len(e), endpoint=False)[:, None]
        pts.append(c + e * (1 + r * 0.7 / np.linalg.norm(e, axis=1, keepdims=True)) + tan * (w - turns / 2) * r * 1.9)
    return rope(np.vstack(pts), r)


def kolbasa():
    # Кольцо
    a = np.radians(np.linspace(-215, 35, 140))
    ring_path = np.stack([-0.35 + 1.0 * np.cos(a), 1.0 + 0.82 * np.sin(a) * -1, np.full_like(a, 0.235)], -1)
    ob, P, path = sausage('ring', ring_path, 0.24, 5)
    tie_end(path, P, 12)
    tie_end(path, P, -13)
    # Батон со срезом
    a0, a1 = np.array([-1.0, 0.12, 0.25]), np.array([0.55, -0.52, 0.25])
    t = np.linspace(0, 1, 60)[:, None]
    stick = a0 * (1 - t) + a1 * t + np.array([0.0, 0.08, 0]) * np.sin(np.pi * t)
    ob2, P2, path2 = sausage('stick', stick, 0.25, 11, cut=sausage_section)
    tie_end(path2, P2, 12)
    for i in range(6):
        s = slab(f'slice{i}', 0.25, sausage_section, seed=12 + i, thick=0.05, m=360, front=130, stops=CASING)
        group(f'slice{i}', [s], loc=(0.86 + i * 0.19, -0.66 + i * 0.035, 0.12 + 0.004 * i), rot=(0, math.radians(-64 + i * 2), math.radians(-40 + i * 5)))


# ---------- Форель ----------
BACK = [(0, '#2a190a'), (0.5, '#523210'), (1, '#80551c')]
FLANK = [(0, '#7d4410'), (0.45, '#bb741d'), (1, '#e5ab4a')]
BELLY = [(0, '#a8661f'), (0.5, '#d79a42'), (1, '#f0c67c')]


def fin(name, root, tip, rays=16, color='#b98444', edge='#6d4620', thick=0.012, n=60, m=260):
    """Плавник-веер между линией корня и линией края"""
    k = np.linspace(0, 1, m)
    ip = lambda pts: spline(pts, 60)[np.linspace(0, (len(pts) - 1) * 60, m).astype(int)]
    A, B = ip(root), ip(tip)
    t = np.linspace(0, 1, n)[:, None, None]
    ray = np.abs(np.sin(k * rays * math.pi))
    jag = 1 - 0.05 * (1 - ray) - 0.05 * noise(np.stack([k * 40, k * 0, k * 0 + 2.0], -1))
    C = A[None] * (1 - t * jag[None, :, None]) + B[None] * t * jag[None, :, None]
    nn = np.cross(np.gradient(C, axis=0), np.gradient(C, axis=1))
    nn = nn / np.maximum(1e-9, np.linalg.norm(nn, axis=-1, keepdims=True))
    tt = t[..., 0]
    C = C + nn * (0.03 * np.sin(tt * 3 + k * 4))[..., None]
    w = thick * (1.15 - tt) * (0.45 + 0.75 * ray[None]) + 0.0015
    c = mix(ramp(ray[None] * (1 - 0.3 * tt) + 0 * tt, [(0, edge), (1, color)]), lin(edge), step(0.55, 1, tt) * 0.45)
    F = grid_faces(n, m, closed=False)
    V = np.concatenate([(C + nn * w[..., None]).reshape(-1, 3), (C - nn * w[..., None]).reshape(-1, 3)])
    cc = np.concatenate([c.reshape(-1, 3)] * 2)
    return mesh(name, V, np.concatenate([F[:, ::-1], F + n * m]), cc, [0.42, 0.35, 0.35])


def trout(L=2.9, seed=2):
    """Форель холодного копчения. Рыло в x=0, хвост в +X, спина вверх"""
    n, m = 1100, 760
    t = np.linspace(0, 1, n) ** 1.0
    kt = [0, .012, .04, .08, .13, .2, .3, .42, .55, .68, .8, .9, .96, 1]
    up = [.012, .045, .082, .122, .16, .2, .235, .245, .225, .18, .128, .095, .098, .115]
    dn = [.012, .04, .072, .108, .15, .195, .235, .25, .23, .18, .12, .088, .092, .11]
    wd = [.01, .035, .06, .088, .11, .13, .142, .142, .126, .096, .06, .036, .025, .016]
    from numpy import interp
    ker = np.hanning(61)
    ker /= ker.sum()
    sm = lambda v: np.convolve(np.pad(interp(t, kt, v), 30, mode='edge'), ker, 'valid') if True else 0
    U, D, W = sm(up), sm(dn), sm(wd)
    nose = np.sqrt(np.clip(t / 0.02, 0, 1))
    U, D, W = U * nose * 1.12, D * nose * 1.12, W * nose
    th = np.linspace(0, TAU, m, endpoint=False)
    TT, T = np.meshgrid(t, th, indexing='ij')
    c, sn = np.cos(T), np.sin(T)
    H = np.where(sn > 0, U[:, None], D[:, None]) * L / 2.9 * 1.25
    P = np.stack([TT * L, np.sign(c) * np.abs(c) ** 0.92 * W[:, None] * 1.25, sn * H], -1)
    P[..., 2] += 0.02 * np.sin(TT * 3)[...]
    N = normals(P)
    v = sn
    head = 1 - step(0.185, 0.2, TT + 0.055 * v * v - 0.012)
    # Чешуя: ряды внахлёст
    s1, s2 = TT * L / 0.03, T / TAU * 88
    row = np.floor(s2)
    fx = (s1 + 0.5 * (row % 2)) % 1
    fy = s2 - row - 0.5
    scale = (1 - fx) * (1 - (2 * fy) ** 2 * 0.6)
    line = step(0.8, 1.0, fx + (2 * fy) ** 2 * 0.25)
    body = 1 - head
    dry = (fbm(P, 7, 4, seed) - 0.5) * 0.012 - step(0.86, 1, ridge(P * [0.6, 2, 2], 3, 3, seed)) * 0.007
    gill = np.exp(-((TT + 0.055 * v * v - 0.2) / 0.006) ** 2) * step(-0.95, -0.7, -np.abs(v))
    pre = np.exp(-((TT + 0.04 * v * v - 0.145) / 0.004) ** 2) * step(-0.75, -0.5, -np.abs(v + 0.1))
    mouth = np.exp(-((v + 0.3 + (TT - 0.05) * 3.0) / 0.075) ** 2) * (1 - step(0.082, 0.1, TT)) * step(0.0, 0.01, TT)
    lateral = np.exp(-((v - 0.06) / 0.018) ** 2) * body
    disp = scale * 0.0045 * body + dry - gill * 0.03 - pre * 0.01 - mouth * 0.028 - lateral * 0.004
    P = P + N * disp[..., None]
    big = fbm(P, 3, 4, seed + 1)
    fine = fbm(P, 24, 3, seed + 2)
    tone = 0.5 + (big - 0.5) * 1.2 + (fine - 0.5) * 0.6 + (scale - 0.5) * 0.22 * body
    w1 = (fbm(P, 5, 3, seed + 3) - 0.5) * 0.35
    col = mix(ramp(tone, BELLY), ramp(tone, FLANK), step(-0.75, -0.25, v + w1))
    col = mix(col, ramp(tone, BACK), step(0.42, 0.88, v + w1))
    col = mix(col, lin('#b5502c'), np.exp(-((v - 0.05 + w1 * 0.4) / 0.24) ** 2) * 0.5)
    d, _, ident = cells(np.stack([TT * L * 13, v * 5.2 + np.sign(c) * 40], -1), 3)
    spots = (1 - step(0.17, 0.25, d / (0.55 + ident * 0.6))) * step(-0.1, 0.35, v + (ident - 0.5) * 0.9) * step(0.35, 0.4, ident)
    col = mix(col, lin('#1c110a'), spots * 0.85)
    col = mix(col, lin('#3a210c'), np.clip(line * body * 0.35 + gill * 0.85 + pre * 0.5 + mouth * 0.9, 0, 0.95))
    wet = step(0.35, 0.6, fbm(P, 4, 3, seed + 8))
    par = np.stack([0.38 - 0.1 * wet, np.full_like(big, 0.18), 0.35 + 0.5 * wet], -1)
    obs = [mesh('trout', P, grid_faces(n, m), col.reshape(-1, 3), par.reshape(-1, 3))]
    # Глаза
    for side in (-1, 1):
        i = int(0.075 * n)
        w = W[i] * 1.25
        for rr, off, colr, coat in ((0.042, 0.80, '#b08a45', 1.0), (0.026, 1.06, '#0b0705', 1.0)):
            nu = 40
            uu, vv = np.meshgrid(np.linspace(0.001, math.pi - 0.001, nu), np.linspace(0, TAU, 60, endpoint=False), indexing='ij')
            S = np.stack([np.sin(uu) * np.cos(vv), -np.cos(uu) * 0.55, np.sin(uu) * np.sin(vv)], -1) * rr
            S = S + [0.075 * L, side * w * off, 0.03]
            obs.append(mesh('eye', S, grid_faces(nu, 60)[:, ::-1], lin(colr), [0.15, 0.0, coat]))
    top = lambda q: np.interp(q, t, U) * 1.25
    bot = lambda q: -np.interp(q, t, D) * 1.25
    X = lambda q: q * L
    obs.append(fin('dorsal', [(X(.43), 0, top(.43) - .03), (X(.49), 0, top(.49) - .03), (X(.56), 0, top(.56) - .03)], [(X(.455), 0, top(.45) + .2), (X(.53), 0, top(.53) + .17), (X(.61), 0, top(.6) + .06)], 13))
    obs.append(fin('adipose', [(X(.79), 0, top(.79) - .02), (X(.81), 0, top(.81) - .02)], [(X(.825), 0, top(.82) + .07), (X(.84), 0, top(.84) + .03)], 3))
    obs.append(fin('anal', [(X(.71), 0, bot(.71) + .03), (X(.75), 0, bot(.75) + .03), (X(.79), 0, bot(.79) + .02)], [(X(.745), 0, bot(.74) - .17), (X(.79), 0, bot(.78) - .12), (X(.825), 0, bot(.82) - .03)], 11))
    obs.append(fin('tail', [(X(.972), 0, -.125), (X(.985), 0, 0), (X(.972), 0, .125)], [(X(1.11), 0, -.33), (X(1.085), 0, 0), (X(1.11), 0, .33)], 22))
    for side in (-1, 1):
        wy = lambda q, k: side * np.interp(q, t, W) * 1.25 * k
        obs.append(fin('pelvic', [(X(.52), wy(.52, .45), bot(.52) + .04), (X(.55), wy(.55, .4), bot(.55) + .03)], [(X(.58), wy(.57, 1.0), bot(.57) - .1), (X(.605), wy(.6, .8), bot(.6) - .03)], 8))
        obs.append(fin('pectoral', [(X(.215), wy(.215, .72), bot(.215) + .1), (X(.225), wy(.22, .6), bot(.22) + .05)], [(X(.315), wy(.31, 1.12), bot(.31) + .12), (X(.31), wy(.3, .95), bot(.31) + .01)], 10))
    return obs


def trout_section(y, z, R, seed=0):
    """Ломтик филе: оранжевое мясо, светлые дуги между слоями"""
    q = np.stack([y, z, np.full_like(y, seed * 3.1)], -1)
    w = (fbm(q, 3, 3, seed) - 0.5) * 0.16
    ph = (np.hypot(y * 0.62 + w, z + 0.42 + 0.12 * np.cos(y * 7))) * 10.5
    d = np.abs(ph - np.round(ph))
    line = 1 - step(0.05, 0.15, d + (fbm(q, 18, 2, seed + 4) - 0.5) * 0.08)
    fib = fbm(np.stack([ph * 5, y * 18, z * 18], -1), 1, 3, seed + 2)
    c = ramp(0.5 + (fib - 0.5) * 0.7 + (fbm(q, 4, 3, seed + 6) - 0.5) * 0.9, [(0, '#b8401a'), (0.45, '#e06a2c'), (1, '#f59a58')])
    c = mix(c, lin('#fbd2a4'), line * 0.75)
    rr = np.hypot(y, z) / np.maximum(R, 1e-6)
    c = mix(c, lin('#8f3412'), step(0.93, 0.99, rr) * 0.6)
    damp = step(0.35, 0.6, fbm(q, 5, 3, seed + 17))
    return c, np.stack([0.36 - 0.1 * damp, np.full_like(y, 0.75), 0.35 + 0.5 * damp], -1), 0.004 * (fib - 0.5) + 0.004 * line


def forel():
    f = group('fish', trout(), loc=(-1.28, 0.72, 0.17), rot=(math.radians(-82), 0, math.radians(-7)))
    f.rotation_mode = 'XYZ'
    for i in range(6):
        s = slab(f'slice{i}', 0.42, trout_section, seed=3 + i * 0.6, thick=0.032, bend=0.12, shape=oval(1.35, 0.72, 2.5), stops=AMBER)
        group(f'slice{i}', [s], loc=(-0.35 + i * 0.29, -0.55 - 0.03 * i, 0.1 + 0.012 * i), rot=(0, math.radians(-75 + i * 2), math.radians(-66 + i * 5)))


# ---------- Продукты ----------
GOLD = [(0, '#7a340c'), (0.25, '#b5641a'), (0.5, '#d88f30'), (0.75, '#eab052'), (1, '#f6cf80')]
AMBER = [(0, '#5a1f09'), (0.25, '#94400f'), (0.5, '#c06a1d'), (0.75, '#db9336'), (1, '#efbd66')]
DARK = [(0, '#1f0b05'), (0.3, '#4e1b0a'), (0.55, '#7f3410'), (0.8, '#a9541b'), (1, '#c97c33')]
PEPPERED = [(0, '#1c0d07'), (0.35, '#42200f'), (0.65, '#6d3318'), (1, '#9c5328')]


def plate(name, L, R, section, seed, slices=3, thick=0.085, ties=(), lengthwise=None, net=None, slice_scale=0.95, step_x=0.36, start=0.72, lift=0.0, **kw):
    """Кусок по диагонали и ломтики внахлёст перед ним"""
    shape = kw.get('shape')
    low = R * (shape(np.array([1.5 * math.pi]))[0] if shape else 1)
    ob, P, x = loaf(name, L, R, section, seed=seed, ties=ties, net=net, **kw)
    kw.pop('profile', None)
    tw = [ring(P, x, t, seed=i) for i, t in enumerate(ties)]
    if net:
        tw += netting(P, x, net)
    if lengthwise is not None:
        tw.append(along(P, x, math.radians(lengthwise)))
    group(name, [ob] + tw, loc=(-1.0, 0.95, low * 0.96 + lift), rot=(0, 0, math.radians(-52)))
    for i in range(slices):
        s = slab(f'slice{i}', R * slice_scale, section, seed=seed + i * 0.02, thick=thick, bend=0.03, shape=shape, stops=kw.get('stops', SMOKED))
        group(f'slice{i}', [s], loc=(start + i * step_x, -0.55 - i * 0.12, 0.2 + (thick - 0.085) + 0.015 * i), rot=(0, math.radians(-69 + i * 3), math.radians(-62 + i * 7)))


def rulet_svinoy():
    plate('rulet', 2.12, 0.6, roll_section, 4, ties=[0.34, 0.72, 1.1, 1.48, 1.86], lengthwise=62)


def rulet_kuriny():
    plate('rulet', 2.0, 0.55, chicken_section, 9, slices=4, step_x=0.3, start=0.62, net=(0.21, 13), stops=GOLD, shift=0.02, rough=0.7)


def korejka():
    """Каре лежит шкуркой вверх, перед ним котлеты на косточке"""
    obs, _, _ = rack('smoked', 1.24)
    settle(group('rack', obs, loc=(-0.72, 0.72, 0.4), rot=(math.radians(-62), 0, math.radians(-42))), -0.01)
    for i in range(3):
        ob, P, x = loaf(f'chop{i}', 0.15, 0.94, chop_section('smoked'), seed=6 + i * 0.03, shape=chop_shape(), back=0.02, rough=0.3, m=900, n=60, front=300, skin=rack_skin('smoked', 6 + i))
        settle(group(f'chop{i}', [ob], loc=(0.62 + i * 0.36, -0.42 - i * 0.13, 0.2), rot=(math.radians(-58 + i * 4), math.radians(-74 + i * 3), math.radians(-60 + i * 5))), -0.005 + i * 0.012)


def karbonat():
    plate('karbonat', 2.1, 0.55, lean_section, 14, slices=4, step_x=0.3, start=0.7, shape=oval(1.14, 0.86, 2.3), stops=GOLD, shift=-0.12, rough=0.7)


def svinina():
    plate('svinina', 1.75, 0.62, neck_section, 21, slices=3, thick=0.15, start=0.78, shape=oval(1.08, 0.92, 2.2), stops=DARK, rough=1.3)


def govyadina():
    plate('govyadina', 1.95, 0.56, beef_section, 33, slices=4, step_x=0.29, start=0.7, shape=oval(1.16, 0.86, 2.4), stops=PEPPERED, rough=1.5, gloss=0.35)


# ---------- Подвешенные ----------
PINK = dict(meat=[(0, '#a24a42'), (0.45, '#c97a6e'), (1, '#e8b0a2')], fat=[(0, '#e2bd98'), (0.5, '#f0d9bd'), (1, '#fbeedb')])
DOWN = (0, math.radians(90), 0)


def pink_roll(y, z, R, seed=0):
    return roll_section(y, z, R, seed, **PINK)


def string(points, r=0.02):
    return rope(np.array(points, dtype=float), r)


def hook(top, ends, apex, r=0.02):
    """Петля: от концов к узлу и вверх за край кадра"""
    for e in ends:
        string([e, [0, 0, apex]], r)
    string([[0, 0, apex - 0.01], [0, 0, top + 0.6]], r * 1.15)
    kn = np.linspace(0, TAU * 2.5, 60)
    string(np.stack([np.cos(kn) * r * 1.5, np.sin(kn) * r * 1.5, apex - 0.03 + kn / TAU * r * 1.7], -1), r * 0.9)


def h_rulet():
    ob, P, x = loaf('h', 2.35, 0.55, pink_roll, seed=4, net=(0.21, 14), stops=SMOKED, shift=0.06, rough=0.7, back=0.36)
    group('h', [ob] + netting(P, x, (0.21, 14)), loc=(0, 0, 1.2), rot=(0, math.radians(90), math.radians(20)))
    hook(1.72, [(-0.2, 0, 1.14), (0.2, 0, 1.14)], 1.42)
    return 1.45, 0.28, 16


def h_kolbasa():
    a = np.radians(np.linspace(26, -206, 160))
    pth = np.stack([0.74 * np.cos(a), 0 * a, -0.28 + 0.8 * np.sin(a)], -1)
    ob, P, path = sausage('h', spline(pth[np.linspace(0, len(pth) - 1, 15).astype(int)], 20), 0.225, 5, wrinkle=0.35)
    tie_end(path, P, 13)
    tie_end(path, P, -14)
    hook(1.42, [tuple(path[4]), tuple(path[-5])], 1.12)
    return 1.98, 0.08, 4


def h_forel():
    group('h', trout(2.4), loc=(0, 0, 1.13), rot=(math.radians(0), math.radians(90), math.radians(-14)))
    hook(1.72, [(-0.09, -0.1, 0.72), (0.1, -0.02, 0.74)], 1.45, 0.017)
    return 1.0, -0.02, 2


def shank_profile(u):
    k = [0, .1, .2, .32, .5, .7, .85, .95, 1]
    v = [.36, .37, .42, .6, .88, 1.0, 1.0, .98, .96]
    fine = np.linspace(0, 1, 400)
    ker = np.hanning(41)
    sm = np.convolve(np.pad(np.interp(fine, k, v), 20, mode='edge'), ker / ker.sum(), 'valid')
    return np.interp(u, fine, sm) * np.sqrt(1 - (1 - np.clip((1 - u) / 0.36, 0, 1)) ** 2.2)


def h_rulka():
    ob, P, x = loaf('h', 1.85, 0.72, neck_section, seed=27, stops=AMBER, shift=-0.05, back=0.05, profile=shank_profile, rough=1.1, front=20)
    # Косточка
    bn, bp, bx = loaf('bone', 0.5, 0.13, lambda y, z, R, sd: (ramp(fbm(np.stack([y, z, y], -1), 20, 3), [(0, '#b98d5a'), (1, '#efd9b2')]), np.stack([y * 0 + 0.5, y * 0 + 0.3, y * 0 + 0.2], -1), y * 0), seed=2, back=0.12, stops=[(0, '#b58450'), (0.5, '#dcbf8f'), (1, '#f3e4c4')], rough=0.4,
                      profile=lambda u: 1.25 - 0.4 * step(0.05, 0.45, u), n=200, m=200, front=20)
    group('h', [ob, ring(P, x, 0.17, 0.02), ring(P, x, 0.205, 0.02, 1)], loc=(0, 0, 0.72), rot=(0, math.radians(90), math.radians(35)))
    group('bone', [bn], loc=(0, 0, 0.95), rot=DOWN)
    hook(1.42, [(-0.26, 0, 0.55), (0.26, 0, 0.55)], 1.25)
    return 1.52, 0.05, 4


def h_kolbaski():
    for i, (x0, bow, ln, sd) in enumerate([(-0.2, -0.27, 2.0, 3), (0.2, 0.27, 1.86, 8), (0.0, 0.02, 2.2, 14)]):
        t = np.linspace(0, 1, 9)
        pth = np.stack([x0 * 0.6 + bow * np.sin(t * 2.3) + x0 * t * 0.35, np.full_like(t, -0.14 if i == 2 else 0.05), 0.9 - ln * t], -1)
        ob, P, path = sausage('h', spline(pth, 24), 0.135, sd, tip=1.0, wrinkle=0.4)
        tie_end(path, P, 9, 0.012)
        tie_end(path, P, -10, 0.012)
        string([path[3], [0, 0, 1.25]], 0.014)
    hook(1.45, [], 1.25, 0.016)
    return 1.24, -0.02, 4


def salt(P, seed=0, count=2600):
    """Крупная соль на шкурке"""
    rng = np.random.default_rng(seed)
    n, m = P.shape[:2]
    cube = np.array([[x, y, z] for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)], dtype=float)
    fc = np.array([[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]])
    V, F = [], []
    N = normals(P)
    for k in range(count):
        i, j = rng.integers(40, n - 6), rng.integers(0, m)
        a = rng.normal(size=(3, 3))
        rot, _ = np.linalg.qr(a)
        V.append(P[i, j] + N[i, j] * 0.006 + (cube * rng.uniform(0.004, 0.0105, 3)) @ rot.T)
        F.append(fc + 8 * k)
    return mesh('salt', np.concatenate(V), np.concatenate(F), lin('#fffaf2'), [0.3, 0.0, 0.3], smooth=False)


# ---------- Корейка на кости ----------
# Край поперёк куска: шкурка впереди (-y), рёбра сзади, внизу мясо сходит на нет
CHOP = np.array([(0.02, .80), (-.20, .77), (-.36, .62), (-.43, .38), (-.42, .10), (-.36, -.18), (-.28, -.42), (-.19, -.60), (-.07, -.66), (.05, -.58),
                 (.11, -.38), (.17, -.14), (.27, .08), (.38, .28), (.41, .50), (.33, .68), (.19, .78)])
RIBS = [0.17, 0.47, 0.77, 1.07]
RACK_TIES = [0.32, 0.62, 0.92]
# Ребро: идёт по задней стороне и выходит вниз
RIB_PATH = [(.24, .30), (.20, .05), (.10, -.25), (.01, -.55), (-.09, -.77), (-.24, -.96)]
STAGES = {
    'raw': dict(skin=[(0, '#d58f7a'), (0.35, '#ecbda5'), (0.65, '#f6d9c3'), (1, '#fdeedd')], meat=[(0, '#a5303a'), (0.45, '#cb5a58'), (1, '#e99a90')],
                fat=[(0, '#eac6ac'), (0.5, '#f6e0cd'), (1, '#fdf1e4')], lean='#c4584f', dark='#b56a58', rind='#e8b9a0', bone=[(0, '#cf9a86'), (0.5, '#ecd0ba'), (1, '#f8e8d8')]),
    'gold': dict(skin=[(0, '#94501f'), (0.35, '#c67c35'), (0.65, '#e0a254'), (1, '#f2c988')], meat=[(0, '#a63a34'), (0.45, '#cb675a'), (1, '#e9a390')],
                 fat=[(0, '#e6bd92'), (0.5, '#f3d8b2'), (1, '#fbebd0')], lean='#a8492c', dark='#8a4519', rind='#b8702c', bone=[(0, '#b77f4e'), (0.5, '#dcb684'), (1, '#f0d8ac')]),
    'smoked': dict(skin=[(0, '#4f1a08'), (0.3, '#8a360e'), (0.55, '#b5591a'), (0.8, '#d6892e'), (1, '#efb75e')], meat=[(0, '#9a3528'), (0.45, '#c56553'), (1, '#e79f88')],
                   fat=[(0, '#e2b07a'), (0.5, '#f1cf9f'), (1, '#fae4c0')], lean='#74260f', dark='#3f1407', rind='#7a3410', bone=[(0, '#9a5c2c'), (0.5, '#cc9656'), (1, '#e9c68c')]),
}


def chop_shape():
    """Радиус края от угла по точкам CHOP"""
    ring_ = np.vstack([CHOP, CHOP[:1]])
    q = spline(np.vstack([CHOP[-2:], ring_, CHOP[1:3]]), 40)[80:-80]
    ang = np.arctan2(q[:, 1], q[:, 0])
    o = np.argsort(ang)
    ang, rad = ang[o], np.hypot(q[:, 0], q[:, 1])[o]
    ang = np.concatenate([ang - TAU, ang, ang + TAU])
    rad = np.concatenate([rad] * 3)
    return lambda t: np.interp((np.asarray(t) + math.pi) % TAU - math.pi, ang, rad)


def to_path(y, z, path):
    """Расстояние до ломаной и место вдоль неё"""
    best, at = np.full(y.shape, 9.0), np.zeros(y.shape)
    pts = np.array(path, dtype=float)
    for k in range(len(pts) - 1):
        a, d = pts[k], pts[k + 1] - pts[k]
        t = np.clip(((y - a[0]) * d[0] + (z - a[1]) * d[1]) / (d @ d), 0, 1)
        dist = np.hypot(y - a[0] - t * d[0], z - a[1] - t * d[1])
        at = np.where(dist < best, k + t, at)
        best = np.minimum(best, dist)
    return best, at


def chop_section(stage, bone=True):
    """Срез корейки: круглая мышца, сало под шкуркой, ребро сзади"""
    S = STAGES[stage]

    def f(y, z, R, seed=0):
        q, c, par, h, grain = flesh(y, z, seed, S['meat'], 0.95, 1.6)
        rr = np.hypot(y, z) / np.maximum(R, 1e-6)
        depth = (1 - rr) * R
        w = (fbm(q, 3.0, 3, seed + 5) - 0.5)
        fine = (fbm(q, 16, 2, seed + 6) - 0.5)
        h = h * 0.22
        par[..., 0] -= 0.08
        par[..., 2] += 0.18
        # Главная мышца — овал; вокруг неё светлая плёнка
        eye = np.hypot((y + 0.01) / 0.285, (z - 0.36) / 0.30) + w * 0.22
        halo = np.exp(-((eye - 1.06) / 0.055) ** 2)
        # Сало спереди: толще вверху, к низу слоями
        front = step(0.10, -0.12, y - 0.25 * (z - 0.4))
        cap = (0.115 + 0.05 * step(0.2, 0.75, z) + w * 0.07)
        fat = front * (1 - step(cap - 0.012, cap + 0.012, depth + fine * 0.02)) * step(0.93, 1.02, eye)
        low = step(-0.02, -0.2, z)
        layer = np.exp(-((depth - 0.175 - w * 0.12) / (0.022 + 0.012 * w)) ** 2) * low * front
        inter = step(1.0, 1.1, eye) * step(0.52, 0.66, fbm(q, 4.2, 3, seed + 12)) * 0.85
        marble = (1 - step(0.006, 0.02, np.abs(fbm(q, 4.0, 3, seed + 20) - 0.5) + np.abs(fine) * 0.03)) * step(0.45, 0.62, fbm(q, 2.6, 2, seed + 23)) * 0.55
        m = np.clip(np.maximum.reduce([fat, halo * 0.8, layer, inter, marble]), 0, 1)
        c = mix(c, ramp(fbm(q, 8, 3, seed + 7), S['fat']), m)
        par = par.copy()
        par[..., 1] += 0.25 * m
        # Внутри мышцы — розовее к центру
        c = mix(c, c * np.array([1.06, 0.93, 0.93]), (1 - step(0.2, 0.9, eye)) * 0.6)
        if bone:
            d, at = to_path(y, z, RIB_PATH[:4])
            wide = 0.052 + 0.02 * step(0.6, 0.0, at) + fine * 0.012
            c = mix(c, lin('#8f3a30'), (1 - step(wide * 1.0, wide * 1.5, d)) * 0.7)
            b = 1 - step(wide * 0.88, wide * 1.04, d)
            c = mix(c, ramp(fbm(q, 45, 2, seed) * 0.6 + 0.4, [(0, '#c99f74'), (1, '#f4e3c4')]), b)
            pith = 1 - step(wide * 0.25, wide * 0.72, d + (fbm(q, 60, 2, 4) - 0.5) * 0.03)
            c = mix(c, ramp(fbm(q, 70, 2, 9), [(0, '#8d4634'), (1, '#d49a7c')]), pith * 0.8)
            par[..., 0] = par[..., 0] * (1 - b) + 0.55 * b
            par[..., 2] *= 1 - 0.7 * b
            h = h * (1 - b) + b * 0.006
        c = mix(c, lin(S['rind']), step(0.032, 0.014, depth + fine * 0.01))
        if stage != 'raw':
            c = mix(c, lin('#b0452a'), step(0.17, 0.02, depth) * 0.5 * (1 - m))
            c = mix(c, lin('#d9893c'), step(0.09, 0.02, depth) * 0.45 * m)
        return c, par, h
    return f


def rack_skin(stage, seed=6):
    """Шкурка: ровный тон, поры, потёки жира, тень у перевязки и книзу"""
    S = STAGES[stage]

    def f(X, P, L, pinch):
        y, z = P[..., 1], P[..., 2]
        big = fbm(P, 1.5, 3, seed)
        mid = fbm(P, 6, 4, seed + 1)
        fine = fbm(P, 26, 3, seed + 3)
        drip = fbm(P * [7, 7, 1.1], 1.3, 4, seed + 9)
        ribs = np.max([np.exp(-((X - k) / 0.07) ** 2) for k in RIBS], axis=0) * step(0.25, -0.3, z)
        end = np.exp(-(X / 0.12) ** 2) + 0.6 * np.exp(-((L - X) / 0.05) ** 2)
        t = 0.60 + (big - 0.5) * 0.75 + (mid - 0.5) * 0.5 + (fine - 0.5) * 0.28 + (drip - 0.5) * 0.55 + ribs * 0.12 - end * 0.22 - pinch * 0.32 - 0.16 * step(0.45, 0.85, z)
        c = ramp(t, S['skin'])
        # Там, где сала мало, просвечивает мясо
        lean = np.clip(step(0.46, 0.62, fbm(P * [1, 1, 0.55], 3.4, 3, seed + 15)) * step(0.0, -0.35, z) + step(0.02, 0.2, y) * 0.9, 0, 1)
        c = mix(c, ramp(t, [(0, S['dark']), (1, S['lean'])]), lean * (0.62 if stage != 'smoked' else 0.45))
        pores = step(0.64, 0.76, fbm(P, 52, 2, seed + 5))
        c = mix(c, lin(S['dark']), pores * 0.28)
        wet = step(0.38, 0.62, fbm(P * [1, 1, 0.4], 6, 3, seed + 8))
        if stage == 'raw':
            par = np.stack([0.5 - 0.14 * wet, np.full_like(t, 0.45), 0.15 + 0.3 * wet], -1)
        else:
            par = np.stack([0.44 - 0.16 * wet, np.full_like(t, 0.24), 0.25 + 0.6 * wet], -1)
        return c, par
    return f


def rack_bump(X, P):
    """Рёбра чуть проступают снизу"""
    ribs = np.max([np.exp(-((X - k) / 0.075) ** 2) for k in RIBS], axis=0)
    return ribs * step(0.15, -0.35, P[..., 2]) * 0.028 - 0.012 * step(0.15, -0.35, P[..., 2])


def rib(x, stage, seed):
    """Косточка: выходит из мяса, снизу спилена"""
    S = STAGES[stage]
    rng = np.random.default_rng(seed)
    path = spline([(x + 0.012 * math.sin(k + seed), a, b) for k, (a, b) in enumerate(RIB_PATH[2:])], 90)
    path[:, 2] += rng.uniform(-0.05, 0.07) * np.linspace(0, 1, len(path)) ** 2
    n, m = len(path), 160
    u, v = frames(path)
    # u — вдоль куска, v — в глубину
    if abs(u[0][0]) < abs(v[0][0]):
        u, v = v, -u
    T = np.linspace(0, TAU, m, endpoint=False)
    k = np.linspace(0, 1, n)[:, None]
    wide = (0.068 - 0.016 * k + 0.004 * step(0.85, 1.0, k)) * rng.uniform(0.92, 1.08)
    cs, sn = np.cos(T)[None], np.sin(T)[None]
    P = path[:, None] + (wide * cs)[..., None] * u[:, None] + (wide * 0.68 * sn)[..., None] * v[:, None]
    P = P + normals(P) * ((fbm(P, 9, 3, seed) - 0.5) * 0.022 + (fbm(P, 40, 2, seed) - 0.5) * 0.005)[..., None]
    t = 0.55 + (fbm(P * [1, 1, 0.3], 14, 4, seed) - 0.5) * 1.1
    c = ramp(t, S['bone'])
    # Остатки мяса у основания
    meat = step(0.62, 0.36, k + (fbm(P, 12, 3, seed + 2) - 0.5) * 0.5)
    c = mix(c, ramp(t, [(0, S['dark']), (1, S['lean'])]), meat * 0.85)
    if stage != 'raw':
        c = mix(c, lin(S['dark']), step(0.88, 1.0, k + (fbm(P, 10, 2, seed + 4) - 0.5) * 0.1) * 0.4)
    par = np.stack([np.full(t.shape, 0.42), np.full(t.shape, 0.3), 0.25 + 0.3 * meat], -1)
    kk = np.linspace(1, 0, 40)[1:, None, None]
    F = path[-1] + (P[-1] - path[-1])[None] * kk
    F[..., 2] += (0.012 * (fbm(F, 30, 2, seed) - 0.5) - 0.01 * step(0.8, 1, kk[..., 0]) * -1)
    fc = mix(ramp(fbm(F, 40, 2, seed), S['bone'][1:] if len(S['bone']) > 2 else S['bone']), lin('#8d4634'), step(0.72, 0.4, kk[..., 0]) * 0.8)
    V = np.concatenate([P, F])
    C = np.concatenate([c, np.broadcast_to(fc, F.shape)])
    Q = np.concatenate([par, np.broadcast_to([0.55, 0.3, 0.1], F.shape)])
    return mesh('rib', V, grid_faces(len(V), m), C.reshape(-1, 3), Q.reshape(-1, 3))


def rack(stage, L=1.24):
    """Кусок с рёбрами и перевязкой. Возвращает объекты и сетку края"""
    ob, P, x = loaf('rack', L, 1.0, chop_section(stage), seed=6, shape=chop_shape(), ties=RACK_TIES, tie=0.05, back=0.13, rough=0.42, m=1200, bump=rack_bump, skin=rack_skin(stage), front=420)
    obs = [ob] + [rib(k, stage, 11 + i) for i, k in enumerate(RIBS)] + [ring(P, x, t, 0.017, i) for i, t in enumerate(RACK_TIES)]
    return obs, P, x


def korejka_hang(stage, only_salt=False):
    a = math.radians(-36)
    obs, P, x = rack('raw' if only_salt else stage)
    if only_salt:
        # Сам кусок вырезает из кадра соль, которая за ним
        for o in obs:
            o.is_holdout = True
            for ch in o.children:
                ch.is_holdout = True
        obs = obs + [salt(P)]
    group('h', obs, loc=(-0.60 * math.cos(a) - 0.02, -0.60 * math.sin(a), 0.02), rot=(0, 0, a))
    if not only_salt:
        hook(1.6, [(-0.27, 0.02, 0.80), (0.25, -0.08, 0.80)], 1.24, 0.02)
    return 1.98, 0.17, -5


def h_twine():
    """Полоса шпагата: продолжает верёвку от картинки до верха экрана"""
    string([[0, 0, -1.2], [0, 0, 1.2]], 0.023)
    return 0.06, 0, 0


HANGING = {
    # имя: (функция, ширина, высота) — размеры в 2 раза больше, чем на экране
    'rulet': (h_rulet, 612, 1462),
    'kolbasa': (h_kolbasa, 780, 1080),
    'forel': (h_forel, 578, 1836),
    'rulka': (h_rulka, 792, 1440),
    'kolbaski': (h_kolbaski, 561, 1360),
    'korejka': (lambda: korejka_hang('smoked'), 992, 1216),
    'korejka-gold': (lambda: korejka_hang('gold'), 992, 1216),
    'korejka-raw': (lambda: korejka_hang('raw'), 992, 1216),
    'korejka-salt': (lambda: korejka_hang('raw', True), 992, 1216),
    # 20 витков, чтобы полоса повторялась без шва
    'twine': (h_twine, 30, 616),
}


def hang(name, k=1.0, samples=256):
    """Кадр без фона. Функция возвращает ширину кадра, центр по высоте и наклон камеры снизу"""
    f, w, h = HANGING[name]
    sc = reset(int(w * k), int(h * k), samples, transparent=True, world=0.55)
    width, zc, tilt = f()
    area((-3.6, -3.2, 3.0), (0, 0, 0), (2.4, 3.4), 330, (1.0, 0.95, 0.88), 'key')
    area((3.4, 1.6, 1.6), (0, 0, 0), (1.0, 3.6), 260, (1.0, 0.8, 0.58), 'rim')
    area((-2.6, 2.8, 1.0), (0, 0, 0), (1.0, 3.0), 120, (0.85, 0.93, 1.0), 'edge')
    area((1.6, -4.6, -1.6), (0, 0, -0.3), (3.0, 2.5), 90, (0.95, 0.97, 1.0), 'fill')
    t = math.radians(tilt)
    camera((0, -9 * math.cos(t), zc - 9 * math.sin(t)), (0, 0, zc), ortho=width * max(1, h / w))
    return sc


def shot(name, w=1200, h=900, samples=256):
    sc = reset(w, h, samples)
    board()
    PRODUCTS[name]()
    pepper([(-0.8, -0.72), (-0.66, -0.86), (-0.95, -0.95), (0.12, -1.2), (-1.45, -0.3)], 3)
    studio()
    if name == 'forel':
        camera((0.33, -4.3, 5.9), (0.26, 0.1, 0.1), lens=77, focus=(0.3, 0, 0.2), fstop=5.6)
        return sc
    if name == 'korejka':
        camera((0.68, -6.2, 4.0), (0.35, 0.02, 0.25), lens=79, focus=(0.35, -0.2, 0.4), fstop=5.0)
        return sc
    camera((0.75, -6.4, 3.7), (0.42, 0.0, 0.34), lens=70, focus=(0.35, -0.2, 0.5), fstop=4.0)
    return sc


PRODUCTS = {
    'rulet-svinoy': rulet_svinoy,
    'rulet-kuriny': rulet_kuriny,
    'kolbasa': kolbasa,
    'korejka': korejka,
    'karbonat': karbonat,
    'svinina': svinina,
    'govyadina': govyadina,
    'forel': forel,
}
