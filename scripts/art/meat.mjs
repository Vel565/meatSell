/** Общие части: корочка, срезы, «батон» (рулет, карбонат, говядина), ломтики, шпагат */
import { cells, clamp, fbm, hex, mix, noise, smooth } from './canvas.mjs'

const CREAM = hex('#e9d6b4'), ROPE = hex('#a98558')
export const twine = (along, across, w, o, base) => {
  const k = 0.5 + 0.5 * Math.sin((along + across * 1.4) * 0.62)
  o.c = mix(ROPE, CREAM, 0.35 + 0.65 * k)
  o.h = base + Math.sqrt(Math.max(0, w * w - across * across)) * 1.1 + k * 1.2
  o.gloss = 0.02
  o.soft = 0.3
}

/** Копчёная корочка: светлые и тёмные пятна вдоль волокон */
export const skins = {
  pork: { lo: hex('#6e2a12'), mid: hex('#b4581f'), hi: hex('#e39a3f'), gloss: 0.62 },
  chicken: { lo: hex('#9a4d17'), mid: hex('#d58a2e'), hi: hex('#f3c266'), gloss: 0.6 },
  loin: { lo: hex('#7a3514'), mid: hex('#c06d29'), hi: hex('#eeb254'), gloss: 0.6 },
  beef: { lo: hex('#1f0d09'), mid: hex('#4a1e12'), hi: hex('#8a4021'), gloss: 0.6 },
  sausage: { lo: hex('#54160d'), mid: hex('#8f2f18'), hi: hex('#c65a2a'), gloss: 0.8 },
  trout: { lo: hex('#6b3b14'), mid: hex('#c08030'), hi: hex('#ecc06a'), gloss: 0.7 },
  raw: { lo: hex('#c98a80'), mid: hex('#e3b0a4'), hi: hex('#f4dcd0'), gloss: 0.3 }
}
export const crust = (skin, u, v, o, dark = 0) => {
  const n = fbm(u, v, 5), f = fbm(u * 5, v * 5 + 9, 3)
  const t = clamp(n * 1.5 - 0.22 + (f - 0.5) * 0.35 - dark)
  o.c = t < 0.5 ? mix(skin.lo, skin.mid, t * 2) : mix(skin.mid, skin.hi, t * 2 - 1)
  o.gloss = skin.gloss * (0.35 + 0.9 * f)
}

