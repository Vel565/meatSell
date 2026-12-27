<script setup lang="ts">
import { computed, ref } from 'vue'
import { TransitionPresets, useIntersectionObserver, usePreferredReducedMotion, useTransition } from '@vueuse/core'
import { Pause, Play, RotateCcw } from 'lucide-vue-next'
import SmokeCanvas from '@/components/SmokeCanvas.vue'
import { pictureOf } from '@/data/products'
import { WEEK, weekIndex } from '@/utils/schedule'

const steps = [
  { title: 'Отбираем', text: 'Каждый кусок я выбираю лично: смотрю на свежесть и качество.', when: 'До засолки', days: [-1, -1], back: '#cfdae0', smoke: 0.1 },
  { title: 'Солим', text: 'Готовим партию к выходным. Без усилителей вкуса и искусственных ароматизаторов.', when: 'Пн–Чт', days: [0, 3], back: '#bccbd4', smoke: 0.1 },
  { title: 'Коптим', text: 'Натурально, на ольховой щепе. От неё идёт аромат и золотистый цвет корочки.', when: 'Пн–Чт', days: [0, 3], back: '#77909e', smoke: 0.82 },
  { title: 'Продаём', text: 'Забирайте сами или присылайте курьера.', when: 'Пт–Вс', days: [4, 6], back: '#efb65c', smoke: 0.12 }
]
const LAST = steps.length - 1

const motion = usePreferredReducedMotion()
const active = ref(0)
/** Показ идёт сам один раз; нажатие на шаг или паузу его останавливает */
const playing = ref(motion.value !== 'reduce')

const stage = ref<HTMLElement | null>(null)
const visible = ref(false)
useIntersectionObserver(stage, ([entry]) => (visible.value = entry.isIntersecting), { threshold: 0.45 })

function pick(i: number) {
  playing.value = false
  active.value = i
}
/** Полоска текущего шага заполнилась */
function onFilled() {
  if (active.value < LAST) active.value++
  if (active.value === LAST) playing.value = false
}
function toggle() {
  if (active.value === LAST) active.value = 0
  else if (playing.value) {
    playing.value = false
    return
  }
  playing.value = true
}
const control = computed(() =>
  playing.value
    ? { icon: Pause, label: 'Пауза' }
    : active.value === LAST
      ? { icon: RotateCcw, label: 'Показать ещё раз' }
      : { icon: Play, label: 'Продолжить показ' }
)

const today = weekIndex(new Date())
const current = computed(() => steps[active.value])
const density = useTransition(() => current.value.smoke, { duration: 1400, transition: TransitionPresets.easeInOutSine })

/** Поверх сырой корейки: соль при засолке, потом золотистая и готовая корочка */
const layers = computed(() => [
  { id: 'korejka-salt', look: active.value === 1 ? 'opacity-100 delay-500 duration-[2000ms]' : 'opacity-0 duration-500' },
  { id: 'korejka-gold', look: active.value === 2 ? 'opacity-100 delay-500 duration-[1700ms]' : active.value === 3 ? 'opacity-100 duration-500' : 'opacity-0 duration-700' },
  { id: 'korejka', look: active.value === 2 ? 'opacity-100 delay-[2000ms] duration-[2400ms]' : active.value === 3 ? 'opacity-100 duration-700' : 'opacity-0 duration-500' }
])

/** Крупинки соли: места постоянные, чтобы картинка не прыгала */
const grains = Array.from({ length: 22 }, (_, i) => ({
  left: `${(i * 37.7) % 100}%`,
  '--time': `${3.4 + ((i * 7) % 10) * 0.25}s`,
  '--delay': `${-((i * 13) % 30) / 7}s`
}))
</script>

