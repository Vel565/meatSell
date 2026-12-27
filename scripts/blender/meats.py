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


def loaf(name, L, R, section, seed=0, ties=(), n=640, m=760, front=260, stops=SMOKED, shift=0.0, back=0.42, squash=1.0, shape=None, tie=0.105, rough=1.0, gloss=1.0, net=None, profile=None):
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
    fade = step(0, 0.05, L - X) * step(0, 0.03, X) * step(0, 0.35 * R, rad)
    P = P + N * (disp * fade * rough)[..., None]
    c, par = crust(P, seed, stops, shift)
    par[..., 2] *= gloss
    c = mix(c, lin('#3a1206'), np.clip(pinch * 0.55 + step(0.86, 1.0, wr) * 0.5, 0, 0.75))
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
    c, par, h = roll_section(y, z, R, seed, meat=[(0, '#cf9468'), (0.45, '#eec39a'), (1, '#fbe3c6')], fat=[(0, '#b9692c'), (0.5, '#dc9a55'), (1, '#f0c386')], turns=2.1)
    return c, par, h


def loin_section(y, z, R, seed=0):
    """Корейка: плотное мясо, сверху слой сала с мясной прослойкой"""
    q, c, par, h, grain = flesh(y, z, seed, [(0, '#a8452f'), (0.45, '#cf7558'), (1, '#edae8d')])
    c = mix(c, lin('#f2cfa8'), grain * step(0.55, 0.72, fbm(q, 4, 3, seed + 12)) * 0.5)
    w = (fbm(q, 2.4, 3, seed + 5) - 0.5) * 0.2 + (fbm(q, 15, 2, seed + 6) - 0.5) * 0.03
    v = z + w
    fat = step(0.10, 0.135, v) * (1 - step(0.245, 0.27, v)) + step(0.335, 0.365, v)
    # Клин жира между мышцами
    seam = 1 - step(0.008, 0.03, np.abs(z + 0.16 + 0.35 * y + w * 0.9))
    fat = np.clip(fat + seam * step(-0.1, 0.2, y) * 0.9, 0, 1)
    c, par, h = with_fat(c, par, h, fat, q, seed)
    # Ребро в разрезе у нижнего края
    d = np.hypot((y + 0.3 - 0.25 * (z + 0.3)) / 0.17, (z + 0.36) / 0.062) + (fbm(q, 12, 2, 5) - 0.5) * 0.2
    c = mix(c, lin('#8c3a2c'), 1 - step(1.0, 1.25, d))
    c = mix(c, ramp(fbm(q, 40, 2, 5), [(0, '#c99f70'), (1, '#efd9b4')]), 1 - step(0.85, 1.05, d))
    c = mix(c, lin('#a5523c'), (1 - step(0.25, 0.75, d)) * 0.6)
    rr = np.hypot(y, z) / np.maximum(R, 1e-6)
    return rim(c, q, rr, '#b0452a', '#6e2a0c', 0.035), par, h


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
    end = np.maximum(a * b, 0.13 if not cut else 0.0)
    if cut:
        end = np.maximum(a, 0.13)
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
    plate('korejka', 1.9, 0.56, loin_section, 6, slices=3, start=0.8, shape=oval(1.18, 0.92, 3.2), stops=AMBER, back=0.3, rough=0.8)


def karbonat():
    plate('karbonat', 2.1, 0.55, lean_section, 14, slices=4, step_x=0.3, start=0.7, shape=oval(1.14, 0.86, 2.3), stops=GOLD, shift=-0.12, rough=0.7)


def svinina():
    plate('svinina', 1.75, 0.62, neck_section, 21, slices=3, thick=0.15, start=0.78, shape=oval(1.08, 0.92, 2.2), stops=DARK, rough=1.3)


def govyadina():
    plate('govyadina', 1.95, 0.56, beef_section, 33, slices=4, step_x=0.29, start=0.7, shape=oval(1.16, 0.86, 2.4), stops=PEPPERED, rough=1.5, gloss=0.35)


