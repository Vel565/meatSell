<script setup lang="ts">
import { ref } from 'vue'
import { useSmoke } from '@/composables/useSmoke'

const props = withDefaults(defineProps<{ density?: number }>(), { density: 0.7 })

const canvas = ref<HTMLCanvasElement | null>(null)
useSmoke(canvas, () => props.density)
</script>

<template>
  <canvas ref="canvas" class="pointer-events-none absolute inset-0 size-full" aria-hidden="true" />
</template>
