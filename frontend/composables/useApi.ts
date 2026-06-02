import type { ApiImageDetail } from '~/lib/entMapping'

export interface ApiImageCore {
  id: string
  sequence_id: string
  lng: number
  lat: number
}

export function useApi() {
  const base = useRuntimeConfig().public.apiBase

  return {
    async imagesInBbox(minLng: number, minLat: number, maxLng: number, maxLat: number): Promise<ApiImageCore[]> {
      return await $fetch(`${base}/api/images`, { query: { bbox: `${minLng},${minLat},${maxLng},${maxLat}` } })
    },
    async imageDetail(id: string): Promise<ApiImageDetail> {
      return await $fetch(`${base}/api/images/${id}`)
    },
    async sequence(id: string): Promise<{ id: string, image_ids: string[] }> {
      return await $fetch(`${base}/api/sequences/${id}`)
    },
  }
}
