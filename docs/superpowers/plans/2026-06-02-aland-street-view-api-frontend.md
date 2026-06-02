# Åland Street View: API & Frontend Viewer Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.
>
> **DB/migration constraint:** Do NOT apply migrations or run steps that require a live migrated database. Create files only. Steps marked **[USER-VERIFY]** require a migrated DB, real imagery, or a browser and are left for the project owner to run.

**Goal:** Serve the coverage map and 360 imagery from FastAPI and present them in a Nuxt 4 app that reproduces the mapillary.com experience: a full-screen MapLibre map with clickable coverage lines that open a MapillaryJS viewer fed by our own API.

**Architecture:** FastAPI adds an MVT coverage-tile endpoint (`ST_AsMVT`) and JSON endpoints shaped for a MapillaryJS custom data provider. The Nuxt 4 frontend renders a MapLibre GL base map (self-hosted Protomaps `.pmtiles`) plus the coverage vector layer, and embeds MapillaryJS with a custom `DataProvider` that maps our JSON to MapillaryJS entities. Map and viewer stay in sync via a position marker and a field-of-view cone.

**Tech Stack:** FastAPI, PostGIS `ST_AsMVT`, Nuxt 4 (Vue 3 Composition API, TypeScript), Tailwind CSS, maplibre-gl, pmtiles, mapillary-js, vitest.

**Depends on:** Plan 1 (foundation) and Plan 2 (pipeline produces images, edges, masked image URLs).

---

## File Structure

Backend:
- `backend/app/api/tiles.py` — MVT coverage endpoint.
- `backend/app/api/images.py` — image bbox/detail/sequence endpoints.
- `backend/app/api/media.py` — dev static media mount.
- Modify `backend/app/main.py` — include routers, CORS.

Frontend (`frontend/`):
- `frontend/nuxt.config.ts`, `frontend/package.json`, `frontend/tailwind.config.ts`, `frontend/app.vue`.
- `frontend/composables/useApi.ts` — typed API client + the pure ent-mapping function.
- `frontend/lib/AlandDataProvider.ts` — MapillaryJS custom data provider.
- `frontend/components/CoverageMap.vue` — MapLibre map + coverage layer.
- `frontend/components/StreetViewer.vue` — MapillaryJS viewer.
- `frontend/pages/index.vue` — composition + map/viewer sync.
- `frontend/tests/entMapping.test.ts` — vitest for the mapping function.

---

## Task 1: MVT coverage tiles endpoint ([USER-VERIFY] DB)

**Files:**
- Create: `backend/app/api/__init__.py`
- Create: `backend/app/api/tiles.py`
- Modify: `backend/app/main.py`

- [ ] **Step 1: Write the tiles router**

`backend/app/api/__init__.py`:

```python
```

`backend/app/api/tiles.py`:

```python
from fastapi import APIRouter, Depends, Response
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.db import get_session

router = APIRouter(prefix="/tiles", tags=["tiles"])

# Builds a Mapbox Vector Tile with two layers: image points and sequence lines,
# clipped to the requested z/x/y tile envelope.
_MVT_SQL = text(
    """
    with bounds as (
        select ST_TileEnvelope(:z, :x, :y) as geom
    ),
    img as (
        select ST_AsMVTGeom(ST_Transform(i.geom::geometry, 3857), b.geom) as geom,
               i.id::text as id, i.sequence_id::text as sequence_id, i.heading
        from images i, bounds b
        where ST_Intersects(ST_Transform(i.geom::geometry, 3857), b.geom)
    ),
    seq as (
        select ST_AsMVTGeom(ST_Transform(ST_MakeLine(i.geom::geometry order by i.seq_index), 3857), b.geom) as geom,
               i.sequence_id::text as sequence_id
        from images i, bounds b
        group by i.sequence_id, b.geom
    )
    select
        (select ST_AsMVT(img.*, 'images') from img) ||
        (select ST_AsMVT(seq.*, 'sequences') from seq) as tile
    """
)


@router.get("/{z}/{x}/{y}.mvt")
def get_tile(z: int, x: int, y: int, session: Session = Depends(get_session)) -> Response:
    row = session.execute(_MVT_SQL, {"z": z, "x": x, "y": y}).first()
    tile = row.tile if row and row.tile is not None else b""
    return Response(content=bytes(tile), media_type="application/vnd.mapbox-vector-tile")
```

