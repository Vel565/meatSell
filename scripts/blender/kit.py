"""Инструменты: шум, сетки, материал еды, шпагат, свет и рендер. 1 единица Blender = 10 см."""
import math
import bpy
import numpy as np

TAU = 2 * math.pi


# ---------- Шум ----------
def _hash(x, y, z):
    h = (x.astype(np.uint32) * np.uint32(374761393)) + (y.astype(np.uint32) * np.uint32(668265263)) + (z.astype(np.uint32) * np.uint32(2147483647 - 1274))
    h = (h ^ (h >> np.uint32(13))) * np.uint32(1274126177)
    h = (h ^ (h >> np.uint32(16))) * np.uint32(2246822519)
    return ((h ^ (h >> np.uint32(13))) & np.uint32(0xFFFFFF)).astype(np.float32) / 16777215.0


def noise(p):
    """Плавный шум 0…1 в точках p (…, 3)"""
    i = np.floor(p).astype(np.int64)
    f = (p - i).astype(np.float32)
    f = f * f * f * (f * (f * 6 - 15) + 10)
    x, y, z = i[..., 0], i[..., 1], i[..., 2]
    fx, fy, fz = f[..., 0], f[..., 1], f[..., 2]
    out = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (fx if dx else 1 - fx) * (fy if dy else 1 - fy) * (fz if dz else 1 - fz)
                out = out + w * _hash(x + dx, y + dy, z + dz)
    return out


def fbm(p, scale=1.0, octaves=4, seed=0.0, gain=0.5):
    p = np.asarray(p, dtype=np.float64) * scale + np.array([seed * 13.7, seed * 7.1, seed * 3.3])
    s, a, n = 0, 1.0, 0
    for k in range(octaves):
        s = s + a * noise(p)
        n += a
        a *= gain
        p = p * 2.03 + 11.7
    return s / n


def ridge(p, scale=1.0, octaves=3, seed=0.0):
    """Складки: 1 на гребне, 0 вдали"""
    return 1 - np.abs(2 * fbm(p, scale, octaves, seed) - 1)


def cells(p2, seed=0.0):
    """Ячейки на плоскости: d1 — до центра, d2-d1 — до границы, id — случайное число ячейки"""
    q = np.asarray(p2, dtype=np.float64) + seed * 17.31
    i = np.floor(q).astype(np.int64)
    d1 = np.full(q.shape[:-1], 9.0)
    d2 = np.full(q.shape[:-1], 9.0)
    ident = np.zeros(q.shape[:-1], dtype=np.float32)
    zero = np.zeros_like(i[..., 0])
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            cx, cy = i[..., 0] + dx, i[..., 1] + dy
            px = cx + 0.12 + 0.76 * _hash(cx, cy, zero)
            py = cy + 0.12 + 0.76 * _hash(cy, cx, zero + 5)
            d = np.hypot(q[..., 0] - px, q[..., 1] - py)
            near = d < d1
            d2 = np.where(near, d1, np.minimum(d2, d))
            ident = np.where(near, _hash(cx, cy, zero + 9), ident)
            d1 = np.where(near, d, d1)
    return d1, d2 - d1, ident


def step(a, b, v):
    t = np.clip((v - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def lin(h):
    c = np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)])
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def ramp(t, stops):
    """Цвет по шкале: stops = [(0, '#…'), …]"""
    t = np.clip(t, 0, 1)
    xs = [s[0] for s in stops]
    cs = np.array([lin(s[1]) for s in stops])
    return np.stack([np.interp(t, xs, cs[:, k]) for k in range(3)], axis=-1)


def mix(a, b, t):
    t = np.asarray(t)[..., None]
    return a * (1 - t) + b * t


# ---------- Сетки ----------
def mesh(name, verts, faces, col, par, mat=None, smooth=True):
    """par: шероховатость, просвечивание, жирный слой"""
    verts = np.asarray(verts, dtype=np.float32).reshape(-1, 3)
    faces = np.asarray(faces, dtype=np.int32)
    k = faces.shape[1]
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(verts))
    me.vertices.foreach_set('co', verts.ravel())
    me.loops.add(faces.size)
    me.loops.foreach_set('vertex_index', faces.ravel())
    me.polygons.add(len(faces))
    me.polygons.foreach_set('loop_start', np.arange(0, faces.size, k, dtype=np.int32))
    for key, data in (('Col', col), ('Par', par)):
        data = np.broadcast_to(np.asarray(data, dtype=np.float32), (len(verts), 3)) if np.ndim(data) == 1 else np.asarray(data, dtype=np.float32).reshape(-1, 3)
        rgba = np.ones((len(verts), 4), dtype=np.float32)
        rgba[:, :3] = data
        me.attributes.new(key, 'FLOAT_COLOR', 'POINT').data.foreach_set('color', rgba.ravel())
    me.update(calc_edges=True)
    if smooth:
        me.polygons.foreach_set('use_smooth', np.ones(len(faces), dtype=bool))
    ob = bpy.data.objects.new(name, me)
    bpy.data.scenes[SCENE].collection.objects.link(ob)
    me.materials.append(mat or food())
    return ob


