<script setup lang="ts">
import { useWindowScroll } from '@vueuse/core'
import { ShoppingBasket } from 'lucide-vue-next'
import BrandLogo from '@/components/BrandLogo.vue'
import { useActiveSection } from '@/composables/useActiveSection'
import { useCartStore } from '@/stores/cart'

const cart = useCartStore()
const { y } = useWindowScroll()

const links = [
  { href: '#catalog', title: 'Ассортимент' },
  { href: '#week', title: 'Как коптим' },
  { href: '#pickup', title: 'Как забрать' }
]
const active = useActiveSection(links.map((l) => l.href.slice(1)))
</script>

<template>
  <header
    class="fixed inset-x-0 top-0 z-40 transition-[background-color,box-shadow] duration-300"
    :class="y > 40 ? 'bg-salt/95 shadow-[0_1px_0_rgb(20_35_43/0.1)]' : ''"
  >
    <div class="wrap flex h-16 items-center gap-6">
      <a href="#top" class="shrink-0" aria-label="Дымок, в начало"><BrandLogo /></a>
      <nav class="ml-auto hidden gap-1 rounded-full bg-salt/85 lg:flex" aria-label="Разделы">
        <a v-for="l in links" :key="l.href" :href="l.href" class="rounded-full px-4 py-2.5 whitespace-nowrap font-medium transition-colors" :class="active === l.href.slice(1) ? 'bg-ink/10' : 'hover:bg-ink/10'">{{ l.title }}</a>
      </nav>
      <button class="btn-ink ml-auto !min-h-11 !px-4 !py-2 lg:ml-0" @click="cart.open()">
        <ShoppingBasket class="size-5" aria-hidden="true" />
        Заказ
        <span v-if="cart.count" :key="cart.count" class="pop grid size-6 place-items-center rounded-full bg-alder text-sm">{{ cart.count }}</span>
      </button>
    </div>
  </header>
</template>