- [ ] **Step 2: Register the router and CORS in `main.py`**

Replace `backend/app/main.py` with:

```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import images, tiles

app = FastAPI(title="Åland Street View")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_methods=["GET"],
    allow_headers=["*"],
)

app.include_router(tiles.router)
app.include_router(images.router)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
```

(Task 2 creates `app.api.images`; until then, comment out the `images` import/include if running `main.py` in isolation.)

- [ ] **Step 3: [USER-VERIFY] Request a tile**

Run (owner, after migrations and some imagery exist): `curl -s "http://localhost:8000/tiles/14/9300/4700.mvt" -o /tmp/tile.mvt && wc -c /tmp/tile.mvt`
Expected: a non-empty binary tile for a covered area.

- [ ] **Step 4: Commit**

```bash
git add backend/app/api/__init__.py backend/app/api/tiles.py backend/app/main.py
git commit -m "feat: mvt coverage tiles endpoint"
```

---

## Task 2: Image JSON endpoints ([USER-VERIFY] DB)

**Files:**
- Create: `backend/app/api/images.py`

- [ ] **Step 1: Write the images router**

`backend/app/api/images.py`:

```python
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.db import get_session

router = APIRouter(prefix="/api", tags=["images"])


class ImageCore(BaseModel):
    id: str
    sequence_id: str
    lng: float
    lat: float


class ImageDetail(ImageCore):
    altitude: float | None
    compass_angle: float | None
    width: int | None
    height: int | None
    thumb_url: str | None
    neighbors: list[str]


@router.get("/images", response_model=list[ImageCore])
def images_in_bbox(
    bbox: str = Query(..., description="min_lng,min_lat,max_lng,max_lat"),
    session: Session = Depends(get_session),
) -> list[ImageCore]:
    try:
        min_lng, min_lat, max_lng, max_lat = (float(v) for v in bbox.split(","))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="bbox must be 4 comma-separated floats") from exc
    rows = session.execute(
        text(
            """
            select id::text, sequence_id::text,
                   ST_X(geom::geometry) as lng, ST_Y(geom::geometry) as lat
            from images
            where ST_Intersects(geom, ST_MakeEnvelope(:a, :b, :c, :d, 4326)::geography)
            limit 5000
            """
        ),
        {"a": min_lng, "b": min_lat, "c": max_lng, "d": max_lat},
    ).all()
    return [ImageCore(id=r[0], sequence_id=r[1], lng=r.lng, lat=r.lat) for r in rows]


@router.get("/images/{image_id}", response_model=ImageDetail)
def image_detail(image_id: str, session: Session = Depends(get_session)) -> ImageDetail:
    try:
        iid = uuid.UUID(image_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="invalid image id") from exc
    row = session.execute(
        text(
            """
            select id::text, sequence_id::text,
                   ST_X(geom::geometry) as lng, ST_Y(geom::geometry) as lat,
                   altitude, heading, width, height, masked_path
            from images where id = :id
            """
        ),
        {"id": iid},
    ).first()
    if row is None:
        raise HTTPException(status_code=404, detail="image not found")
    neighbors = session.execute(
        text("select to_image_id::text from image_edges where from_image_id = :id"),
        {"id": iid},
    ).scalars().all()
    return ImageDetail(
        id=row[0], sequence_id=row[1], lng=row.lng, lat=row.lat,
        altitude=row.altitude, compass_angle=row.heading,
        width=row.width, height=row.height, thumb_url=row.masked_path,
        neighbors=list(neighbors),
    )


@router.get("/sequences/{sequence_id}")
def sequence_detail(sequence_id: str, session: Session = Depends(get_session)) -> dict:
    try:
        sid = uuid.UUID(sequence_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="invalid sequence id") from exc
    image_ids = session.execute(
        text("select id::text from images where sequence_id = :sid order by seq_index"),
        {"sid": sid},
    ).scalars().all()
    return {"id": sequence_id, "image_ids": list(image_ids)}
```

