<script setup lang="ts">
import { computed } from 'vue'
import KgStepper from '@/components/KgStepper.vue'
import ProductBadge from '@/components/ProductBadge.vue'
import ProductImage from '@/components/ProductImage.vue'
import { type Product } from '@/data/products'
import { useCartStore } from '@/stores/cart'
import { formatPrice } from '@/utils/order'

const props = defineProps<{ product: Product }>()
const cart = useCartStore()
const picked = computed(() => cart.kgOf(props.product.id) > 0)
</script>

<template>
  <article class="group flex flex-col rounded-3xl bg-white p-2 transition-shadow duration-300 sm:p-3" :class="picked ? 'shadow-[inset_0_0_0_2px_var(--ink)]' : ''">
    <div class="relative aspect-square overflow-hidden rounded-2xl bg-smoke-light sm:aspect-[4/3]">
      <ProductImage
        :product="product"
        :alt="product.name"
        loading="lazy"
        class="photo absolute inset-0 size-full transition-transform duration-500 ease-out group-hover:scale-[1.04]"
      />
      <ProductBadge :product="product" class="absolute inset-x-3 top-3" />
    </div>
    <div class="flex flex-1 flex-col px-1.5 pt-3 pb-1.5 sm:px-3 sm:pt-4 sm:pb-3">
      <h3 class="font-display text-lg leading-tight sm:text-2xl">{{ product.name }}</h3>
      <p class="mt-1.5 hidden leading-snug text-ink-soft sm:block">{{ product.text }}</p>
      <p v-if="product.price !== null" class="mt-2 text-lg font-bold">{{ formatPrice(product.price) }} <span class="text-base font-medium text-ink-soft">{{ product.unit ? 'за штуку' : 'за кг' }}</span></p>
      <p v-else class="mt-2 text-lg font-medium text-ink-soft">Цену подскажем</p>
      <div class="mt-auto pt-3 sm:pt-5">
        <KgStepper v-if="picked" :product="product" />
        <button v-else-if="product.stock === 'out'" class="btn w-full bg-smoke-light hover:bg-ink hover:text-white" @click="cart.ask(`Когда снова будет в продаже «${product.name}»?`)">Спросить, когда будет</button>
        <button v-else class="btn w-full bg-smoke-light hover:bg-ink hover:text-white" :aria-label="`Добавить в заказ: ${product.name}`" @click="cart.add(product.id)">
          В заказ
        </button>
      </div>
    </div>
  </article>
</template>
