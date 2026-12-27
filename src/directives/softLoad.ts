import type { Directive } from 'vue'
import { reducedMotion } from '@/directives/reveal'

/** v-soft-load на <img>: снимок проявляется, когда загрузился, а не выскакивает рывком */
export const vSoftLoad: Directive<HTMLImageElement> = {
  mounted(el) {
    if (el.complete || reducedMotion()) return
    el.dataset.load = 'wait'
    const onLoad = () => {
      el.dataset.load = 'in'
    }
    el.addEventListener('load', onLoad, { once: true })
    // Не загрузился — показываем подпись alt
    el.addEventListener('error', onLoad, { once: true })
    const onEnd = (e: AnimationEvent) => {
      if (e.animationName !== 'soft-load') return
      el.removeEventListener('animationend', onEnd)
      delete el.dataset.load
    }
    el.addEventListener('animationend', onEnd)
  }
}

declare module 'vue' {
  interface ComponentCustomProperties {
    vSoftLoad: typeof vSoftLoad
  }
}
