import {
  DataProviderBase,
  S2GeometryProvider,
  type ClusterContract,
  type CoreImagesContract,
  type ImagesContract,
  type MeshContract,
  type SequenceContract,
  type SpatialImagesContract,
} from 'mapillary-js'
import { toImageEnt, type ApiImageDetail } from './entMapping'

// Feeds MapillaryJS from our own FastAPI backend. No access token; all data is ours.
export class AlandDataProvider extends DataProviderBase {
  constructor(private apiBase: string) {
    super(new S2GeometryProvider())
  }

  private async detail(id: string): Promise<ApiImageDetail> {
    const res = await fetch(`${this.apiBase}/api/images/${id}`)
    return await res.json()
  }

  override async getCoreImages(cellId: string): Promise<CoreImagesContract> {
    const bbox = this.cellBbox(cellId)
    const res = await fetch(`${this.apiBase}/api/images?bbox=${bbox}`)
    const cores: Array<{ id: string, sequence_id: string, lng: number, lat: number }> = await res.json()
    return {
      cell_id: cellId,
      images: cores.map(c => ({
        id: c.id,
        geometry: { lat: c.lat, lng: c.lng },
        sequence: { id: c.sequence_id },
        computed_geometry: { lat: c.lat, lng: c.lng },
      })),
    }
  }

  private cellBbox(cellId: string): string {
    const vertices = this._geometry.getVertices(cellId)
    const lngs = vertices.map(v => v.lng)
    const lats = vertices.map(v => v.lat)
    return `${Math.min(...lngs)},${Math.min(...lats)},${Math.max(...lngs)},${Math.max(...lats)}`
  }

  override async getImages(imageIds: string[]): Promise<ImagesContract> {
    const details = await Promise.all(imageIds.map(id => this.detail(id)))
    return details.map(d => ({ node: toImageEnt(d), node_id: d.id }))
  }

  override async getSpatialImages(imageIds: string[]): Promise<SpatialImagesContract> {
    return this.getImages(imageIds)
  }

  override async getImageBuffer(url: string): Promise<ArrayBuffer> {
    const res = await fetch(url)
    return await res.arrayBuffer()
  }

  override async getSequence(sequenceId: string): Promise<SequenceContract> {
    const res = await fetch(`${this.apiBase}/api/sequences/${sequenceId}`)
    const seq: { id: string, image_ids: string[] } = await res.json()
    return { id: seq.id, image_ids: seq.image_ids }
  }

  override async getMesh(): Promise<MeshContract> {
    return { faces: [], vertices: [] }
  }

  override async getCluster(): Promise<ClusterContract> {
    return { id: '', points: {}, reference: { alt: 0, lat: 0, lng: 0 } }
  }
}
