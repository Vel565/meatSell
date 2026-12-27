import { Art } from './canvas.mjs'
import { faces, log, skins, slice } from './meat.mjs'
import { curve, korejka, rope, sausage, shank, trout } from './shapes.mjs'

/* ---------- Каталог: продукт лежит, часть нарезана ---------- */

const still = (draw) => () => {
  const art = new Art(1.4, 1000, 800)
  draw(art)
  art.ground()
  return { art, trim: true }
}
/** Ряд ломтиков внахлёст */
const row = (art, { x, y, n, dx, dy = 12, a, b, thick = 15, face, skin, seed, ang = 0.1, spin = 0.4 }) => {
  for (let i = 0; i < n; i++)
    slice(art, { cx: x + i * dx, cy: y + i * dy, a, b, ang, thick, face, skin, seed: seed + i * 0.13, spin })
}
const board = ({ skin, face, R, L, ties, cord, seed, lump, n = 4 }) => still((art) => {
  log(art, { cx: 480, cy: 280, ang: 0.16, L, R, skin, face, ties, cord, seed, lump })
  row(art, { x: 380, y: 545, n, dx: R * 0.72, a: R * 0.98, b: R * 0.66, face, skin, seed })
})

/* ---------- Подвешенное: петля в верхней точке, посередине картинки ---------- */

const hang = (w, h, draw, size = Math.round(w * 0.9)) => () => {
  const art = new Art(1.4, w, h)
  draw(art, w / 2)
  return { art, size }
}
const loin = (raw) => hang(620, 760, (art, x) => {
  rope(art, [[x, 0], [x - 60, 150]])
  korejka(art, { x: 75, y: 130, w: 300, h: 540, d: 170, raw })
  rope(art, [[x, 0], [x + 26, 178]])
}, 900)

export const pictures = {
  'rulet-svinoy': board({ skin: skins.pork, face: faces.roll, R: 148, L: 620, ties: [-290, -215, -140, -65, 10, 85, 160], cord: -0.25, seed: 1 }),
  'rulet-kuriny': board({ skin: skins.chicken, face: faces.chicken, R: 132, L: 560, ties: [-240, -160, -80, 0, 80, 160], cord: -0.2, seed: 2 }),
  karbonat: board({ skin: skins.loin, face: faces.loin, R: 135, L: 640, seed: 3, lump: 0.22 }),
  govyadina: board({ skin: skins.beef, face: faces.beef, R: 150, L: 580, seed: 4, lump: 0.4 }),
  korejka: still((art) => {
    korejka(art, { x: 210, y: 70, w: 360, h: 330, d: 200, seed: 8 })
    row(art, { x: 350, y: 545, n: 4, dx: 108, a: 150, b: 105, face: faces.chop, skin: skins.loin, seed: 5, spin: 0 })
  }),
  svinina: still((art) => {
    shank(art, { cx: 500, cy: 270, ang: 0.16, k: 1.05, cut: true })
    row(art, { x: 370, y: 560, n: 4, dx: 104, a: 150, b: 100, face: faces.ham, skin: skins.pork, seed: 7 })
  }),
  kolbasa: still((art) => {
    const ring = curve(50, (t) => {
      const a = Math.PI * (1.1 + 0.95 * t)
      return [500 + 330 * Math.cos(a), 390 + 270 * Math.sin(a)]
    })
    sausage(art, ring, { R: 58 })
    log(art, { cx: 480, cy: 400, ang: 0.14, L: 380, R: 64, skin: skins.sausage, face: faces.sausage, seed: 5, lump: 0.04 })
    row(art, { x: 270, y: 600, n: 7, dx: 74, dy: 5, a: 84, b: 62, thick: 11, face: faces.sausage, skin: skins.sausage, seed: 9 })
  }),
  forel: still((art) => {
    trout(art, { cx: 500, cy: 250, len: 900, ang: 0.05 })
    row(art, { x: 330, y: 520, n: 5, dx: 88, dy: 8, a: 128, b: 74, thick: 9, face: faces.fish, skin: skins.trout, seed: 3, ang: -0.25, spin: 0 })
  }),

  'hang/rulet': hang(360, 860, (art, x) => {
    rope(art, [[x, 0], [x, 190]])
    log(art, { cx: x, cy: 480, ang: Math.PI / 2, L: 610, R: 140, skin: skins.pork, face: faces.roll, ties: [-245, -165, -85, -5, 75, 155], cord: 0.2, seed: 1 })
  }),
  'hang/kolbasa': hang(520, 720, (art, x) => {
    const pts = curve(50, (t) => {
      const a = Math.PI * (1.1 - 1.2 * t)
      return [x + 185 * Math.cos(a), 460 + 185 * Math.sin(a) * (Math.sin(a) < 0 ? 2.1 : 1)]
    })
    rope(art, [[x, 0], pts[0]])
    rope(art, [[x, 0], pts[50]])
    sausage(art, pts, { R: 50 })
  }),
  'hang/forel': hang(340, 1080, (art, x) => {
    trout(art, { cx: x, cy: 620, len: 880, ang: Math.PI / 2 })
    rope(art, [[x, 0], [x - 34, 292]])
    rope(art, [[x, 0], [x + 40, 288]])
  }),
  'hang/rulka': hang(440, 800, (art, x) => {
    shank(art, { cx: x, cy: 480, ang: -Math.PI / 2, k: 1.05 })
    rope(art, [[x, 0], [x - 30, 188], [x + 30, 196], [x, 0]])
  }),
  'hang/kolbaski': hang(330, 800, (art, x) => {
    for (const [k, len] of [[-1, 560], [1, 520], [0.05, 600]]) {
      const pts = curve(30, (t) => [x + k * (20 + 88 * Math.sin(t * 2.4)), 130 + len * t])
      rope(art, [[x, 0], pts[0]], 4)
      sausage(art, pts, { R: 30, seed: 3 + k })
    }
  }),
  'hang/korejka': loin(false),
  'hang/korejka-raw': loin(true)
}
