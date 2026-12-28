import { onBeforeUnmount, onMounted, type Ref } from 'vue'
import { useIntersectionObserver, usePreferredReducedMotion } from '@vueuse/core'

interface Bob {
  el: HTMLElement
  angle: number
  speed: number
  /** Толчок, который ещё не передан: тяжёлый кусок разгоняется не мгновенно */
  push: number
  /** Собственная частота, рад/с: чем длиннее шпагат, тем медленнее качается */
  pace: number
  phase: number
}

/** Трение воздуха, 1/с: размах спадает вдвое примерно за 4 секунды */
const DAMPING = 0.35
/** Размах от одного сильного толчка, рад */
const REACH = 0.15
/** Дальше этого угла курсор уже не отклоняет, рад */
const LIMIT = 0.22
/** Как быстро толчок переходит в движение, 1/с */
const YIELD = 9
/** Путь курсора по куску, за который тот почти догоняет курсор, px */
const GRIP = 60

/**
 * Маятники: элементы с [data-swing] внутри root качаются на шпагате.
 * В покое их чуть двигает сквозняк, курсор или палец мягко толкает тот, которого коснулся.
 */
export function useSwing(root: Ref<HTMLElement | null>) {
  const motion = usePreferredReducedMotion()
  let bobs: Bob[] = []
  let frame = 0
  let last = 0
  let visible = false
  let px = 0
  let moved = 0

  function step(now: number) {
    frame = 0
    const dt = Math.min(0.033, (now - last) / 1000)
    last = now
    for (const b of bobs) {
      const given = b.push * (1 - Math.exp(-YIELD * dt))
      b.push -= given
      b.speed += given
      const breeze = Math.sin(now * 0.0006 + b.phase) * 0.05
      b.speed += (-b.pace * b.pace * Math.sin(b.angle) - DAMPING * b.speed + breeze) * dt
      b.angle += b.speed * dt
      b.el.style.transform = `rotate(${b.angle}rad)`
    }
    if (visible) next()
  }
  const next = () => {
    if (!frame && motion.value !== 'reduce') frame = requestAnimationFrame(step)
  }

  function onMove(e: PointerEvent) {
    const dx = e.clientX - px
    const pause = e.timeStamp - moved
    px = e.clientX
    moved = e.timeStamp
    // После паузы курсор мог войти с другого края: такой скачок — не толчок
    if (!visible || !dx || pause > 120) return
    const velocity = dx / Math.max(0.004, pause / 1000)
    // Курсор вправо — низ вправо, а это поворот против часовой стрелки
    const side = -Math.sign(dx)
    for (const b of bobs) {
      const box = b.el.getBoundingClientRect()
      if (e.clientX < box.left || e.clientX > box.right || e.clientY > box.bottom) continue
      const arm = Math.max(1, e.clientY - box.top)
      // Чем сильнее кусок уже отклонён, тем слабее толчок: останавливает его вес, а не упор
      const room = Math.max(0, Math.min(1, 1 - (b.angle * side) / LIMIT))
      const target = Math.min(Math.abs(velocity) / arm, REACH * b.pace) * room
      const lack = target - (b.speed + b.push) * side
      // Кусок и так летит в ту же сторону быстрее — не тормозим
      if (lack <= 0) continue
      // Чем ниже точки подвеса, тем легче толкнуть
      const lever = Math.max(0.1, arm / box.height)
      b.push += side * lack * (1 - Math.exp((-Math.abs(dx) * lever) / GRIP))
    }
  }

  onMounted(() => {
    bobs = [...(root.value?.querySelectorAll<HTMLElement>('[data-swing]') ?? [])].map((el, i) => ({
      el,
      angle: 0,
      speed: 0,
      push: 0,
      pace: Number(el.dataset.swing) || 1.8,
      phase: i * 1.7
    }))
    window.addEventListener('pointermove', onMove, { passive: true })
  })
  useIntersectionObserver(root, ([entry]) => {
    visible = entry.isIntersecting
    if (visible) next()
  })
  onBeforeUnmount(() => {
    cancelAnimationFrame(frame)
    window.removeEventListener('pointermove', onMove)
  })
}
