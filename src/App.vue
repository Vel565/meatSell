<script setup lang="ts">
import AppFooter from '@/components/AppFooter.vue'
import AppHeader from '@/components/AppHeader.vue'
import CartBar from '@/components/CartBar.vue'
import CartDrawer from '@/components/CartDrawer.vue'
import HomeView from '@/views/HomeView.vue'
</script>

<template>
  <AppHeader />
  <main>
    <HomeView />
  </main>
  <AppFooter />
  <CartBar />
  <CartDrawer />
</template>
