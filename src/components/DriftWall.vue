<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useElementSize, useIntersectionObserver, usePreferredReducedMotion } from '@vueuse/core'

/**
 * Наклонная стена снимков: колонки бесконечно плывут навстречу друг другу,
 * за курсором стена поворачивается, снимок под ним поднимается, а его колонка ждёт.
 * По мотивам Drift Wall с vue-bits.dev. Украшение: для скринридера и клавиатуры её нет.
 */
interface Tile {
  src: string
  position?: string
}
const props = withDefaults(defineProps<{ tiles: Tile[]; tilt?: number; turn?: number; speed?: number }>(), {
  tilt: 16,
  turn: -14,
  speed: 26
})

const GAP = 18
const SCALE = 1.18
/** Запас сверх видимой области: наклонённая стена должна закрывать углы */
const COVER_X = 1.35
const COVER_Y = 1.6
/** Разных снимков в колонке */
const PER_COLUMN = 6
/** Сдвиг набора и начального места у каждой следующей колонки: одинаковые снимки не встают рядом */
const SHIFT = 4
const PHASE = 0.62
/** На сколько градусов стена поворачивается за курсором */
const PARALLAX = 5

const root = ref<HTMLElement | null>(null)
const plane = ref<HTMLElement | null>(null)
const { width, height } = useElementSize(root)
const motion = usePreferredReducedMotion()

const tileWidth = computed(() => Math.round(Math.max(150, Math.min(290, width.value * 0.19))))
const unit = computed(() => Math.round(tileWidth.value * 0.72) + GAP)

const columns = computed(() => {
  if (!width.value || !props.tiles.length) return []
  const count = Math.ceil((width.value * COVER_X) / (tileWidth.value + GAP))
  const size = Math.min(PER_COLUMN, props.tiles.length)
  const loop = size * unit.value
  const copies = Math.ceil((height.value * COVER_Y) / loop) + 1
  return Array.from({ length: count }, (_, c) => ({
    loop,
    /** px/с: чётные колонки вверх, нечётные вниз, у каждой свой темп */
    speed: props.speed * (c % 2 ? -1 : 1) * (0.7 + ((c * 0.618) % 1) * 0.7),
    tiles: Array.from({ length: size * copies }, (_, r) => props.tiles[(c * SHIFT + (r % size)) % props.tiles.length])
  }))
})

const active = ref('')
const activeColumn = computed(() => (active.value ? Number(active.value.split('-')[0]) : -1))

let offsets: number[] = []
let speeds: number[] = []
let frame = 0
let last = 0
let visible = false
const pointer = { x: 0, y: 0 }
const eased = { x: 0, y: 0 }

function place() {
  if (!plane.value) return
  plane.value.style.transform =
    `translate(-50%, -50%) scale(${SCALE}) rotateX(${props.tilt - eased.y * PARALLAX}deg) ` +
    `rotateY(${props.turn + eased.x * PARALLAX}deg) translateZ(-120px)`
  columns.value.forEach(({ loop }, c) => {
    const track = plane.value!.children[c] as HTMLElement | undefined
    if (track) track.style.transform = `translate3d(0, ${loop / 2 - offsets[c]}px, 0)`
  })
}

function step(now: number) {
  frame = 0
  const dt = Math.min(0.05, (now - last) / 1000)
  last = now
  const follow = 1 - Math.exp(-dt / 0.14)
  eased.x += (pointer.x - eased.x) * follow
  eased.y += (pointer.y - eased.y) * follow
  columns.value.forEach(({ loop, speed }, c) => {
    const target = c === activeColumn.value ? 0 : speed
    speeds[c] += (target - speeds[c]) * (1 - Math.exp(-dt / 0.25))
    offsets[c] = (((offsets[c] + speeds[c] * dt) % loop) + loop) % loop
  })
  place()
  next()
}
function next() {
  if (!frame && visible && motion.value !== 'reduce') frame = requestAnimationFrame(step)
}

watch(
  columns,
  (list, old) => {
    // При изменении ширины колонки остаются там же, где были
    offsets = list.map(({ loop }, c) => (old?.[c] ? (offsets[c] / old[c].loop) * loop : loop * ((c * PHASE) % 1)))
    speeds = list.map(({ speed }, c) => speeds[c] ?? speed)
    place()
  },
  { flush: 'post' }
)
watch(motion, next)
useIntersectionObserver(root, ([entry]) => {
  visible = entry.isIntersecting
  last = performance.now()
  next()
})

function onMove(e: PointerEvent) {
  // Палец прокручивает страницу, а не водит по стене
  if (e.pointerType === 'touch' || !root.value) return
  const box = root.value.getBoundingClientRect()
  pointer.x = (e.clientX - box.left) / box.width - 0.5
  pointer.y = (e.clientY - box.top) / box.height - 0.5
  const tile = (e.target as Element).closest<HTMLElement>('[data-tile]')
  // В промежутке между снимками держим прежний, чтобы он не мигал
  if (tile) active.value = tile.dataset.tile!
}
function onLeave() {
  pointer.x = pointer.y = 0
  active.value = ''
}

onMounted(place)
onBeforeUnmount(() => cancelAnimationFrame(frame))
</script>

<template>
  <div ref="root" class="wall overflow-hidden" aria-hidden="true" @pointermove="onMove" @pointerleave="onLeave">
    <div ref="plane" class="absolute top-1/2 left-1/2 flex transform-3d will-change-transform">
      <div v-for="(col, c) in columns" :key="c" class="shrink-0 transform-3d will-change-transform" :style="{ width: `${tileWidth + GAP}px` }">
        <div
          v-for="(tile, r) in col.tiles"
          :key="r"
          class="tile"
          :class="active === `${c}-${r}` ? 'is-active' : ''"
          :data-tile="`${c}-${r}`"
          :style="{ height: `${unit - GAP}px`, margin: `${GAP / 2}px` }"
        >
          <img v-soft-load :src="tile.src" alt="" loading="lazy" decoding="async" draggable="false" class="size-full object-cover select-none" :style="{ objectPosition: tile.position }">
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.wall {
  perspective: 1200px;
}
.tile {
  overflow: hidden;
  border-radius: 14px;
  opacity: 0.62;
  transition:
    transform 0.42s cubic-bezier(0.22, 1, 0.36, 1),
    opacity 0.42s cubic-bezier(0.22, 1, 0.36, 1);
}
.is-active {
  opacity: 1;
  transform: translateZ(64px);
}
</style>