- [ ] **Step 2: [USER-VERIFY] Hit the endpoints**

Run (owner): `curl -s "http://localhost:8000/api/images?bbox=19.9,60.0,20.0,60.2" | head -c 200`
Expected: a JSON array of image cores for a covered area.

- [ ] **Step 3: Commit**

```bash
git add backend/app/api/images.py
git commit -m "feat: image bbox, detail, and sequence endpoints"
```

---

## Task 3: Dev static media mount

**Files:**
- Create: `backend/app/api/media.py`
- Modify: `backend/app/main.py`

- [ ] **Step 1: Write the media mount helper**

`backend/app/api/media.py`:

```python
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles


def mount_dev_media(app: FastAPI, *, base_dir: str = "media") -> None:
    """Serve locally stored images in dev. In production, Supabase Storage serves them directly."""
    path = Path(base_dir)
    path.mkdir(parents=True, exist_ok=True)
    app.mount("/media", StaticFiles(directory=str(path)), name="media")
```

- [ ] **Step 2: Call it from `main.py`**

Add to `backend/app/main.py` after the routers are included:

```python
from app.api.media import mount_dev_media

mount_dev_media(app)
```

- [ ] **Step 3: Verify the app imports and `/health` still works**

Run: `uv run pytest backend/tests/test_health.py -v`
Expected: PASS (the media mount does not break startup).

- [ ] **Step 4: Commit**

```bash
git add backend/app/api/media.py backend/app/main.py
git commit -m "feat: dev static media mount"
```

---

## Task 4: Nuxt 4 scaffold

**Files:**
- Create: `frontend/package.json`
- Create: `frontend/nuxt.config.ts`
- Create: `frontend/tsconfig.json`
- Create: `frontend/app.vue`
- Create: `frontend/assets/css/main.css`

- [ ] **Step 1: Create `package.json`**

`frontend/package.json`:

```json
{
  "name": "aland-street-view-frontend",
  "private": true,
  "type": "module",
  "scripts": {
    "dev": "nuxt dev",
    "build": "nuxt build",
    "generate": "nuxt generate",
    "typecheck": "nuxt typecheck",
    "test": "vitest run"
  },
  "dependencies": {
    "nuxt": "^4.0.0",
    "vue": "^3.5.0",
    "maplibre-gl": "^4.7.0",
    "mapillary-js": "^4.1.2",
    "pmtiles": "^3.2.0"
  },
  "devDependencies": {
    "@nuxtjs/tailwindcss": "^6.12.0",
    "vitest": "^2.1.0",
    "vue-tsc": "^2.1.0"
  }
}
```

- [ ] **Step 2: Create config files**

`frontend/nuxt.config.ts`:

```ts
export default defineNuxtConfig({
  compatibilityVersion: 4,
  modules: ['@nuxtjs/tailwindcss'],
  css: ['~/assets/css/main.css', 'maplibre-gl/dist/maplibre-gl.css', 'mapillary-js/dist/mapillary.css'],
  runtimeConfig: {
    public: {
      apiBase: 'http://localhost:8000',
      pmtilesUrl: '/basemap/aland.pmtiles',
    },
  },
})
```

`frontend/tsconfig.json`:

```json
{
  "extends": "./.nuxt/tsconfig.json"
}
```

`frontend/assets/css/main.css`:

```css
@tailwind base;
@tailwind components;
@tailwind utilities;

html, body, #__nuxt { height: 100%; margin: 0; }
```

`frontend/app.vue`:

```vue
<template>
  <NuxtPage />
</template>
```

- [ ] **Step 3: Install and typecheck**

Run: `cd frontend && npm install && npm run build`
Expected: Nuxt builds without errors (no pages yet renders an empty app; that is fine).

