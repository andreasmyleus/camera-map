import type { ImageEnt } from 'mapillary-js'

export interface ApiImageDetail {
  id: string
  sequence_id: string
  lng: number
  lat: number
  altitude: number | null
  compass_angle: number | null
  width: number | null
  height: number | null
  thumb_url: string | null
  preview_url: string | null
  neighbors: string[]
}

// Build a full MapillaryJS ImageEnt for a spherical (360) image from our API detail.
export function toImageEnt(api: ApiImageDetail): ImageEnt {
  const compass = api.compass_angle ?? 0
  return {
    id: api.id,
    camera_type: 'spherical',
    camera_parameters: [],
    compass_angle: compass,
    computed_compass_angle: compass,
    // Rotate the sphere about the vertical axis so north roughly aligns; calibration is a polish item.
    computed_rotation: [0, (compass * Math.PI) / 180, 0],
    geometry: { lat: api.lat, lng: api.lng },
    computed_geometry: { lat: api.lat, lng: api.lng },
    altitude: api.altitude ?? 0,
    atomic_scale: 1,
    merge_id: api.sequence_id,
    sequence: { id: api.sequence_id },
    cluster: { id: api.sequence_id, url: `cluster:${api.sequence_id}` },
    mesh: { id: `mesh:${api.id}`, url: `mesh:${api.id}` },
    thumb: { id: `thumb:${api.id}`, url: api.thumb_url ?? '' },
    width: api.width ?? 5760,
    height: api.height ?? 2880,
    captured_at: 0,
    creator: { id: 'aland', username: 'aland' },
    owner: { id: 'aland' },
    exif_orientation: 1,
  }
}
