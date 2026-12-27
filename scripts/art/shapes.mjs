/** Формы, которые не похожи на «батон»: колбаса, корейка, рулька, форель, шпагат */
import { cells, clamp, fbm, hex, lerp, mix, noise, smooth } from './canvas.mjs'
import { crust, faces, skins, slice, twine } from './meat.mjs'

/** Ближайшая точка ломаной: [расстояние со знаком, путь вдоль, номер отрезка] */
const near = (pts, x, y) => {
  let best = [1e9, 0], run = 0
  for (let i = 1; i < pts.length; i++) {
    const [ax, ay] = pts[i - 1], [bx, by] = pts[i]
    const vx = bx - ax, vy = by - ay, l = Math.hypot(vx, vy)
    const k = clamp(((x - ax) * vx + (y - ay) * vy) / (l * l))
    const px = x - ax - vx * k, py = y - ay - vy * k
    const d = Math.hypot(px, py)
    if (d < Math.abs(best[0])) best = [vx * py - vy * px < 0 ? -d : d, run + l * k]
    run += l
  }
  return [...best, run]
}
export const curve = (n, f) => Array.from({ length: n + 1 }, (_, i) => f(i / n))

export function rope(art, pts, w = 5, layer) {
  art.layer((x, y, o) => {
    const [d, s] = near(pts, x, y)
    if (Math.abs(d) > w) return false
    twine(s, d, w, o, 0)
    o.cov = clamp((w - Math.abs(d)) * art.q)
  }, { shadow: 0.35, sx: 4, sy: 6, sb: 5, ...layer })
}

/** Колбаса по кривой; концы сужаются и перевязаны */
export function sausage(art, pts, { R, seed = 1, skin = skins.sausage, open = false, layer }) {
  art.layer((x, y, o) => {
    const [d, s, len] = near(pts, x, y)
    if (Math.abs(d) > R + 12) return false
    const end = Math.min(s, open ? 1e9 : len - s)
    const taper = Math.sqrt(clamp(1 - (1 - clamp(end / (R * 1.5))) ** 2)) * 0.9 + 0.1
    const re = R * taper * (1 + 0.05 * (noise(s * 0.02, seed) - 0.5))
    if (Math.abs(d) > re) return false
    const base = Math.sqrt(re * re - d * d)
    o.cov = clamp((re - Math.abs(d)) * art.q)
    if (end > R * 0.12 && end < R * 0.12 + 9) return twine(d, end - R * 0.12 - 4.5, 5, o, base + 3)
    crust(skin, s * 0.012 + seed * 3, d * 0.03, o, 0.1)
    // Морщинки оболочки идут вдоль батона и сходятся к концам
    const wr = fbm(s * 0.012 + seed, d * 0.16, 3) - 0.5 + (fbm(s * 0.09, d * 0.09 + seed, 3) - 0.5) * 0.5
    o.h = base * 0.95 + wr * (2.6 + 5 * smooth(R * 2, 0, end))
    o.gloss *= 1.15
  }, layer)
}

/**
 * Кусок корейки: спереди сало и корочка, справа срез с мясом и рёбрами.
 * raw — тот же кусок до копчения.
 */