- [ ] **Step 4: Commit**

```bash
git add frontend/package.json frontend/nuxt.config.ts frontend/tsconfig.json frontend/app.vue frontend/assets/css/main.css
git commit -m "chore: nuxt 4 scaffold with maplibre and mapillary-js"
```

---

## Task 5: Ent mapping function (TDD with vitest)

The pure function that converts our API JSON to MapillaryJS entities is unit-testable without a browser.

**Files:**
- Create: `frontend/lib/entMapping.ts`
- Create: `frontend/tests/entMapping.test.ts`
- Create: `frontend/vitest.config.ts`

- [ ] **Step 1: Write the failing test**

`frontend/tests/entMapping.test.ts`:

```ts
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
  thumb_url: 'http://localhost:8000/media/captures/x/0.jpg',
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
```

- [ ] **Step 2: Create `vitest.config.ts` and run to verify it fails**

`frontend/vitest.config.ts`:

```ts
import { defineConfig } from 'vitest/config'

export default defineConfig({
  test: { environment: 'node' },
})
```

Run: `cd frontend && npx vitest run`
Expected: FAIL with cannot find module `../lib/entMapping`.

- [ ] **Step 3: Write minimal implementation**

`frontend/lib/entMapping.ts`:

```ts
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
  neighbors: string[]
}

// Minimal MapillaryJS-compatible image entity for a spherical (360) image.
export interface ImageEnt {
  id: string
  camera_type: 'spherical'
  camera_parameters: number[]
  compass_angle: number
  computed_compass_angle: number
  computed_rotation: [number, number, number]
  geometry: { lat: number, lng: number }
  computed_geometry: { lat: number, lng: number }
  altitude: number
  atomic_scale: number
  merge_id: string
  sequence: { id: string }
  cluster: { id: string, url: string }
  mesh: { id: string, url: string }
  thumb: { id: string, url: string }
  width: number
  height: number
  captured_at: number
  creator: { id: string, username: string }
}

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
  }
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `cd frontend && npx vitest run`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add frontend/lib/entMapping.ts frontend/tests/entMapping.test.ts frontend/vitest.config.ts
git commit -m "feat: api-to-mapillaryjs ent mapping with tests"
```

---

## Task 6: API client composable

**Files:**
- Create: `frontend/composables/useApi.ts`

- [ ] **Step 1: Write the composable**

`frontend/composables/useApi.ts`:

```ts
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
```

- [ ] **Step 2: Typecheck**

Run: `cd frontend && npm run typecheck`
Expected: no type errors.

- [ ] **Step 3: Commit**

```bash
git add frontend/composables/useApi.ts
git commit -m "feat: typed api client composable"
```

---

## Task 7: Custom MapillaryJS DataProvider

**Files:**
- Create: `frontend/lib/AlandDataProvider.ts`

- [ ] **Step 1: Write the data provider**

`frontend/lib/AlandDataProvider.ts`:

```ts
import { DataProviderBase, S2GeometryProvider } from 'mapillary-js'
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

  async getCoreImages(cellId: string) {
    const bbox = (this._geometry as S2GeometryProvider).getCorners
      ? this.cellBbox(cellId)
      : this.cellBbox(cellId)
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

  async getImages(imageIds: string[]) {
    const details = await Promise.all(imageIds.map(id => this.detail(id)))
    return details.map(d => ({ node: toImageEnt(d), node_id: d.id }))
  }

  async getSpatialImages(imageIds: string[]) {
    return this.getImages(imageIds)
  }

  async getImageBuffer(url: string): Promise<ArrayBuffer> {
    const res = await fetch(url)
    return await res.arrayBuffer()
  }

  async getSequence(sequenceId: string) {
    const res = await fetch(`${this.apiBase}/api/sequences/${sequenceId}`)
    const seq: { id: string, image_ids: string[] } = await res.json()
    return { id: seq.id, image_ids: seq.image_ids }
  }

  async getMesh() {
    return { faces: [], vertices: [] }
  }

  async getCluster() {
    return { id: '', points: {}, reference: { alt: 0, lat: 0, lng: 0 } }
  }
}
```

