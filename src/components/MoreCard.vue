<script setup lang="ts">
import { useCartStore } from '@/stores/cart'

const cart = useCartStore()
</script>

<template>
  <!-- Последняя плитка каталога: спросить о том, чего нет в списке -->
  <article class="flex flex-col justify-between gap-6 rounded-3xl bg-alder p-6 text-white sm:p-8">
    <div>
      <h3 class="font-display text-[1.75rem] leading-tight sm:text-2xl lg:text-3xl">Ищете другое?</h3>
      <p class="mt-3 max-w-[36ch] text-lg leading-snug">Бывают и другие мясные и рыбные деликатесы. Напишите, что хотите, и мы ответим, есть ли это сейчас.</p>
    </div>
    <button class="btn bg-white text-ink hover:bg-ink hover:text-white sm:self-start" @click="cart.ask()">Написать</button>
  </article>
</template>
