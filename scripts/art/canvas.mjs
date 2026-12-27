/* eslint-env node */
/**
 * Маленький «художник»: каждый слой задаёт для точки высоту и цвет,
 * а свет, блик и тень от слоя на то, что лежит под ним, считаются здесь.
 * Рисуем в координатах 1000×1000, q — сколько пикселей в одной единице.
 */
export const clamp = (v, a = 0, b = 1) => (v < a ? a : v > b ? b : v)
export const lerp = (a, b, t) => a + (b - a) * t
export const smooth = (a, b, v) => {
  const t = clamp((v - a) / (b - a))
  return t * t * (3 - 2 * t)
}
export const hex = (s) => [1, 3, 5].map((i) => (parseInt(s.slice(i, i + 2), 16) / 255) ** 2.2)
export const mix = (a, b, t) => [lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t)]

const hash = (x, y) => {
  let h = Math.imul(x, 374761393) + Math.imul(y, 668265263)
  h = Math.imul(h ^ (h >>> 13), 1274126177)
  return ((h ^ (h >>> 16)) >>> 0) / 4294967296
}
export const noise = (x, y) => {
  const xi = Math.floor(x), yi = Math.floor(y)
  const u = x - xi, v = y - yi
  const a = u * u * (3 - 2 * u), b = v * v * (3 - 2 * v)
  return lerp(lerp(hash(xi, yi), hash(xi + 1, yi), a), lerp(hash(xi, yi + 1), hash(xi + 1, yi + 1), a), b)
}
/** Сумма октав шума, 0…1 */
export const fbm = (x, y, oct = 4) => {
  let s = 0, a = 0.5, n = 0
  for (let i = 0; i < oct; i++) {
    s += a * noise(x, y)
    n += a
    a *= 0.5
    const t = x * 1.6 - y * 1.2 + 17.3
    y = x * 1.2 + y * 1.6 + 5.1
    x = t
  }
  return s / n
}
/** Ячейки: расстояние до ближайшей точки и её номер — кусочки шпика в колбасе */
export const cells = (x, y) => {
  let best = 9, id = 0
  const xi = Math.floor(x), yi = Math.floor(y)
  for (let j = -1; j <= 1; j++)
    for (let i = -1; i <= 1; i++) {
      const cx = xi + i, cy = yi + j
      const d = Math.hypot(cx + hash(cx, cy) - x, cy + hash(cy + 91, cx) - y)
      if (d < best) { best = d; id = hash(cx + 7, cy + 13) }
    }
  return [best, id]
}

const norm = (v) => { const l = Math.hypot(...v); return v.map((c) => c / l) }
const KEY = norm([-0.5, -0.62, 0.6])
const RIM = norm([0.9, 0.1, 0.2])
const HALF = norm([KEY[0], KEY[1], KEY[2] + 1])

/** Размытие карты в три прохода «коробкой» — почти гауссово */
function blur(src, w, h, r) {
  let a = src, b = new Float32Array(src.length)
  const run = (inp, out, n, m, step, line) => {
    for (let j = 0; j < m; j++) {
      let s = 0
      const o = j * line
      for (let i = -r; i <= r; i++) s += inp[o + clamp(i, 0, n - 1) * step]
      for (let i = 0; i < n; i++) {
        out[o + i * step] = s / (2 * r + 1)
        s += inp[o + Math.min(n - 1, i + r + 1) * step] - inp[o + Math.max(0, i - r) * step]
      }
    }
  }
  for (let k = 0; k < 3; k++) {
    run(a, b, w, h, 1, w)
    if (k === 0) a = new Float32Array(src.length)
    run(b, a, h, w, w, 1)
  }
  return a
}

export class Art {
  constructor(q = 1.4, w = 1000, h = 1000) {
    this.q = q
    this.w = Math.round(w * q)
    this.h = Math.round(h * q)
    this.rgb = new Float32Array(this.w * this.h * 3)
    this.a = new Float32Array(this.w * this.h)
  }