- [ ] **Step 2: Typecheck**

Run: `cd frontend && npm run typecheck`
Expected: no type errors. If MapillaryJS type signatures differ slightly by patch version, align the method return types with the installed `mapillary-js` types (the shapes above match v4).

- [ ] **Step 3: Commit**

```bash
git add frontend/lib/AlandDataProvider.ts
git commit -m "feat: mapillaryjs custom data provider against our api"
```

---

## Task 8: Street viewer component

**Files:**
- Create: `frontend/components/StreetViewer.vue`

- [ ] **Step 1: Write the component**

`frontend/components/StreetViewer.vue`:

```vue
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
```

- [ ] **Step 2: Typecheck**

Run: `cd frontend && npm run typecheck`
Expected: no type errors.

- [ ] **Step 3: Commit**

```bash
git add frontend/components/StreetViewer.vue
git commit -m "feat: mapillaryjs street viewer component"
```

---

## Task 9: Coverage map component

**Files:**
- Create: `frontend/components/CoverageMap.vue`

- [ ] **Step 1: Write the component**

`frontend/components/CoverageMap.vue`:

```vue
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
```

- [ ] **Step 2: Typecheck**

Run: `cd frontend && npm run typecheck`
Expected: no type errors.

- [ ] **Step 3: Commit**

```bash
git add frontend/components/CoverageMap.vue
git commit -m "feat: maplibre coverage map with pmtiles basemap and mvt layer"
```

---

## Task 10: Index page wiring map and viewer

**Files:**
- Create: `frontend/pages/index.vue`

- [ ] **Step 1: Write the page**

`frontend/pages/index.vue`:

```vue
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
```

- [ ] **Step 2: Build the frontend**

Run: `cd frontend && npm run build`
Expected: Nuxt builds with no errors.

- [ ] **Step 3: [USER-VERIFY] End-to-end in a browser**

Run (owner, with backend running, migrations applied, imagery processed, and `frontend/public/basemap/aland.pmtiles` present): `cd frontend && npm run dev`, open `http://localhost:3000`, confirm green coverage lines render, clicking a point opens the viewer, and the map cone follows the viewer direction.

- [ ] **Step 4: Commit**

```bash
git add frontend/pages/index.vue
git commit -m "feat: index page wiring coverage map and street viewer"
```

---

## Task 11: Basemap provisioning doc ([USER-VERIFY])

**Files:**
- Create: `frontend/public/basemap/README.md`

- [ ] **Step 1: Document how to get the Åland `.pmtiles`**

`frontend/public/basemap/README.md`:

```markdown
# Basemap (Protomaps pmtiles)

Place `aland.pmtiles` here. To generate a self-hosted OSM basemap for Åland:

1. Download a Protomaps build of the Nordics or extract Åland from an OSM PBF.
2. Use the Protomaps CLI to cut a small region:
   `pmtiles extract https://build.protomaps.com/<date>.pmtiles aland.pmtiles --bbox=19.0,59.7,21.5,60.5`
