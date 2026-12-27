import { onBeforeUnmount, onMounted, type Ref } from 'vue'
import { useIntersectionObserver, usePreferredReducedMotion } from '@vueuse/core'

interface Bob {
  el: HTMLElement
  angle: number
  speed: number
  /** Собственная частота, рад/с: чем длиннее шпагат, тем медленнее качается */
  pace: number
  phase: number
}

const DAMPING = 0.9
const LIMIT = 0.2
/** Самый сильный толчок за одно движение курсора */
const PUSH = 0.05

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
      const breeze = Math.sin(now * 0.0006 + b.phase) * 0.05
      b.speed += (-b.pace * b.pace * Math.sin(b.angle) - DAMPING * b.speed + breeze) * dt
      b.angle = Math.max(-LIMIT, Math.min(LIMIT, b.angle + b.speed * dt))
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
    if (!visible || pause > 120) return
    for (const b of bobs) {
      const box = b.el.getBoundingClientRect()
      if (e.clientX < box.left || e.clientX > box.right || e.clientY > box.bottom) continue
      // Чем ниже точки подвеса, тем легче толкнуть
      const lever = Math.max(0.1, (e.clientY - box.top) / box.height)
      b.speed -= Math.max(-PUSH, Math.min(PUSH, dx * 0.004)) * lever
    }
  }

  onMounted(() => {
    bobs = [...(root.value?.querySelectorAll<HTMLElement>('[data-swing]') ?? [])].map((el, i) => ({
      el,
      angle: 0,
      speed: 0,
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