export function korejka(art, { x: X, y: Y, w = 300, h = 500, d = 170, raw = false, seed = 5, layer }) {
  const skew = 0.32, r = 46
  const skin = raw ? skins.raw : skins.loin
  const ribs = [0.13, 0.38, 0.63, 0.88]
  const wave = (v) => 9 * Math.sin(v * 0.013 + 1) + 5 * Math.sin(v * 0.031)
  art.layer((x, y, o) => {
    const side = x > X + w + wave(y)
    const yy = y - Y + (side ? (x - X - w) * skew : 0) - 10 * Math.sin(x * 0.012)
    const total = w + d
    const px = x - X + 6 * Math.sin(y * 0.02)
    // Скруглённый силуэт всего куска
    const qx = Math.abs(px - total / 2) - total / 2 + r, qy = Math.abs(yy - h / 2) - h / 2 + r
    const sd = r - Math.hypot(Math.max(qx, 0), Math.max(qy, 0)) - Math.min(Math.max(qx, qy), 0)
    if (sd <= 0) return false
    o.cov = clamp(sd * art.q)
    const e = Math.min(sd, 60)
    const round = Math.sqrt(3600 - (60 - e) ** 2) * 0.55
    if (!side) {
      const edge = X + w + wave(y) - x
      const g = Math.min(edge, 40)
      o.h = round + Math.sqrt(1600 - (40 - g) ** 2) * 0.25 + (fbm(x * 0.018, y * 0.018 + seed, 4) - 0.5) * 22 + (fbm(x * 0.07, y * 0.07, 3) - 0.5) * 5
      crust(skin, x * 0.011 + seed, y * 0.011, o, raw ? -0.1 : 0.02)
      if (raw) {
        const grain = noise(x * 0.42, y * 0.42) * noise(x * 0.13 + 4, y * 0.13)
        const salt = smooth(0.52, 0.62, grain)
        o.c = mix(o.c, hex('#ffffff'), salt * 0.85)
        o.h += salt * 4
      }
      return
    }
    const u = clamp((x - X - w - wave(y)) / (d - 6))
    const n = fbm(x * 0.02 + seed, yy * 0.02, 4), grain = noise(x * 0.3 + n * 9, yy * 0.12)
    const lean = raw ? [hex('#c8605c'), hex('#e79a90')] : [hex('#b94a3f'), hex('#ea917b')]
    o.c = mix(lean[0], lean[1], clamp(n * 1.4 - 0.2 + (grain - 0.5) * 0.3))
    const fatEdge = 0.24 + 0.07 * Math.sin(yy * 0.017 + 1) + (n - 0.5) * 0.12
    const layer2 = Math.abs(u - 0.56 - 0.06 * Math.sin(yy * 0.021)) < 0.035 + 0.03 * n ? 0.85 : 0
    const fat = Math.max(smooth(fatEdge + 0.03, fatEdge - 0.03, u), layer2)
    o.c = mix(o.c, raw ? hex('#fbeee4') : mix(hex('#edc39a'), hex('#f8e2c6'), n + 0.2), fat * 0.95)
    o.h = round * 0.8 + n * 5 + fat * 2
    o.gloss = raw ? 0.35 : 0.5
    o.soft = 0.5
    for (const v of ribs) {
      const e2 = Math.hypot((u - 0.8) / 0.1, (yy / h - v) / 0.062) + (n - 0.5) * 0.3
      if (e2 < 1) {
        o.c = mix(mix(hex('#b9705c'), hex('#e6c3a2'), n), hex('#efdcc0'), smooth(0.45, 0.8, e2))
        o.h += (1 - e2) * 4 + 3
      }
    }
    if (!raw) {
      const bark = Math.max(smooth(0.035, 0.0, u), smooth(0.95, 1, u), smooth(16, 5, sd))
      o.c = mix(o.c, mix(skin.lo, skin.mid, 0.5), bark)
    }
  }, layer)
}