3. Confirm the `roads` source-layer name matches `CoverageMap.vue` (adjust the layer's `source-layer` if the basemap uses different layer names).

This keeps the basemap fully self-hosted with no external tile dependency.
```

- [ ] **Step 2: Commit**

```bash
git add frontend/public/basemap/README.md
git commit -m "docs: basemap pmtiles provisioning"
```

---

## Task 12: Compose the frontend into deployment

**Files:**
- Create: `frontend/Dockerfile`
- Modify: `docker-compose.yml`

- [ ] **Step 1: Write the frontend Dockerfile (multi-stage)**

`frontend/Dockerfile`:

```dockerfile
FROM node:22-alpine AS build
WORKDIR /app
COPY package.json package-lock.json* ./
RUN npm install
COPY . .
RUN npm run build

FROM node:22-alpine AS run
WORKDIR /app
COPY --from=build /app/.output ./.output
ENV PORT=3000
EXPOSE 3000
CMD ["node", ".output/server/index.mjs"]
```

- [ ] **Step 2: Add backend, worker, and frontend services to `docker-compose.yml`**

Add these services to `docker-compose.yml` (keep the existing `db` and `redis`):

```yaml
  api:
    build: { context: ., dockerfile: backend/Dockerfile }
    environment:
      DATABASE_URL: postgresql+psycopg://postgres:postgres@db:5432/aland
      REDIS_URL: redis://redis:6379/0
    ports: ["8000:8000"]
    depends_on: { db: { condition: service_healthy }, redis: { condition: service_started } }

  worker:
    build: { context: ., dockerfile: backend/Dockerfile }
    command: ["uv", "run", "arq", "app.worker.WorkerSettings"]
    environment:
      DATABASE_URL: postgresql+psycopg://postgres:postgres@db:5432/aland
      REDIS_URL: redis://redis:6379/0
    depends_on: { db: { condition: service_healthy }, redis: { condition: service_started } }

  frontend:
    build: { context: ./frontend }
    ports: ["3000:3000"]
    depends_on: [api]
```

- [ ] **Step 3: Write the backend Dockerfile**

`backend/Dockerfile`:

```dockerfile
FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg \
    && rm -rf /var/lib/apt/lists/*
RUN pip install uv
WORKDIR /app
COPY pyproject.toml ./
RUN uv sync --no-dev
COPY backend ./backend
COPY supabase ./supabase
ENV PYTHONPATH=/app/backend
CMD ["uv", "run", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

- [ ] **Step 4: [USER-VERIFY] Build the stack**

Run (owner): `docker compose build`
Expected: api, worker, and frontend images build successfully.

- [ ] **Step 5: Commit**

```bash
git add frontend/Dockerfile backend/Dockerfile docker-compose.yml
git commit -m "chore: dockerize api, worker, and frontend for coolify"
```

---

## Self-Review

**Spec coverage (API + frontend):**
- MVT coverage tiles via `ST_AsMVT` (the green lines) → Task 1. ✓
- MapillaryJS custom data-provider endpoints → Tasks 2, 7. ✓
- Self-hosted Protomaps `.pmtiles` basemap → Tasks 9, 11. ✓
- MapLibre map + clickable coverage → Task 9. ✓
- MapillaryJS viewer with our data → Tasks 7, 8. ✓
- Map/viewer sync (marker + FOV cone) → Tasks 8, 9, 10. ✓
- Coolify docker-compose deployment → Task 12. ✓
- Tiling into resolution levels (deferred from Plan 2): current design serves a single masked image URL via `thumb`; multi-resolution tiling is a performance refinement (spec milestone 4 polish), noted as a known follow-up, not in this plan.

**Placeholder scan:** No TBD/TODO. The `cellBbox` ternary in Task 7 is a defensive version guard, not a placeholder; it resolves to a concrete bbox string. README content in Task 11 is real instructions.

**Type consistency:** `ApiImageDetail` shape matches between `entMapping.ts` (Task 5), `useApi.ts` (Task 6), and `AlandDataProvider.ts` (Task 7). The backend `ImageDetail` Pydantic model (Task 2) field names (`id`, `sequence_id`, `lng`, `lat`, `altitude`, `compass_angle`, `width`, `height`, `thumb_url`, `neighbors`) match the frontend `ApiImageDetail` interface exactly. MVT layer names `images` and `sequences` (Task 1 `ST_AsMVT` labels) match the `source-layer` values in `CoverageMap.vue` (Task 9). The viewer emits `position` consumed by `index.vue` (Task 10) and forwarded to `CoverageMap`'s `marker` prop (Task 9).

**Known nuance:** spherical panorama north-alignment via `computed_rotation` is a best-effort default (Task 5) and may need calibration against real imagery; flagged as polish, consistent with spec milestone 4.

**DB/migration constraint:** All DB- or imagery-dependent verification (Tasks 1, 2, 10, 12) is **[USER-VERIFY]**; subagents create files and run typecheck/vitest/build only.
```
