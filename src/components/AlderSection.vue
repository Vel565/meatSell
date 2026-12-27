<script setup lang="ts">
/** Формы щепок и их полёт: числа заданы заранее, чтобы картинка была одинаковой */
const shapes = [
  'M4 14 38 2 92 10 96 22 52 30 8 26Z',
  'M2 20 24 4 70 2 98 16 78 28 30 30Z',
  'M6 8 50 2 94 6 88 24 40 30 2 22Z',
  'M3 18 16 6 60 4 97 12 90 26 44 24 12 30Z'
]
const chips = Array.from({ length: 10 }, (_, i) => ({
  shape: shapes[i % shapes.length],
  style: {
    left: `${(i * 29.3 + 4) % 100}%`,
    width: `${54 + ((i * 17) % 5) * 26}px`,
    '--time': `${20 + ((i * 5) % 9) * 1.6}s`,
    '--delay': `${-((i * 7.3) % 31)}s`,
    '--drift': `${((i * 13) % 17) - 8}vw`,
    '--from': `${(i * 67) % 360}deg`,
    '--spin': `${i % 2 ? 190 : -170}deg`
  }
}))
const facts = [
  { title: 'Ольховая щепа', text: 'Придаёт приятный аромат и красивый золотистый цвет.' },
  { title: 'Без искусственных ароматизаторов', text: 'Запах копчёного здесь только от настоящего дыма.' },
  { title: 'Без усилителей вкуса', text: 'Сохраняем натуральный вкус мяса и рыбы.' }
]
</script>

<template>
  <section class="relative isolate overflow-hidden bg-alder text-white">
    <div class="absolute inset-0 -z-10" aria-hidden="true">
      <svg v-for="(c, i) in chips" :key="i" class="chip absolute top-0" :style="c.style" viewBox="0 0 100 32">
        <path :d="c.shape" fill="#d9703a" />
        <path :d="c.shape" fill="none" stroke="#eda06a" stroke-width="1.5" />
        <path d="M14 19 44 13 82 14M22 24 50 20 74 21M30 9 62 7" fill="none" stroke="#b04a1b" stroke-width="1.4" stroke-linecap="round" />
      </svg>
    </div>
    <div class="wrap py-16 lg:py-24">
      <h2 v-reveal class="max-w-[15ch] font-display text-[clamp(2.1rem,6.4vw,5rem)] leading-[1.03] text-balance">Вкус даёт дым, а не добавки</h2>
      <dl class="mt-10 grid gap-8 sm:grid-cols-3 lg:mt-14 lg:gap-12">
        <div v-for="f in facts" :key="f.title" v-reveal>
          <dt class="text-xl leading-tight font-bold">{{ f.title }}</dt>
          <dd class="mt-2 text-lg leading-snug">{{ f.text }}</dd>
        </div>
      </dl>
    </div>
  </section>
</template>
