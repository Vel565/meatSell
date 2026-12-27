import type { Directive } from 'vue'

/**
 * v-reveal: блок плавно всплывает, когда впервые заходит на экран.
 * Блоки, показавшиеся одновременно, появляются по очереди (лесенкой).
 * v-reveal.fade — только проявление, без подъёма: для фонов на всю секцию.
 * Состояние хранится в data-reveal, а не в классе: класс Vue затёр бы при обновлении :class.
 * При «уменьшить движение» в системе ничего не делает.
 */
const STEP = 90
const MAX_STEPS = 6

export const reducedMotion = () => window.matchMedia('(prefers-reduced-motion: reduce)').matches

let observer: IntersectionObserver | null = null

function show(el: HTMLElement, delay: number) {
  el.style.setProperty('--reveal-delay', `${delay}ms`)
  el.dataset.reveal = 'in'
  // После анимации всё снимаем, чтобы она не мешала hover-эффектам
  const onEnd = (e: AnimationEvent) => {
    // Событие всплывает и от анимаций внутри блока
    if (e.target !== el) return
    el.removeEventListener('animationend', onEnd)
    delete el.dataset.reveal
    el.style.removeProperty('--reveal-delay')
  }
  el.addEventListener('animationend', onEnd)
}

function getObserver() {
  observer ??= new IntersectionObserver(
    (entries) => {
      let n = 0
      for (const entry of entries) {
        if (!entry.isIntersecting) continue
        const el = entry.target as HTMLElement
        observer!.unobserve(el)
        // Блок проскочили (переход по ссылке в меню) — он уже выше экрана, показываем сразу
        if (entry.boundingClientRect.bottom <= 0) delete el.dataset.reveal
        else show(el, Math.min(n++, MAX_STEPS) * STEP)
      }
    },
    // Снизу ждём, пока блок зайдёт на экран на 80px, иначе анимация пройдёт незаметно.
    // Сверху запас, чтобы сработали и проскоченные блоки
    { rootMargin: '100000px 0px -80px 0px' }
  )
  return observer
}

export const vReveal: Directive<HTMLElement, undefined, 'fade'> = {
  mounted(el, { modifiers }) {
    if (reducedMotion() || typeof IntersectionObserver === 'undefined') return
    if (modifiers.fade) el.dataset.revealFade = ''
    el.dataset.reveal = 'wait'
    getObserver().observe(el)
  },
  beforeUnmount(el) {
    observer?.unobserve(el)
  }
}

declare module 'vue' {
  interface ComponentCustomProperties {
    vReveal: typeof vReveal
  }
}
