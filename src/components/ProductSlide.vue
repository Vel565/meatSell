<script setup lang="ts">
import { computed } from 'vue'
import KgStepper from '@/components/KgStepper.vue'
import ProductImage from '@/components/ProductImage.vue'
import type { Product } from '@/data/products'
import { useCartStore } from '@/stores/cart'
import { formatPrice } from '@/utils/order'

/** Карточка товара для карусели: крупный снимок, который внизу уходит в темноту под текст */
const props = defineProps<{ product: Product }>()
const cart = useCartStore()
const picked = computed(() => cart.kgOf(props.product.id) > 0)
</script>

<template>
  <article class="relative flex flex-col justify-end overflow-hidden rounded-3xl bg-ink p-5 text-white **:focus-visible:outline-white">
    <div class="absolute inset-x-0 top-0 h-[70%] bg-smoke-light">
      <ProductImage :product="product" :alt="product.name" loading="lazy" draggable="false" class="size-full select-none" />
      <div class="absolute inset-x-0 bottom-0 h-1/2 bg-linear-to-t from-ink to-transparent" />
    </div>
    <div class="relative">
      <h3 class="font-display text-[1.45rem] leading-[1.12] text-balance">{{ product.name }}</h3>
      <p class="mt-2 leading-snug text-smoke-light">{{ product.text }}</p>
      <p v-if="product.price !== null" class="mt-2 text-lg font-bold">{{ formatPrice(product.price) }} <span class="text-base font-medium text-smoke-light">за кг</span></p>
      <KgStepper v-if="picked" :product="product" light class="mt-4" />
      <button v-else class="btn-primary mt-4 w-full" :aria-label="`Добавить в заказ: ${product.name}`" @click="cart.add(product.id)">В заказ</button>
    </div>
  </article>
</template>
