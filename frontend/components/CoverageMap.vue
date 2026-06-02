<script setup lang="ts">
import maplibregl from 'maplibre-gl'
import { Protocol } from 'pmtiles'

const emit = defineEmits<{ (e: 'pick-image', id: string): void }>()
const props = defineProps<{ marker: { lat: number, lng: number, bearing: number } | null }>()

const container = ref<HTMLDivElement | null>(null)
let map: maplibregl.Map | null = null
let markerEl: maplibregl.Marker | null = null

onMounted(() => {
  if (!container.value) return
  const cfg = useRuntimeConfig().public
  const protocol = new Protocol()
  maplibregl.addProtocol('pmtiles', protocol.tile)

  map = new maplibregl.Map({
    container: container.value,
    center: [19.9468, 60.0973],
    zoom: 10,
    style: {
      version: 8,
      sources: {
        basemap: { type: 'vector', url: `pmtiles://${cfg.pmtilesUrl}` },
        coverage: { type: 'vector', tiles: [`${cfg.apiBase}/tiles/{z}/{x}/{y}.mvt`], minzoom: 0, maxzoom: 22 },
      },
      layers: [
        { id: 'bg', type: 'background', paint: { 'background-color': '#e9e9e3' } },
        { id: 'roads', type: 'line', source: 'basemap', 'source-layer': 'roads',
          paint: { 'line-color': '#cfcfc4', 'line-width': 1 } },
        { id: 'coverage-lines', type: 'line', source: 'coverage', 'source-layer': 'sequences',
          paint: { 'line-color': '#05CB63', 'line-width': 2 } },
        { id: 'coverage-points', type: 'circle', source: 'coverage', 'source-layer': 'images',
          paint: { 'circle-radius': 3, 'circle-color': '#05CB63' } },
      ],
    },
  })

  map.on('click', 'coverage-points', (e) => {
    const id = e.features?.[0]?.properties?.id
    if (typeof id === 'string') emit('pick-image', id)
  })
  map.on('mouseenter', 'coverage-points', () => { if (map) map.getCanvas().style.cursor = 'pointer' })
  map.on('mouseleave', 'coverage-points', () => { if (map) map.getCanvas().style.cursor = '' })
})

watch(() => props.marker, (m) => {
  if (!map) return
  if (!m) { markerEl?.remove(); markerEl = null; return }
  if (!markerEl) {
    const el = document.createElement('div')
    el.className = 'fov-cone'
    markerEl = new maplibregl.Marker({ element: el }).setLngLat([m.lng, m.lat]).addTo(map)
  } else {
    markerEl.setLngLat([m.lng, m.lat])
  }
  markerEl.setRotation(m.bearing)
})

onBeforeUnmount(() => { map?.remove(); map = null })
</script>

<template>
  <div ref="container" class="w-full h-full" />
</template>

<style>
.fov-cone {
  width: 0; height: 0;
  border-left: 10px solid transparent;
  border-right: 10px solid transparent;
  border-bottom: 22px solid rgba(5, 203, 99, 0.6);
  transform-origin: center bottom;
}
</style>