def grid_faces(n, m, closed=True):
    i, j = np.meshgrid(np.arange(n - 1), np.arange(m if closed else m - 1), indexing='ij')
    j2 = (j + 1) % m
    return np.stack([i * m + j, i * m + j2, (i + 1) * m + j2, (i + 1) * m + j], axis=-1).reshape(-1, 4)


def normals(P, closed=True):
    """Нормали сетки (n, m, 3), нужны для смещения"""
    du = np.gradient(P, axis=0)
    dv = (np.roll(P, -1, axis=1) - np.roll(P, 1, axis=1)) if closed else np.gradient(P, axis=1)
    n = np.cross(dv, du)
    return n / np.maximum(1e-9, np.linalg.norm(n, axis=-1, keepdims=True))


def frames(path):
    """Нормаль и бинормаль вдоль кривой без скручивания"""
    t = np.gradient(path, axis=0)
    t /= np.maximum(1e-9, np.linalg.norm(t, axis=1, keepdims=True))
    u = np.cross(t[0], [0, 0, 1.0])
    if np.linalg.norm(u) < 1e-3:
        u = np.cross(t[0], [0, 1.0, 0])
    us = []
    for k in range(len(path)):
        u = u - t[k] * np.dot(u, t[k])
        u = u / np.linalg.norm(u)
        us.append(u)
    us = np.array(us)
    return us, np.cross(t, us)


def resample(path, gap):
    path = np.asarray(path, dtype=float)
    d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
    s = np.linspace(0, d[-1], max(4, int(d[-1] / gap)))
    return np.stack([np.interp(s, d, path[:, k]) for k in range(3)], axis=1)


def spline(points, n=80):
    """Гладкая кривая через точки"""
    p = np.asarray(points, dtype=float)
    p = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    out = []
    for i in range(1, len(p) - 2):
        t = np.linspace(0, 1, n, endpoint=False)[:, None]
        a, b, c, d = p[i - 1], p[i], p[i + 1], p[i + 2]
        out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    return np.vstack(out + [p[-2][None]])


def rope(path, r=0.018, name='twine', tint=1.0):
    """Шпагат из трёх свитых прядей с ворсинками"""
    path = resample(path, 0.006)
    n, m = len(path), 24
    u, v = frames(path)
    phi = np.linspace(0, TAU, m, endpoint=False)
    s = np.arange(n) * 0.006
    twist = phi[None] + s[:, None] * 34
    strand = np.abs(np.cos(1.5 * twist))
    rad = r * (0.72 + 0.34 * strand)
    # Концы сходятся, чтобы не было видно пустоты внутри
    rad = rad * np.sqrt(np.clip(np.minimum(np.arange(n), np.arange(n)[::-1]) / 4, 0.002, 1))[:, None]
    P = path[:, None] + rad[..., None] * (np.cos(phi)[None, :, None] * u[:, None] + np.sin(phi)[None, :, None] * v[:, None])
    fiber = noise(np.stack([s[:, None] * 60 + twist * 3, twist * 6, np.zeros_like(twist)], -1))
    P = P + normals(P) * ((fiber - 0.5) * r * 0.16)[..., None]
    col = mix(ramp(fiber, [(0, '#a5814f'), (0.5, '#d2b283'), (1, '#efdcb6')]), lin('#5e3d1c')[None, None], (1 - strand) * 0.55) * tint
    par = np.broadcast_to([0.85, 0.12, 0.0], P.shape)
    ob = mesh(name, P, grid_faces(n, m), col.reshape(-1, 3), par.reshape(-1, 3))
    # Ворсинки
    rng = np.random.default_rng(n)
    cu = bpy.data.curves.new(name + '_fuzz', 'CURVE')
    cu.dimensions = '3D'
    cu.bevel_depth = r * 0.022
    for _ in range(int(s[-1] * 55)):
        i, j = rng.integers(0, n), rng.integers(0, m)
        a = P[i, j]
        out = (a - path[i]) / np.linalg.norm(a - path[i])
        along = path[min(n - 1, i + 1)] - path[max(0, i - 1)]
        along = along / (np.linalg.norm(along) + 1e-9) * rng.uniform(-1, 1)
        ln = r * rng.uniform(0.6, 2.2)
        sp = cu.splines.new('POLY')
        sp.points.add(2)
        for k, w in enumerate((0, 0.5, 1)):
            q = a + ln * w * (out * (0.8 - 0.4 * w) + along * w + rng.normal(0, 0.12, 3))
            sp.points[k].co = (*q, 1)
    f = bpy.data.objects.new(name + '_fuzz', cu)
    bpy.data.scenes[SCENE].collection.objects.link(f)
    cu.materials.append(plain('fuzz', '#e8d2a6', rough=0.8))
    f.parent = ob
    return ob