  /** paint(x, y, o) → false, если точка вне слоя; иначе заполняет o: h, c, gloss, cov, soft */
  layer(paint, { shadow = 0.5, sx = 10, sy = 16, sb = 14, bump = 1 } = {}) {
    const { w, h, q, rgb, a } = this
    const H = new Float32Array(w * h).fill(NaN)
    const C = new Float32Array(w * h * 3)
    const G = new Float32Array(w * h), A = new Float32Array(w * h), S = new Float32Array(w * h)
    const o = {}
    for (let y = 0, i = 0; y < h; y++)
      for (let x = 0; x < w; x++, i++) {
        o.h = 0; o.gloss = 0.3; o.cov = 1; o.soft = 0.25; o.c = null
        if (paint(x / q, y / q, o) === false || !o.c || o.cov <= 0) continue
        H[i] = o.h; G[i] = o.gloss; A[i] = clamp(o.cov); S[i] = o.soft
        C[i * 3] = o.c[0]; C[i * 3 + 1] = o.c[1]; C[i * 3 + 2] = o.c[2]
      }
    if (shadow) {
      const m = blur(A, w, h, Math.max(1, Math.round((sb * q) / 2)))
      const dx = Math.round(sx * q), dy = Math.round(sy * q)
      for (let y = dy; y < h; y++)
        for (let x = dx; x < w; x++) {
          const i = y * w + x
          if (!a[i]) continue
          const k = 1 - shadow * m[i - dy * w - dx]
          rgb[i * 3] *= k; rgb[i * 3 + 1] *= k * 0.98 + 0.02 * k * k; rgb[i * 3 + 2] *= k
        }
    }
    const at = (i, d) => (Number.isNaN(H[i]) ? d : H[i])
    for (let y = 1; y < h - 1; y++)
      for (let x = 1; x < w - 1; x++) {
        const i = y * w + x
        if (!A[i]) continue
        const c = H[i]
        const gx = ((at(i + 1, c) - at(i - 1, c)) * q * bump) / 2
        const gy = ((at(i + w, c) - at(i - w, c)) * q * bump) / 2
        const l = 1 / Math.hypot(gx, gy, 1)
        const nx = -gx * l, ny = -gy * l, nz = l
        const s = S[i]
        const key = Math.max(0, (nx * KEY[0] + ny * KEY[1] + nz * KEY[2] + s) / (1 + s))
        const rim = Math.max(0, nx * RIM[0] + ny * RIM[1] + nz * RIM[2]) ** 1.5
        const sky = 0.5 - ny * 0.5
        const hl = Math.max(0, nx * HALF[0] + ny * HALF[1] + nz * HALF[2])
        const sp = G[i] * (hl ** 70 * 0.85 + hl ** 14 * 0.16)
        const al = A[i]
        const lit = [1.42 * key + 0.17 * sky + 0.16 + 0.26 * rim, 1.33 * key + 0.18 * sky + 0.15 + 0.34 * rim, 1.18 * key + 0.21 * sky + 0.16 + 0.42 * rim]
        for (let k = 0; k < 3; k++) {
          const v = C[i * 3 + k] * lit[k] + sp * (1 - k * 0.06) + rim * 0.02 * k
          rgb[i * 3 + k] = lerp(rgb[i * 3 + k] * (a[i] ? 1 : 0), v, a[i] ? al : 1)
        }
        a[i] = al + a[i] * (1 - al)
      }
  }

  /** Мягкая тень на столе под всем, что уже нарисовано */
  ground({ dy = 26, r = 26, op = 0.5, tint = [0.012, 0.025, 0.035] } = {}) {
    const { w, h, q, rgb, a } = this
    const near = blur(a, w, h, Math.round((r * q) / 2)), far = blur(a, w, h, Math.round(r * q * 1.5))
    const d = Math.round(dy * q)
    for (let y = h - 1; y >= 0; y--)
      for (let x = 0; x < w; x++) {
        const i = y * w + x
        const j = Math.max(0, y - d) * w + x
        const s = op * clamp(near[j] * 0.75 + far[j] * 0.45)
        const al = a[i], out = al + s * (1 - al)
        if (out <= 0) continue
        for (let k = 0; k < 3; k++) rgb[i * 3 + k] = (rgb[i * 3 + k] * al + tint[k] * s * (1 - al)) / out
        a[i] = out
      }
  }

  toRaw() {
    const { w, h, rgb, a } = this
    const out = Buffer.alloc(w * h * 4)
    for (let i = 0; i < w * h; i++) {
      for (let k = 0; k < 3; k++) {
        const v = Math.max(0, rgb[i * 3 + k])
        const t = v < 0.7 ? v : 0.7 + 0.3 * (1 - Math.exp(-(v - 0.7) / 0.3))
        out[i * 4 + k] = Math.round(255 * clamp(t) ** (1 / 2.2))
      }
      out[i * 4 + 3] = Math.round(255 * clamp(a[i]))
    }
    return { data: out, info: { width: w, height: h, channels: 4 } }
  }
}
