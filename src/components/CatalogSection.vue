<script setup lang="ts">
import { useMediaQuery } from '@vueuse/core'
import MoreCard from '@/components/MoreCard.vue'
import ProductCard from '@/components/ProductCard.vue'
import ProductCarousel from '@/components/ProductCarousel.vue'
import { products } from '@/data/products'

/** Телефон листает карусель, на экранах шире — сетка (граница как у sm в Tailwind) */
const wide = useMediaQuery('(min-width: 40rem)')
/** В две колонки последняя плитка занимает всю строку, а при нечётном числе товаров — оставшееся место */
const odd = products.length % 2 === 1
const unpriced = products.some((p) => p.price === null)
</script>

<template>
  <section id="catalog" class="wrap py-14 lg:py-20">
    <h2 class="title">Что взять на выходные</h2>
    <p class="mt-3 mb-5 max-w-[62ch] text-lg leading-snug text-ink-soft sm:mb-8 lg:mb-10">
      Нажмите «В заказ» и выберите вес. {{ unpriced ? 'Цену, наличие' : 'Наличие' }} и точный вес подтвердим в ответ на заказ.
    </p>
    <div v-if="wide" class="grid grid-cols-2 gap-5 lg:grid-cols-3">
      <ProductCard v-for="p in products" :key="p.id" v-reveal :product="p" />
      <MoreCard v-reveal :class="odd ? '' : 'max-lg:col-span-2'" />
    </div>
    <ProductCarousel v-else v-reveal :products="products" class="-mx-4" />
  </section>
</template>