/** Рулька: круглая сверху, сужается к косточке; насечка ромбами. ang — поворот вокруг центра */
export function shank(art, { cx, cy, k = 1, ang = 0, seed = 6, cut = false, layer }) {
  const ca = Math.cos(ang), sa = Math.sin(ang)
  const loc = (x, y) => { const dx = (x - cx) / k, dy = (y - cy) / k; return [dx * ca + dy * sa, -dx * sa + dy * ca] }
  const R = (s) => {
    const t = clamp((s + 250) / 480)
    const body = 172 * Math.sin(Math.PI * clamp(0.3 + t * 0.5)) ** 0.8
    return lerp(body, 62 + 16 * smooth(0.86, 1, t), smooth(0.55, 0.85, t))
  }
  // Косточка
  art.layer((x, y, o) => {
    const [s, t] = loc(x, y)
    if (s < 190 || s > 312) return false
    const re = 27 + 11 * smooth(262, 296, s) - 40 * smooth(296, 316, s)
    if (Math.abs(t) > re) return false
    o.h = Math.sqrt(re * re - t * t)
    o.c = mix(hex('#cfa877'), hex('#f5e6cb'), fbm(s * 0.04, t * 0.06))
    o.cov = clamp((re - Math.abs(t)) * art.q * k)
  }, layer)
  art.layer((x, y, o) => {
    const [s, t] = loc(x, y)
    if (s < -262 || s > 232) return false
    let re = R(s) * (1 + 0.07 * (fbm(s * 0.012 + seed, 2, 2) - 0.5))
    if (!cut) re *= Math.sqrt(clamp(1 - (1 - clamp((s + 262) / 150)) ** 2))
    re *= Math.sqrt(clamp(1 - (1 - clamp((232 - s) / 22)) ** 2)) * 0.35 + 0.65
    if (cut && s < -200) return false
    if (Math.abs(t) > re) return false
    const base = Math.sqrt(re * re - t * t)
    const phi = Math.asin(clamp(t / re, -1, 1)) * 120
    const grid = (v) => Math.abs(((((v + 900) % 78) + 78) % 78) - 39)
    const w1 = (fbm(s * 0.02, phi * 0.02 + 3, 2) - 0.5) * 16
    const g = Math.max(smooth(34, 39, grid(s * 0.8 + phi + w1)), smooth(34, 39, grid(s * 0.8 - phi + w1))) * smooth(150, 60, s) * smooth(-235, -180, s)
    crust(skins.pork, s * 0.012 + seed, phi * 0.014, o, g * 0.42 + smooth(120, 220, s) * 0.15)
    o.h = base * 0.95 - g * 7 + (fbm(s * 0.045, t * 0.06, 4) - 0.5) * 13
    o.cov = clamp((re - Math.abs(t)) * art.q * k)
  }, layer)
  if (cut) {
    const s0 = -200, r0 = R(s0) * k
    slice(art, { cx: cx + s0 * k * ca, cy: cy + s0 * k * sa, a: r0 * 0.42, b: r0, ang, thick: 0, face: faces.ham, skin: skins.pork, seed }, { shadow: 0 })
  }
}

