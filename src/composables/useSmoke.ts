import { onBeforeUnmount, onMounted, type Ref } from 'vue'
import { useIntersectionObserver, usePreferredReducedMotion } from '@vueuse/core'

const VERTEX = `attribute vec2 p; void main(){ gl_Position = vec4(p, 0., 1.); }`

/** Дым: шум, слегка искривлённый другим шумом, медленно поднимается вверх */
const FRAGMENT = `
precision highp float;
uniform vec2 size; uniform float time, density;
float hash(vec2 p){ p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
float noise(vec2 p){
  vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f);
  return mix(mix(hash(i), hash(i + vec2(1,0)), f.x), mix(hash(i + vec2(0,1)), hash(i + vec2(1,1)), f.x), f.y);
}
float fbm(vec2 p){
  float s = 0., a = .5;
  for (int i = 0; i < 5; i++) { s += a * noise(p); p = mat2(1.6, 1.2, -1.2, 1.6) * p; a *= .5; }
  return s;
}
void main(){
  vec2 uv = gl_FragCoord.xy / size;
  vec2 p = vec2(uv.x * size.x / size.y, uv.y) * 1.25;
  float t = time * .05;
  vec2 q = vec2(fbm(p + vec2(0., -t)), fbm(p + vec2(5.2, 1.3 - t * .8)));
  float f = fbm(vec2(p.x * 1.1, p.y * .75) + 1.5 * q + vec2(0., -t * 1.6));
  float a = smoothstep(.66 - density * .34, 1.02 - density * .34, f + q.x * .22);
  a *= smoothstep(-.12, .3, uv.y) * density;
  gl_FragColor = vec4(mix(vec3(.8, .855, .885), vec3(.97, .98, .985), f) * a, a);
}`

/** Рисует дым в canvas, пока он виден. density 0…1 можно менять на ходу */
export function useSmoke(canvas: Ref<HTMLCanvasElement | null>, density: () => number) {
  const motion = usePreferredReducedMotion()
  let gl: WebGLRenderingContext | null = null
  let frame = 0
  let visible = false
  let clock = 20
  let last = 0
  const places: Record<string, WebGLUniformLocation | null> = {}

  function start() {
    const el = canvas.value
    gl = el?.getContext('webgl', { premultipliedAlpha: true, antialias: false, powerPreference: 'low-power' }) ?? null
    if (!gl) return
    const program = gl.createProgram()!
    for (const [type, source] of [
      [gl.VERTEX_SHADER, VERTEX],
      [gl.FRAGMENT_SHADER, FRAGMENT]
    ] as const) {
      const shader = gl.createShader(type)!
      gl.shaderSource(shader, source)
      gl.compileShader(shader)
      gl.attachShader(program, shader)
    }
    gl.linkProgram(program)
    // Без шейдера страница остаётся на обычном градиенте
    if (!gl.getProgramParameter(program, gl.LINK_STATUS)) return (gl = null)
    gl.useProgram(program)
    gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer())
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW)
    const p = gl.getAttribLocation(program, 'p')
    gl.enableVertexAttribArray(p)
    gl.vertexAttribPointer(p, 2, gl.FLOAT, false, 0, 0)
    for (const name of ['size', 'time', 'density']) places[name] = gl.getUniformLocation(program, name)
  }

  /** Дым мягкий, поэтому считаем его в пониженном разрешении — так легче телефону */
  function fit() {
    const el = canvas.value
    if (!el || !gl) return
    const k = Math.min(0.6, 760 / Math.max(1, el.clientWidth))
    const w = Math.max(1, Math.round(el.clientWidth * k))
    const h = Math.max(1, Math.round(el.clientHeight * k))
    if (el.width === w && el.height === h) return
    el.width = w
    el.height = h
    gl.viewport(0, 0, w, h)
  }

  function draw(now: number) {
    frame = 0
    if (!gl || !canvas.value) return
    clock += Math.min(0.05, (now - last) / 1000)
    last = now
    fit()
    gl.uniform2f(places.size, canvas.value.width, canvas.value.height)
    gl.uniform1f(places.time, clock)
    gl.uniform1f(places.density, density())
    gl.drawArrays(gl.TRIANGLES, 0, 3)
    if (visible && motion.value !== 'reduce') next()
  }
  const next = () => {
    if (!frame) frame = requestAnimationFrame(draw)
  }

  onMounted(start)
  useIntersectionObserver(canvas, ([entry]) => {
    visible = entry.isIntersecting
    if (visible) next()
  })
  onBeforeUnmount(() => {
    cancelAnimationFrame(frame)
    gl?.getExtension('WEBGL_lose_context')?.loseContext()
  })
}
