<script setup lang="ts">
import { Viewer } from 'mapillary-js'
import { AlandDataProvider } from '~/lib/AlandDataProvider'

const props = defineProps<{ imageId: string | null }>()
const emit = defineEmits<{ (e: 'position', payload: { lat: number, lng: number, bearing: number }): void }>()

const container = ref<HTMLDivElement | null>(null)
let viewer: Viewer | null = null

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
  <div ref="container" class="w-full h-full" />
</template>
