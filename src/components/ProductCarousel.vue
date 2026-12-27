<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useElementSize, usePreferredReducedMotion } from '@vueuse/core'
import { Check, MessageCircle } from 'lucide-vue-next'
import MoreCard from '@/components/MoreCard.vue'
import ProductImage from '@/components/ProductImage.vue'
import ProductSlide from '@/components/ProductSlide.vue'
import type { Product } from '@/data/products'
import { useCartStore } from '@/stores/cart'

/**
 * Каталог на телефоне: карточки листаются пальцем, соседние отворачиваются в глубину.
 * По мотивам Carousel (tilt) с vue-bits.dev, но на обычной прокрутке: инерция и вертикальный жест — системные.
 */
const props = defineProps<{ products: Product[] }>()
const cart = useCartStore()
const motion = usePreferredReducedMotion()

/** Поворот соседней карточки, градусы */
const TILT = 38

const track = ref<HTMLElement | null>(null)
const strip = ref<HTMLElement | null>(null)
const { width } = useElementSize(track)
const active = ref(0)
/** Последний слайд — «Ищете другое?» */
const last = props.products.length

let frame = 0
const slides = () => [...(track.value?.children ?? [])] as HTMLElement[]
const span = () => {
  const [a, b] = slides()
  return a && b ? b.offsetLeft - a.offsetLeft : 1
}

/** Ставит карточки под углом по тому, насколько они прокручены от середины */
function pose() {
  frame = 0
  if (!track.value) return
  const at = track.value.scrollLeft / span()
  active.value = Math.max(0, Math.min(last, Math.round(at)))
  const flat = motion.value === 'reduce'
  slides().forEach((slide, i) => {
    const offset = Math.max(-1, Math.min(1, i - at))
    const card = slide.firstElementChild as HTMLElement
    card.style.transformOrigin = `${50 - offset * 50}% 50%`
    card.style.transform = flat || !offset ? '' : `perspective(900px) rotateY(${-offset * TILT}deg) scale(${1 - Math.abs(offset) * 0.08})`
    card.style.opacity = flat ? '' : String(1 - Math.abs(offset) * 0.35)
  })
}
const schedule = () => {
  frame ||= requestAnimationFrame(pose)
}
const behavior = (): ScrollBehavior => (motion.value === 'reduce' ? 'auto' : 'smooth')
const goTo = (i: number) => track.value?.scrollTo({ left: Math.max(0, Math.min(last, i)) * span(), behavior: behavior() })

watch([width, motion], schedule)
watch(active, (i) => {
  const box = strip.value
  const thumb = box?.children[i] as HTMLElement | undefined
  if (box && thumb) box.scrollTo({ left: thumb.offsetLeft - (box.clientWidth - thumb.offsetWidth) / 2, behavior: behavior() })
})

/* Мышью карточки тоже можно тянуть. Палец не трогаем: у него своя прокрутка */
let drag: { x: number; left: number; from: number; moved: boolean } | null = null
let suppressClick = false
let snapTimer = 0
function onDown(e: PointerEvent) {
  suppressClick = false
  if (e.pointerType !== 'mouse' || e.button !== 0 || !track.value) return
  drag = { x: e.clientX, left: track.value.scrollLeft, from: active.value, moved: false }
}
function onDragMove(e: PointerEvent) {
  if (!drag || !track.value) return
  const dx = e.clientX - drag.x
  if (!drag.moved && Math.abs(dx) < 6) return
  drag.moved = true
  clearTimeout(snapTimer)
  track.value.style.scrollSnapType = 'none'
  track.value.scrollLeft = drag.left - dx
}
function onUp(e: PointerEvent) {
  if (!drag) return
  const { x, from, moved } = drag
  drag = null
  if (!moved) return
  suppressClick = true
  const dx = e.clientX - x
  // Короткого рывка хватает, чтобы перейти к соседней
  goTo(active.value === from && Math.abs(dx) > 40 ? from - Math.sign(dx) : active.value)
  snapTimer = window.setTimeout(() => track.value && (track.value.style.scrollSnapType = ''), 700)
}
function onClick(e: MouseEvent) {
  const i = slides().findIndex((s) => s.contains(e.target as Node))
  // Первое нажатие на соседнюю карточку выводит её на середину, а не добавляет в заказ
  if (!suppressClick && (i < 0 || i === active.value || e.detail === 0)) return
  e.preventDefault()
  e.stopPropagation()
  if (!suppressClick) goTo(i)
  suppressClick = false
}

onMounted(() => {
  pose()
  window.addEventListener('pointermove', onDragMove)
  window.addEventListener('pointerup', onUp)
  window.addEventListener('pointercancel', onUp)
})
onBeforeUnmount(() => {
  cancelAnimationFrame(frame)
  clearTimeout(snapTimer)
  window.removeEventListener('pointermove', onDragMove)
  window.removeEventListener('pointerup', onUp)
  window.removeEventListener('pointercancel', onUp)
})
</script>

<template>
  <div role="region" aria-label="Ассортимент, листайте вбок">
    <ul
      ref="track"
      class="no-bar relative flex snap-x snap-mandatory gap-3 overflow-x-auto overscroll-x-contain px-[10%] py-3"
      @scroll.passive="schedule"
      @pointerdown="onDown"
      @click.capture="onClick"
      @dragstart.prevent
    >
      <li v-for="p in products" :key="p.id" class="w-full shrink-0 snap-center">
        <ProductSlide :product="p" class="h-[clamp(24rem,56svh,28rem)]" />
      </li>
      <li class="w-full shrink-0 snap-center">
        <MoreCard class="h-[clamp(24rem,56svh,28rem)]" />
      </li>
    </ul>

    <!-- Миниатюры вместо точек: видно весь ассортимент и что уже в заказе -->
    <div ref="strip" class="no-bar relative mt-1 flex gap-2 overflow-x-auto overscroll-x-contain px-4 py-2">
      <button
        v-for="(p, i) in products"
        :key="p.id"
        class="thumb"
        :class="i === active ? 'is-active' : ''"
        :aria-label="cart.kgOf(p.id) ? `${p.name}, в заказе` : p.name"
        :aria-current="i === active ? 'true' : undefined"
        @click="goTo(i)"
      >
        <ProductImage :product="p" alt="" loading="lazy" draggable="false" class="size-full rounded-xl bg-smoke-light" />
        <span v-if="cart.kgOf(p.id)" class="pop absolute -top-1 -right-1 grid size-5 place-items-center rounded-full bg-alder text-white ring-2 ring-salt"><Check class="size-3" stroke-width="3.5" /></span>
      </button>
      <button class="thumb" :class="last === active ? 'is-active' : ''" aria-label="Ищете другое?" :aria-current="last === active ? 'true' : undefined" @click="goTo(last)">
        <span class="grid size-full place-items-center rounded-xl bg-alder text-white"><MessageCircle class="size-6" /></span>
      </button>
    </div>
  </div>
</template>

<style scoped>
@reference '../index.css';

.no-bar {
  scrollbar-width: none;
}
.no-bar::-webkit-scrollbar {
  display: none;
}
.thumb {
  @apply relative size-14 shrink-0 cursor-pointer rounded-xl opacity-60 transition-[opacity,box-shadow] duration-200;
}
.thumb.is-active {
  @apply opacity-100;
  box-shadow:
    0 0 0 2px var(--salt),
    0 0 0 4px var(--ink);
}
</style>