const FAT = hex('#f6e3cf'), FAT2 = hex('#efc9ab')
/** Срезы: u, v внутри единичного круга */
export const faces = {
  roll(u, v, o, seed, skin) {
    const r = Math.hypot(u, v), a = Math.atan2(v, u) / (2 * Math.PI)
    const w = (fbm(u * 3 + seed, v * 3, 3) - 0.5) * 0.55
    const p = r * 2.7 - a + w
    const d = Math.abs(p - Math.round(p))
    const n = fbm(u * 7 + seed, v * 7, 4), grain = noise(u * 46 + n * 12, v * 46)
    o.c = mix(hex('#c65a4b'), hex('#ee9c86'), clamp(n * 1.3 - 0.15 + (grain - 0.5) * 0.3))
    const width = 0.05 + 0.1 * fbm(u * 5 + 40, v * 5 + seed, 2)
    const fat = smooth(width + 0.04, width * 0.5, d) * smooth(0.1, 0.24, r)
    o.c = mix(o.c, mix(FAT2, FAT, n), fat * 0.92)
    o.h = fat * 1.6 + n * 3
    rim(r, o, skin, 0.92, u, v)
  },
  chicken(u, v, o, seed, skin) {
    const r = Math.hypot(u, v), a = Math.atan2(v, u) / (2 * Math.PI)
    const w = (fbm(u * 2.6 + seed, v * 2.6, 3) - 0.5) * 0.8
    const p = r * 2.1 - a + w, d = Math.abs(p - Math.round(p))
    const n = fbm(u * 6 + seed, v * 6, 4), grain = noise(u * 40 + n * 14, v * 40)
    o.c = mix(hex('#e3a688'), hex('#f9dcc0'), clamp(n * 1.4 - 0.2 + (grain - 0.5) * 0.25))
    const seam = smooth(0.07, 0.015, d) * smooth(0.08, 0.25, r)
    o.c = mix(o.c, hex('#b96a43'), seam * 0.75)
    o.h = n * 3 - seam * 2
    rim(r, o, skin, 0.93, u, v)
  },
  loin(u, v, o, seed, skin) {
    const r = Math.hypot(u, v)
    const n = fbm(u * 4 + seed, v * 4, 4), grain = noise(u * 50 + n * 16, v * 38)
    o.c = mix(hex('#d9786a'), hex('#f4b5a0'), clamp(n * 1.3 - 0.15 + (grain - 0.5) * 0.28))
    const vein = smooth(0.045, 0.0, Math.abs(fbm(u * 2.4 + seed + 7, v * 2.4, 3) - 0.5)) * 0.4
    o.c = mix(o.c, FAT, vein)
    const edge = 0.79 + 0.05 * Math.sin(u * 3 + seed) + (n - 0.5) * 0.1
    const top = smooth(-0.15, -0.45, v + u * 0.25)
    const fat = smooth(edge - 0.02, edge + 0.02, r) * top
    o.c = mix(o.c, mix(FAT2, FAT, n + 0.2), fat)
    o.h = n * 2.5 + fat * 2
    rim(r, o, skin, 0.94, u, v)
  },
  beef(u, v, o, seed, skin) {
    const r = Math.hypot(u, v)
    const n = fbm(u * 5 + seed, v * 5, 4)
    const g = fbm(u * 5 + seed, (v + u * 0.3) * 26, 3)
    o.c = mix(hex('#7a2f25'), hex('#b05a48'), clamp(g * 1.1 - 0.1 + (n - 0.5) * 0.6))
    const ring = smooth(0.66, 0.8, r + (n - 0.5) * 0.12)
    o.c = mix(o.c, hex('#c23a3a'), ring * 0.6)
    const vein = smooth(0.04, 0, Math.abs(fbm(u * 2 + seed, v * 3.4, 3) - 0.52)) * 0.5
    o.c = mix(o.c, hex('#e8bfa0'), vein)
    o.h = g * 1.6
    rim(r, o, skin, 0.9, u, v)
  },
  /** Корейка на косточке: мясо, полоса сала и ребро сбоку */
  chop(u, v, o, seed, skin) {
    faces.loin(u, v, o, seed, skin)
    const e = Math.hypot((u - 0.62) / 0.13, (v - 0.25) / 0.42) + (fbm(u * 5, v * 5) - 0.5) * 0.3
    if (e < 1) {
      o.c = mix(hex('#c98a70'), hex('#f1dfc3'), smooth(0.35, 0.75, e))
      o.h += (1 - e) * 5
    }
  },
  /** Окорок с круглой косточкой */
  ham(u, v, o, seed, skin) {
    faces.loin(u, v, o, seed, skin)
    const e = Math.hypot(u - 0.14, v - 0.1)
    if (e < 0.19) {
      o.c = mix(hex('#b06a56'), hex('#f3e4c9'), smooth(0.09, 0.13, e))
      o.h += 3
    }
  },
  /** Филе форели: дуги прослоек */
  fish(u, v, o, seed, skin) {
    const n = fbm(u * 4 + seed, v * 4, 4)
    o.c = mix(hex('#e2703c'), hex('#f8a873'), clamp(n * 1.4 - 0.2))
    const p = u * 4.2 + Math.abs(v - 0.05) * 2.6 + (n - 0.5) * 0.5
    const d = Math.abs(p - Math.round(p))
    o.c = mix(o.c, hex('#fbdcc0'), smooth(0.13, 0.04, d) * 0.8)
    o.h = n * 4 - smooth(0.12, 0, d) * 2
    rim(Math.hypot(u, v), o, skin, 0.95, u, v)
    o.gloss = 0.8
  },
  sausage(u, v, o, seed, skin) {
    const r = Math.hypot(u, v)
    const [d, id] = cells(u * 5.2 + seed + fbm(u * 6, v * 6, 2) * 0.7, v * 5.2)
    const n = fbm(u * 9 + seed, v * 9, 3)
    o.c = mix(hex('#8d2a20'), hex('#cc5a46'), clamp(n * 1.4 - 0.2 + (id - 0.5) * 0.4))
    const size = 0.16 + 0.24 * id
    const fat = id > 0.42 ? smooth(size + 0.05, size - 0.03, d) : 0
    o.c = mix(o.c, mix(FAT2, FAT, n), fat * 0.95)
    o.h = fat * 2 + n * 3
    rim(r, o, skin, 0.93, u, v)
  }
}
function rim(r, o, skin, from, u, v) {
  const k = smooth(from - 0.015, from + 0.02, r + (noise(u * 9, v * 9) - 0.5) * 0.04)
  o.c = mix(o.c, mix(skin.lo, skin.mid, 0.45), k)
  o.gloss = 0.5
  o.soft = 0.55
}