# ---------- Материалы ----------
def food(name='food', bump=0.12, scale=60.0, sss=0.035, radius=(1.0, 0.32, 0.18)):
    """Цвет и свойства приходят из вершин, поверх — мелкий рельеф"""
    name = f'{SCENE}.{name}'
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    col = nt.nodes.new('ShaderNodeAttribute')
    col.attribute_name = 'Col'
    par = nt.nodes.new('ShaderNodeAttribute')
    par.attribute_name = 'Par'
    sep = nt.nodes.new('ShaderNodeSeparateColor')
    L = nt.links.new
    L(col.outputs['Color'], b.inputs['Base Color'])
    L(par.outputs['Color'], sep.inputs['Color'])
    L(sep.outputs['Red'], b.inputs['Roughness'])
    L(sep.outputs['Green'], b.inputs['Subsurface Weight'])
    L(sep.outputs['Blue'], b.inputs['Coat Weight'])
    b.inputs['Subsurface Radius'].default_value = radius
    b.inputs['Subsurface Scale'].default_value = sss
    b.inputs['Coat Roughness'].default_value = 0.16
    b.inputs['Coat IOR'].default_value = 1.46
    tc = nt.nodes.new('ShaderNodeTexCoord')
    nz = nt.nodes.new('ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value = scale
    nz.inputs['Detail'].default_value = 4
    bp = nt.nodes.new('ShaderNodeBump')
    bp.inputs['Strength'].default_value = bump
    bp.inputs['Distance'].default_value = 0.01
    L(tc.outputs['Object'], nz.inputs['Vector'])
    L(nz.outputs[0], bp.inputs['Height'])
    L(bp.outputs['Normal'], b.inputs['Normal'])
    L(bp.outputs['Normal'], b.inputs['Coat Normal'])
    return m


def plain(name, color, rough=0.6, coat=0.0, sss=0.0):
    name = f'{SCENE}.{name}'
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*lin(color), 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Coat Weight'].default_value = coat
    b.inputs['Subsurface Weight'].default_value = sss
    b.inputs['Subsurface Scale'].default_value = 0.03
    return m


# ---------- Сцена ----------
def look_at(ob, target):
    from mathutils import Vector
    ob.rotation_euler = (Vector(target) - ob.location).to_track_quat('-Z', 'Y').to_euler()


def area(loc, target, size, power, color, name='light'):
    li = bpy.data.lights.new(name, 'AREA')
    li.shape = 'RECTANGLE'
    li.size, li.size_y = size
    li.energy = power
    li.color = color
    ob = bpy.data.objects.new(name, li)
    ob.location = loc
    bpy.data.scenes[SCENE].collection.objects.link(ob)
    look_at(ob, target)
    return ob


SCENE = 'Dymok'


def own_scene():
    """Отдельная сцена: в открытом у пользователя файле чужие объекты и сцены не трогаем"""
    sc = bpy.data.scenes.get(SCENE) or bpy.data.scenes.new(SCENE)
    for ob in list(sc.collection.all_objects):
        data = ob.data
        bpy.data.objects.remove(ob)
        if data and data.users == 0:
            bpy.data.batch_remove([data])
    if bpy.context.window:
        bpy.context.window.scene = sc
    return sc


def reset(w, h, samples=256, transparent=False, world=0.35):
    sc = own_scene()
    sc.render.engine = 'CYCLES'
    pr = bpy.context.preferences.addons['cycles'].preferences
    pr.compute_device_type = 'HIP'
    pr.get_devices()
    for d in pr.devices:
        d.use = 'RX' in d.name
    sc.cycles.device = 'GPU'
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.cycles.denoiser = 'OPENIMAGEDENOISE'
    sc.cycles.max_bounces = 8
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.render.film_transparent = transparent
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGBA' if transparent else 'RGB'
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
    wd = bpy.data.worlds.get(SCENE) or bpy.data.worlds.new(SCENE)
    sc.world = wd
    wd.use_nodes = True
    bg = wd.node_tree.nodes.get('Background') or wd.node_tree.nodes.new('ShaderNodeBackground')
    bg.inputs[0].default_value = (0.72, 0.8, 0.88, 1)
    bg.inputs[1].default_value = world
    return sc


def camera(loc, target, lens=85, focus=None, fstop=5.6, ortho=None):
    c = bpy.data.cameras.new('cam')
    ob = bpy.data.objects.new('cam', c)
    ob.location = loc
    bpy.data.scenes[SCENE].collection.objects.link(ob)
    look_at(ob, target)
    c.lens = lens
    if ortho:
        c.type = 'ORTHO'
        c.ortho_scale = ortho
    if focus is not None:
        from mathutils import Vector
        c.dof.use_dof = True
        c.dof.focus_distance = (Vector(focus) - ob.location).length
        c.dof.aperture_fstop = fstop
    bpy.data.scenes[SCENE].camera = ob
    return ob


def render(path):
    bpy.data.scenes[SCENE].render.filepath = path
    bpy.ops.render.render(write_still=True, scene=SCENE)
