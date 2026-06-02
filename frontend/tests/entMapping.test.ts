import { describe, expect, it } from 'vitest'
import { toImageEnt, type ApiImageDetail } from '../lib/entMapping'

const api: ApiImageDetail = {
  id: 'img-1',
  sequence_id: 'seq-1',
  lng: 19.9,
  lat: 60.0,
  altitude: 5,
  compass_angle: 90,
  width: 5760,
  height: 2880,
  thumb_url: 'http://localhost:8000/media/captures/x/0/full.jpg',
  preview_url: 'http://localhost:8000/media/captures/x/0/preview.jpg',
  neighbors: ['img-2'],
}

describe('toImageEnt', () => {
  it('maps a spherical image with geometry and thumb url', () => {
    const ent = toImageEnt(api)
    expect(ent.id).toBe('img-1')
    expect(ent.camera_type).toBe('spherical')
    expect(ent.camera_parameters).toEqual([])
    expect(ent.geometry).toEqual({ lat: 60.0, lng: 19.9 })
    expect(ent.compass_angle).toBe(90)
    expect(ent.thumb.url).toBe(api.thumb_url)
    expect(ent.sequence.id).toBe('seq-1')
  })
})
