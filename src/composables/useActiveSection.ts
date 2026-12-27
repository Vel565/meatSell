import { onBeforeUnmount, onMounted, ref } from 'vue'

/** id раздела, который сейчас посередине экрана, — для подсветки в меню */
export function useActiveSection(ids: string[]) {
  const active = ref('')
  let observer: IntersectionObserver | null = null
  onMounted(() => {
    observer = new IntersectionObserver(
      (entries) => {
        for (const e of entries) {
          if (e.isIntersecting) active.value = e.target.id
          else if (active.value === e.target.id) active.value = ''
        }
      },
      { rootMargin: '-45% 0px -50% 0px' }
    )
    for (const id of ids) {
      const el = document.getElementById(id)
      if (el) observer.observe(el)
    }
  })
  onBeforeUnmount(() => observer?.disconnect())
  return active
}