# ---------- Подвешенные ----------
PINK = dict(meat=[(0, '#a24a42'), (0.45, '#c97a6e'), (1, '#e8b0a2')], fat=[(0, '#e2bd98'), (0.5, '#f0d9bd'), (1, '#fbeedb')])
RAW = [(0, '#c9705c'), (0.35, '#e09b84'), (0.65, '#efc0a8'), (1, '#f8dfcd')]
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


def rib_section(raw):
    """Торец корейки: шкурка и сало спереди, мясо, рёбра сзади"""
    def f(y, z, R, seed=0):
        stops = [(0, '#a83a35'), (0.45, '#cc6a60'), (1, '#eaa79a')] if raw else [(0, '#a8452f'), (0.45, '#cf7558'), (1, '#edae8d')]
        q, c, par, h, grain = flesh(y, z, seed, stops, 1.0, 2)
        w = (fbm(q, 2.4, 3, seed + 5) - 0.5) * 0.22 + (fbm(q, 15, 2, seed + 6) - 0.5) * 0.03
        v = -y + w
        fat = step(0.175, 0.2, v) + step(0.03, 0.055, v) * (1 - step(0.095, 0.12, v))
        fat = np.clip(fat + grain * step(0.55, 0.72, fbm(q, 4, 3, seed + 12)) * 0.4, 0, 1)
        c, par, h = with_fat(c, par, h, fat, q, seed)
        for k in range(4):
            d = np.hypot((y - 0.19) / 0.072, (z - (-0.6 + k * 0.4)) / 0.115) + (fbm(q, 12, 2, k) - 0.5) * 0.15
            c = mix(c, lin('#8c3a2c'), 1 - step(1.05, 1.2, d))
            c = mix(c, ramp(fbm(q, 40, 2, k), [(0, '#c99f70'), (1, '#efd9b4')]), 1 - step(0.85, 1.05, d))
            c = mix(c, lin('#a5523c'), (1 - step(0.3, 0.8, d)) * 0.7)
            h = h + 0.005 * (1 - step(0.9, 1.05, d))
        rr = np.hypot(y, z) / np.maximum(R, 1e-6)
        return (c if raw else rim(c, q, rr, '#b0452a', '#6e2a0c', 0.02, 0.86)), par, h
    return f


def salt(P, seed=0, count=900):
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
        V.append(P[i, j] + N[i, j] * 0.006 + (cube * rng.uniform(0.006, 0.016, 3)) @ rot.T)
        F.append(fc + 8 * k)
    return mesh('salt', np.concatenate(V), np.concatenate(F), lin('#fffaf2'), [0.3, 0.0, 0.3], smooth=False)


def korejka_hang(raw):
    ob, P, x = loaf('h', 1.3, 0.93, rib_section(raw), seed=6, shape=oval(0.39, 0.96, 4.2), stops=RAW if raw else SMOKED, shift=0.0 if raw else 0.08, back=0.16, rough=0.75, gloss=0.4 if raw else 1.0, m=1100)
    if raw:
        c = np.empty(len(ob.data.vertices) * 4, dtype=np.float32)
        at = ob.data.attributes['Col'].data
        at.foreach_get('color', c)
        c = c.reshape(-1, 4)
        k = P.shape[0] * P.shape[1]
        c[:k, :3] = c[:k, :3] * 0.72 + lin('#e9ae98') * 0.28
        at.foreach_set('color', c.ravel())
    a = math.radians(-34)
    obs = [ob] + ([salt(P)] if raw else [])
    group('h', obs, loc=(-0.62 * math.cos(a), -0.62 * math.sin(a), -0.12), rot=(0, 0, a))
    hook(1.5, [(-0.2, -0.05, 0.75), (0.2, -0.12, 0.73)], 1.2, 0.022)
    return 2.0, 0.2, -5


def h_korejka():
    return korejka_hang(False)


def h_korejka_raw():
    return korejka_hang(True)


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
    'korejka': (h_korejka, 992, 1216),
    'korejka-raw': (h_korejka_raw, 992, 1216),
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
