<script setup lang="ts">
import { computed, ref } from 'vue'
import { useNow } from '@vueuse/core'
import SmokeCanvas from '@/components/SmokeCanvas.vue'
import { useSwing } from '@/composables/useSwing'
import { contacts } from '@/data/contacts'
import { pictureOf } from '@/data/products'
import { statusOf } from '@/utils/schedule'

/**
 * Подвешенная продукция. x — место по ширине сцены в %, w — ширина в долях высоты сцены,
 * drop — длина шпагата в % высоты; второе значение — для телефона.
 */
interface Hanging {
  id: string
  ratio: number
  x: [number, number]
  w: [number, number]
  drop: [number, number]
  /** Толщина шпагата в % ширины картинки, чтобы совпал с верёвкой на ней */
  twine: number
  pace: number
  back?: boolean
}
const items: Hanging[] = [
  { id: 'kolbaski', ratio: 330 / 800, x: [48, 36], w: [0.2, 0.17], drop: [4, 2], twine: 3.9, pace: 1.9, back: true },
  { id: 'forel', ratio: 340 / 1080, x: [95, 96], w: [0.18, 0.19], drop: [2, 0], twine: 5.1, pace: 1.8, back: true },
  { id: 'kolbasa', ratio: 520 / 720, x: [77, 74], w: [0.34, 0.37], drop: [0, 0], twine: 3, pace: 1.75 },
  { id: 'rulet', ratio: 360 / 860, x: [61, 17], w: [0.32, 0.31], drop: [6, 4], twine: 4.1, pace: 1.5 },
  { id: 'rulka', ratio: 440 / 800, x: [89, 52], w: [0.36, 0.35], drop: [22, 17], twine: 3.9, pace: 1.35 }
]

const scene = ref<HTMLElement | null>(null)
useSwing(scene)

const now = useNow({ interval: 60_000 })
const status = computed(() => statusOf(now.value))

const place = (i: Hanging) => ({
  '--x': `${i.x[0]}%`,
  '--mx': `${i.x[1]}%`,
  '--w': i.w[0],
  '--mw': i.w[1],
  '--drop': i.drop[0],
  '--mdrop': i.drop[1]
})
</script>

<template>
  <section id="top" ref="scene" class="hero relative isolate flex min-h-[max(calc(100svh-2.5rem),38rem)] flex-col justify-end overflow-hidden lg:min-h-[max(calc(100svh-3.5rem),38rem)]">
    <div class="scene absolute inset-x-0 top-0 mx-auto max-w-[1500px]" aria-hidden="true">
      <div
        v-for="(item, i) in items"
        :key="item.id"
        class="hanging absolute top-0"
        :class="item.back ? 'z-0' : 'z-20'"
        :style="place(item)"
      >
        <div class="lower-in" :style="{ animationDelay: `${i * 80}ms` }">
          <div class="origin-top will-change-transform" :data-swing="item.pace">
            <div class="twine mx-auto" :style="{ width: `${item.twine}%`, backgroundImage: `url(${pictureOf('hang/twine')})` }" />
            <img
              :src="pictureOf(`hang/${item.id}`)"
              alt=""
              draggable="false"
              class="-mt-px block w-full select-none"
              :class="item.back ? 'opacity-75' : ''"
              :style="{ aspectRatio: item.ratio }"
            >
          </div>
        </div>
      </div>
    </div>
    <!-- Дым вне сцены: её ширина ограничена, и на широком экране были бы видны края холста -->
    <SmokeCanvas class="z-10" :density="0.8" />

    <div class="wrap relative z-30 pb-10 lg:pb-16">
      <div class="lg:max-w-[33rem]">
        <p class="mb-4 inline-flex items-center gap-2.5 rounded-full bg-salt px-4 py-2 text-sm font-semibold">
          <span class="size-2.5 shrink-0 rounded-full" :class="status.selling ? 'bg-alder' : 'bg-smoke-deep'" />
          {{ status.text }}
        </p>
        <h1 class="font-display text-[clamp(2.2rem,9.6vw,4rem)] leading-none text-balance lg:text-[clamp(3rem,4.9vw,4.4rem)]">
          Копчёное мясо и рыба на ольховой щепе
        </h1>
        <p class="mt-4 max-w-[34ch] text-lg leading-snug lg:text-xl">
          Коптим в {{ contacts.city }} всю неделю, продаём с пятницы по воскресенье.
        </p>
        <div class="max-[374px]:[&_.btn]:px-4 max-[374px]:[&_.btn-primary]:px-4 mt-6 flex flex-wrap gap-3">
          <a href="#catalog" class="btn-primary">Собрать заказ</a>
          <a href="#week" class="btn bg-salt/80 hover:bg-salt">Как мы коптим</a>
        </div>
      </div>
    </div>
  </section>
</template>

<style scoped>
.hero {
  background: linear-gradient(180deg, #7f96a3 0%, var(--smoke) 45%, var(--smoke-light) 100%);
}
.scene {
  --scene: clamp(40rem, min(100svh, 62vw), 60rem);
  height: 100%;
}
.hanging {
  left: var(--x);
  width: calc(var(--scene) * var(--w) * 0.92);
  margin-left: calc(var(--scene) * var(--w) * -0.46);
}
.twine {
  height: calc(var(--scene) * var(--drop) / 100);
  background-position: bottom;
  background-size: 100% auto;
}
@media (max-width: 1023px) {
  .scene {
    --scene: min(100svh, 168vw, 52rem);
    height: 72%;
  }
  .hanging {
    left: var(--mx);
    width: calc(var(--scene) * var(--mw) * 0.72);
    margin-left: calc(var(--scene) * var(--mw) * -0.36);
  }
  .twine {
    height: calc(var(--scene) * var(--mdrop) / 100 + 3.2rem);
  }
}
</style>
