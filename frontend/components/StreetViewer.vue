<script setup lang="ts">
import { Viewer } from 'mapillary-js'
import { AlandDataProvider } from '~/lib/AlandDataProvider'

const props = defineProps<{ imageId: string | null }>()
const emit = defineEmits<{ (e: 'position', payload: { lat: number, lng: number, bearing: number }): void }>()

const container = ref<HTMLDivElement | null>(null)
let viewer: Viewer | null = null

const reported = ref(false)

async function reportImage() {
  if (!props.imageId) return
  const apiBase = useRuntimeConfig().public.apiBase
  try {
    await $fetch(`${apiBase}/api/images/${props.imageId}/report`, {
      method: 'POST',
      body: { reason: null },
    })
    reported.value = true
  } catch {
    // ignore: best-effort takedown request
  }
}

watch(() => props.imageId, () => { reported.value = false })

onMounted(() => {
  if (!container.value) return
  const apiBase = useRuntimeConfig().public.apiBase
  viewer = new Viewer({
    container: container.value,
    dataProvider: new AlandDataProvider(apiBase),
    imageId: props.imageId ?? undefined,
  })
  viewer.on('image', async () => {
    if (!viewer) return
    const image = await viewer.getImage()
    const bearing = await viewer.getBearing()
    emit('position', { lat: image.lngLat.lat, lng: image.lngLat.lng, bearing })
  })
})

watch(() => props.imageId, (id) => {
  if (viewer && id) viewer.moveTo(id).catch(() => {})
})

onBeforeUnmount(() => { viewer?.remove(); viewer = null })
</script>

<template>
  <div class="relative w-full h-full">
    <div ref="container" class="w-full h-full" />
    <button
      v-if="props.imageId"
      class="absolute bottom-2 right-2 z-10 rounded bg-white/90 px-2 py-1 text-sm disabled:opacity-70"
      :disabled="reported"
      @click="reportImage"
    >
      {{ reported ? 'Reported' : 'Report image' }}
    </button>
  </div>
</template>