<template>
  <section id="week" class="bg-white">
    <div class="wrap grid gap-x-14 gap-y-6 py-14 lg:grid-cols-[1fr_1.15fr] lg:items-center lg:py-24">
      <h2 v-reveal class="title lg:self-end">Неделя коптильни</h2>

      <!-- Сцена -->
      <div
        ref="stage"
        v-reveal
        class="relative isolate h-[22rem] overflow-hidden rounded-3xl transition-colors duration-[1400ms] sm:h-[28rem] lg:col-start-2 lg:row-span-2 lg:row-start-1 lg:h-[36rem]"
        :style="{ backgroundColor: current.back }"
      >
        <div class="absolute top-0 bottom-20 left-1/2 aspect-[620/760] -translate-x-1/2 lg:bottom-24" aria-hidden="true">
          <!-- Слои совпадают по контуру: новая стадия проявляется поверх прежней -->
          <img v-soft-load :src="pictureOf('hang/korejka-raw')" alt="" loading="lazy" class="size-full">
          <img
            v-for="layer in layers"
            :key="layer.id"
            :src="pictureOf(`hang/${layer.id}`)"
            alt=""
            loading="lazy"
            class="absolute inset-0 size-full transition-opacity ease-in-out"
            :class="layer.look"
          >
        </div>
        <div class="absolute inset-0 transition-opacity duration-700" :class="active === 1 ? '' : 'opacity-0'" aria-hidden="true">
          <i v-for="(g, i) in grains" :key="i" class="grain absolute top-0 size-1.5 rounded-[1px] bg-white" :style="g" />
        </div>
        <!-- Перед мясом дым почти прозрачный, чтобы не выбеливать корочку -->
        <SmokeCanvas :density="density" class="mask-[radial-gradient(ellipse_13rem_17rem_at_50%_45%,rgb(0_0_0/0.22)_55%,black)]" />

        <ol class="absolute inset-x-3 bottom-3 grid grid-cols-7 gap-1 rounded-2xl bg-white p-1.5 sm:inset-x-5 sm:bottom-5" aria-label="Дни недели">
          <li
            v-for="(d, i) in WEEK"
            :key="d"
            class="relative rounded-xl py-2.5 text-center font-semibold transition-colors duration-500"
            :class="i >= current.days[0] && i <= current.days[1] ? 'bg-ink text-white' : ''"
            :aria-current="i === today ? 'date' : undefined"
          >
            {{ d }}
            <span v-if="i === today" class="absolute bottom-1 left-1/2 size-1.5 -translate-x-1/2 rounded-full bg-alder" title="Сегодня" />
          </li>
        </ol>
        <button
          v-if="motion !== 'reduce'"
          class="absolute top-3 right-3 grid size-12 cursor-pointer place-items-center rounded-full bg-white transition-colors hover:bg-ink hover:text-white sm:top-5 sm:right-5"
          :aria-label="control.label"
          :title="control.label"
          @click="toggle"
        >
          <component :is="control.icon" class="size-5" />
        </button>
      </div>

      <!-- Шаги: на телефоне ряд вкладок, на широком экране список -->
      <div class="lg:self-start">
        <div class="grid grid-cols-4 gap-2 lg:grid-cols-1 lg:gap-1">
          <button
            v-for="(s, i) in steps"
            :key="s.title"
            v-reveal
            class="group cursor-pointer rounded-lg pt-1 pb-2 text-left lg:py-3"
            :aria-current="i === active ? 'step' : undefined"
            @click="pick(i)"
          >
            <span class="block h-1 overflow-hidden rounded-full bg-smoke-light">
              <span
                v-if="i <= active"
                class="block h-full origin-left rounded-full bg-alder"
                :class="i === active && playing ? 'fill' : ''"
                :style="{ animationPlayState: visible ? 'running' : 'paused' }"
                @animationend="onFilled"
              />
            </span>
            <span
              class="mt-2.5 flex flex-wrap items-baseline justify-between gap-x-4 text-[15px] font-bold transition-colors lg:text-2xl"
              :class="i === active ? 'text-ink' : 'text-ink-soft group-hover:text-ink'"
            >
              {{ s.title }}
              <span class="hidden text-base font-medium text-ink-soft lg:inline">{{ s.when }}</span>
            </span>
            <span class="hidden max-w-[44ch] pt-1 text-lg leading-snug text-ink-soft lg:block">{{ s.text }}</span>
          </button>
        </div>
        <p v-reveal class="mt-2 min-h-[4.6rem] text-lg leading-snug lg:hidden" aria-live="polite">{{ current.text }}</p>
      </div>
    </div>
  </section>
</template>
