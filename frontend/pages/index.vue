<script setup lang="ts">
const selectedImageId = ref<string | null>(null)
const marker = ref<{ lat: number, lng: number, bearing: number } | null>(null)

function onPick(id: string) {
  selectedImageId.value = id
}
function onPosition(payload: { lat: number, lng: number, bearing: number }) {
  marker.value = payload
}
</script>

<template>
  <div class="relative w-full h-full">
    <CoverageMap :marker="marker" class="absolute inset-0" @pick-image="onPick" />
    <div
      v-if="selectedImageId"
      class="absolute bottom-4 left-4 w-[420px] h-[280px] rounded-lg overflow-hidden shadow-2xl border border-black/10 bg-black"
    >
      <StreetViewer :image-id="selectedImageId" @position="onPosition" />
      <button
        class="absolute top-2 right-2 z-10 rounded bg-white/90 px-2 py-1 text-sm"
        @click="selectedImageId = null; marker = null"
      >
        Close
      </button>
    </div>
  </div>
</template>