const FORE = 0.4
/** Лежащий или висящий «батон». cut — торец срезан и повёрнут к зрителю */
export function log(art, { cx, cy, ang = 0, L, R, skin, face, ties = [], tw = 5.5, cord = null, cut = true, seed = 1, lump = 0.12, pinch = 0.1, layer }) {
  const ca = Math.cos(ang), sa = Math.sin(ang), half = L / 2
  art.layer((x, y, o) => {
    const dx = x - cx, dy = y - cy
    const s = dx * ca + dy * sa, t = -dx * sa + dy * ca
    if (Math.abs(t) > R * 1.25 || Math.abs(s) > half + R) return false
    const calm = cut ? smooth(half, half - R * 0.8, s) : 1
    let re = R * (0.985 + calm * lump * (fbm(s * 0.011 + seed * 9, seed + t * 0.004, 2) - 0.5))
    const ring = s + (cut ? FORE : 0.12) * Math.sqrt(Math.max(0, R * R - t * t))
    let near = 1e3
    for (const p of ties) { const d = ring - p; if (Math.abs(d) < Math.abs(near)) near = d }
    if (ties.length) re *= 1 - pinch * Math.exp(-((near / 13) ** 2)) + pinch * 0.35
    const E = R * 0.8
    const over = (v) => (v > half - E ? Math.sqrt(Math.max(0, 1 - ((v - half + E) / E) ** 2)) ** 0.75 : 1)
    re *= over(-s) * (cut ? 1 : over(s))
    if (cut && s > half) return false
    const k = re * re - t * t
    if (k <= 0) return false
    const base = Math.sqrt(k)
    o.cov = clamp((re - Math.abs(t)) * art.q)
    if (ties.length && Math.abs(near) < tw) return twine(t, near, tw, o, base)
    if (cord !== null) {
      const c = t - cord * R - Math.sin(s * 0.05) * 3
      if (Math.abs(c) < tw) return twine(s, c, tw, o, base)
    }
    const dent = ties.length ? Math.exp(-((near / 16) ** 2)) * 0.28 : 0
    crust(skin, s * 0.013 + seed * 5, t * 0.02 + seed, o, dent)
    o.h = base * 0.95 + (fbm(s * 0.05, t * 0.07 + seed, 4) - 0.5) * R * 0.09
  }, layer)
  if (cut) {
    const ex = cx + ca * half, ey = cy + sa * half
    slice(art, { cx: ex, cy: ey, a: R * FORE, b: R * 0.99, ang, thick: 0, face, skin, seed }, { shadow: 0 })
  }
}

/** Ломтик: эллипс среза и кромка-корочка под ним */
export function slice(art, { cx, cy, a, b, ang = 0, thick = 14, face, skin, seed = 1, spin = 0 }, layer) {
  const ca = Math.cos(ang), sa = Math.sin(ang), cs = Math.cos(spin), ss = Math.sin(spin)
  const at = (x, y) => {
    const dx = x - cx, dy = y - cy
    const u = (dx * ca + dy * sa) / a, v = (-dx * sa + dy * ca) / b
    const wob = !thick ? 1 : 1 + 0.05 * Math.sin(Math.atan2(v, u) * 3 + seed) + 0.03 * Math.sin(Math.atan2(v, u) * 5 + seed * 3)
    return [u / wob, v / wob]
  }
  art.layer((x, y, o) => {
    if (Math.abs(x - cx) > 420 || Math.abs(y - cy) > 420) return false
    const [u, v] = at(x, y), r = Math.hypot(u, v)
    const px = Math.min(a, b) * art.q
    if (r < 1) {
      face(u * cs - v * ss, u * ss + v * cs, o, seed * 3.7, skin)
      o.h += thick
      o.cov = thick ? 1 : clamp((1 - r) * px)
      return
    }
    if (!thick) return false
    for (let k = 2; k <= thick; k += 2) {
      const [p, q] = at(x, y - k)
      const e = Math.hypot(p, q)
      if (e < 1) {
        crust(skin, x * 0.02 + seed, y * 0.05, o, 0.05)
        o.h = thick - k * 1.1
        o.cov = clamp((1 - e) * px + (k < thick - 2 ? 1 : 0))
        return
      }
    }
    return false
  }, { shadow: 0.55, sx: 5, sy: 9, sb: 9, ...layer })
}