/** Форель: голова слева (s = 0), хвост справа (s = 1), len — длина */
export function trout(art, { cx, cy, len = 820, ang = 0, seed = 3, layer }) {
  const ca = Math.cos(ang), sa = Math.sin(ang)
  const loc = (x, y) => { const dx = x - cx, dy = y - cy; return [(dx * ca + dy * sa) / len + 0.5, (-dx * sa + dy * ca) / len] }
  const line = (pts) => (s) => {
    let i = 1
    while (i < pts.length - 1 && s > pts[i][0]) i++
    const [x0, y0] = pts[i - 1], [x1, y1] = pts[i]
    const slope = (j) => {
      const [p, n] = [pts[Math.max(0, j - 1)], pts[Math.min(pts.length - 1, j + 1)]]
      return (n[1] - p[1]) / (n[0] - p[0])
    }
    const w = x1 - x0, k = clamp((s - x0) / w), k2 = k * k, k3 = k2 * k
    return y0 * (2 * k3 - 3 * k2 + 1) + slope(i - 1) * w * (k3 - 2 * k2 + k) + y1 * (3 * k2 - 2 * k3) + slope(i) * w * (k3 - k2)
  }
  const back = line([[0, 0], [0.008, 0.014], [0.03, 0.028], [0.08, 0.05], [0.14, 0.072], [0.22, 0.093], [0.36, 0.11], [0.5, 0.104], [0.65, 0.082], [0.78, 0.056], [0.88, 0.04], [0.95, 0.042]])
  const down = line([[0, 0.004], [0.008, 0.018], [0.03, 0.03], [0.08, 0.048], [0.14, 0.07], [0.22, 0.096], [0.36, 0.122], [0.5, 0.118], [0.65, 0.088], [0.78, 0.055], [0.88, 0.04], [0.95, 0.042]])
  const up = (s) => -back(s)
  const fin = (inside, rays, dark = 0) => art.layer((x, y, o) => {
    const [s, t] = loc(x, y)
    const e = inside(s, t)
    if (!(e > 0)) return false
    const r = 0.5 + 0.5 * Math.sin(rays(s, t))
    o.c = mix(mix(hex('#6d3a14'), hex('#d49441'), r * 0.75 + 0.1), hex('#4a2a14'), dark + 0.25 * fbm(s * 40, t * 40))
    o.h = r * 2.2
    o.gloss = 0.35
    o.cov = clamp(e * len * art.q)
  }, layer)
  // Хвост, спинной, жировой, брюшной и анальный плавники
  fin((s, t) => {
    if (s < 0.9) return -1
    const k = (s - 0.9) / 0.1, half = 0.04 + 0.085 * k ** 0.9
    return Math.min(half - Math.abs(t), 0.978 + 1.6 * t * t - s)
  }, (s, t) => Math.atan2(t, s - 0.8) * 90)
  fin((s, t) => Math.min(t - (up(s) - 0.075 * smooth(0.4, 0.45, s) * smooth(0.58, 0.44, s)), s - 0.4, 0.58 - s, 0.02 - t), (s, t) => (s + t * 0.35) * 460)
  fin((s, t) => Math.min(t - (up(s) - 0.026 * smooth(0.765, 0.79, s) * smooth(0.815, 0.795, s)), s - 0.76, 0.815 - s, 0.02 - t), () => 1, 0.2)
  fin((s, t) => Math.min(down(s) + 0.05 * smooth(0.5, 0.56, s) * smooth(0.6, 0.57, s) - t, s - 0.49, 0.61 - s, t), (s, t) => (s - t * 0.6) * 480)
  fin((s, t) => Math.min(down(s) + 0.055 * smooth(0.7, 0.75, s) * smooth(0.8, 0.765, s) - t, s - 0.69, 0.81 - s, t), (s, t) => (s - t * 0.5) * 480)
  art.layer((x, y, o) => {
    const [s, t] = loc(x, y)
    if (s < 0 || s > 0.94 - Math.abs(t) * 0.6) return false
    const a = up(s), b = down(s)
    if (t < a || t > b) return false
    const v = ((t - a) / (b - a)) * 2 - 1
    const bulge = Math.sqrt(Math.max(0, 1 - v * v))
    const n = fbm(s * 9 + seed, t * 16, 4)
    const head = smooth(0.2, 0.185, s + 0.35 * v * v * 0.12)
    // Спина тёмная, бок золотой, брюхо светлое
    let c = mix(hex('#4d2a10'), hex('#c9822c'), smooth(-0.95, -0.15, v + (n - 0.5) * 0.4))
    c = mix(c, hex('#f0c777'), smooth(0.2, 0.85, v + (n - 0.5) * 0.3))
    c = mix(c, hex('#c65a3a'), Math.exp(-(((v + 0.02) / 0.17) ** 2)) * 0.6 * smooth(0.12, 0.25, s))
    const S = s * 105, T = t * 105 + (Math.floor(S) % 2) * 0.5
    const sc = Math.hypot((S % 1) - 0.1, (((T % 1) + 1) % 1) - 0.5)
    const scale = head > 0.5 ? 0 : smooth(0.62, 0.5, sc) - 0.5
    c = mix(c, hex('#f7d58c'), Math.max(0, scale) * 0.22)
    // Пятнышки форели
    const [d, id] = cells(s * 38 + seed, t * 38)
    c = mix(c, hex('#24130a'), smooth(0.1 + id * 0.16, 0.04 + id * 0.12, d) * smooth(0.35, 0, v + (id - 0.5) * 0.5) * (id > 0.3 ? 0.85 : 0) * smooth(0.04, 0.09, s))
    o.h = bulge * len * 0.068 + scale * 0.9 + (n - 0.5) * 4
    o.gloss = 0.85
    // Жаберная крышка, рот, глаз
    const gill = Math.hypot((s - 0.115) / 0.082, (t - 0.006) / 0.098)
    const slit = Math.exp(-(((gill - 1) / 0.055) ** 2)) * (s > 0.12 ? 1 : 0)
    c = mix(c, hex('#2f170b'), slit * 0.8)
    o.h -= slit * 6
    if (s < 0.19) o.h += smooth(1.1, 0.7, gill) * 5
    const mouth = Math.exp(-(((t - 0.012 - s * 0.28) / 0.0035) ** 2)) * (s < 0.062 ? 1 : 0)
    c = mix(c, hex('#241009'), mouth * 0.9)
    o.h -= mouth * 4
    const eye = Math.hypot(s - 0.062, t + 0.014) * len
    if (eye < 15) {
      c = eye < 8.5 ? hex('#0c0806') : hex('#d9a64c')
      o.h += Math.sqrt(225 - eye * eye) * 0.6
      o.gloss = 1
    }
    o.c = c
    o.cov = clamp(Math.min(t - a, b - t, s) * len * art.q)
  }, layer)
}
