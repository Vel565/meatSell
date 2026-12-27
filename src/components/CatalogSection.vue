<script setup lang="ts">
import { computed, ref } from 'vue'
import { useMediaQuery } from '@vueuse/core'
import { RotateCcw } from 'lucide-vue-next'
import MoreCard from '@/components/MoreCard.vue'
import ProductCard from '@/components/ProductCard.vue'
import ProductCarousel from '@/components/ProductCarousel.vue'
import { categories, products, type Category } from '@/data/products'
import { useCartStore } from '@/stores/cart'

const cart = useCartStore()
function repeat() {
  cart.repeat()
  cart.open()
}

/** null — весь ассортимент */
const category = ref<Category | null>(null)
const tabs = [
  { id: null, title: 'Все' },
  ...(Object.keys(categories) as Category[]).filter((id) => products.some((p) => p.category === id)).map((id) => ({ id, title: categories[id] }))
]
const shown = computed(() => (category.value ? products.filter((p) => p.category === category.value) : products))
/** На телефоне кнопки не помещаются в ряд: выбранная выезжает на середину */
function pick(id: Category | null, e: MouseEvent) {
  category.value = id
  const button = e.currentTarget as HTMLElement
  const row = button.parentElement!
  row.scrollTo({ left: button.offsetLeft - (row.clientWidth - button.offsetWidth) / 2, behavior: 'smooth' })
}

/** Телефон листает карусель, на экранах шире — сетка (граница как у sm в Tailwind) */
const wide = useMediaQuery('(min-width: 40rem)')
/** В две колонки последняя плитка занимает всю строку, а при нечётном числе товаров — оставшееся место */
const odd = computed(() => shown.value.length % 2 === 1)
/** На широком экране в три колонки последняя плитка тоже закрывает остаток ряда */
const rest = computed(() => ['lg:col-span-3', 'lg:col-span-2', 'lg:col-span-1'][shown.value.length % 3])
</script>

<template>
  <section id="catalog" class="wrap py-14 lg:py-20">
    <h2 v-reveal class="title">Что взять на выходные</h2>
    <p v-reveal class="mt-3 mb-5 max-w-[62ch] text-lg leading-snug text-ink-soft sm:mb-8 lg:mb-10">
      Нажмите «В заказ» и выберите вес. Наличие и точный вес подтвердим в ответ на заказ.
    </p>
    <button v-if="!cart.count && cart.lastLines.length" v-reveal class="btn-ink mb-6 sm:mb-8" @click="repeat">
      <RotateCcw class="size-5" aria-hidden="true" /> Повторить прошлый заказ
    </button>
    <div v-reveal class="tabs relative -mx-4 mb-3 flex gap-2 overflow-x-auto px-4 py-1 sm:mx-0 sm:mb-8 sm:flex-wrap sm:px-0" role="group" aria-label="Разделы ассортимента">
      <button
        v-for="t in tabs"
        :key="t.title"
        class="min-h-11 shrink-0 cursor-pointer rounded-full px-5 font-semibold transition-colors"
        :class="category === t.id ? 'bg-ink text-white' : 'bg-white hover:bg-smoke-light'"
        :aria-pressed="category === t.id"
        @click="pick(t.id, $event)"
      >
        {{ t.title }}
      </button>
    </div>
    <Transition name="swap" mode="out-in">
      <div v-if="wide" :key="`grid-${category}`" class="grid grid-cols-2 gap-5 lg:grid-cols-3">
        <ProductCard v-for="p in shown" :key="p.id" v-reveal :product="p" />
        <MoreCard v-reveal :class="[odd ? '' : 'max-lg:col-span-2', rest]" />
      </div>
      <!-- Новый раздел — новая карусель: она начинается с первой карточки -->
      <div v-else :key="`carousel-${category}`" v-reveal class="-mx-4"><ProductCarousel :products="shown" /></div>
    </Transition>
  </section>
</template>

<style scoped>
.tabs {
  scrollbar-width: none;
}
.tabs::-webkit-scrollbar {
  display: none;
}
</style>
