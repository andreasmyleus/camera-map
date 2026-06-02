# Åland Street View: Design Spec

Date: 2026-06-02
Status: Approved (design), pending implementation plan

## Problem

The only street-level imagery of Åland in Google Street View is from 2011, and Google has no plans to return. The goal is a self-owned, comprehensive, up-to-date 360 street view covering Åland's road network, with the look and feel of mapillary.com but running entirely on our own stack.

## Goals

- Cover essentially the whole Åland road network systematically (not a hobby subset).
- Own the data and the platform end to end (no dependency on Meta or any third-party cloud for serving).
- Reproduce the Mapillary web app experience: a full-screen map with clickable coverage lines that open a smooth 360 viewer.
- Capture 360 imagery from our own sources and process it ourselves.

## Non-Goals

- Training custom ML models (we use existing open models for anonymization).
- Building a custom 360 WebGL viewer from scratch (we reuse MapillaryJS, MIT-licensed).
- Mobile capture apps (capture tooling is a simple desktop/CLI uploader for now).

## Key Decisions

- **Viewer:** MapillaryJS (MIT). Its v4 custom data provider (`DataProviderBase`) renders our own imagery from our own API with no access token. This gives the Mapillary look and the smooth image-to-image 360 navigation for free.
- **Base map:** MapLibre GL with a self-hosted OSM style served from a single Protomaps `.pmtiles` file on Coolify. No external tile dependency.
- **Coverage layer ("the green lines"):** vector tiles (MVT) generated from PostGIS via `ST_AsMVT`, served by FastAPI and added as a MapLibre source/layer. This is exactly how mapillary.com renders coverage (`tiles.mapillary.com/.../mly2/{z}/{x}/{y}`).
- **Backend:** FastAPI. **Frontend:** Nuxt 4 (Composition API, TypeScript, Tailwind).
- **Data store:** Supabase (Postgres with PostGIS enabled, plus Supabase Storage for images and tiles). Use the Supabase client rather than raw SQL where practical.
- **Queue:** Redis + arq for asynchronous processing workers.
- **Deployment:** the user's own Coolify instance via docker-compose (FastAPI, arq worker, Redis, Nuxt as containers).
- **Delivery strategy:** cloud-native from the start (raw captures uploaded to object storage, background workers process, full pipeline).
- **Anonymization:** mandatory. Faces and license plates are blurred in the pipeline (GDPR; Åland is in the EU/Finland).

## Architecture: Component & Data Flow

1. **Capture (in the car):** a 360 camera plus GPS produces equirectangular video (or an image series) and a GPS track (GPX or embedded telemetry). Camera choice is deliberately left open; the pipeline only requires equirectangular frames plus a GPS track.
2. **Upload:** a small Python CLI uploads the raw files to Supabase Storage, creates a `captures` row, and enqueues a processing job.
3. **Processing (async arq workers):** frame extraction, GPS matching, anonymization, sequence graph build, and tile generation.
4. **Storage:** Supabase Storage for images (original, masked, tiles); PostGIS for sequences, images, and graph edges.
5. **API (FastAPI):** serves MVT coverage tiles and the MapillaryJS data-provider endpoints.
6. **Frontend (Nuxt 4 + MapLibre + MapillaryJS):** full-screen map with the coverage layer; clicking opens the 360 viewer; map and viewer stay in sync.

## Data Model (Supabase Postgres + PostGIS)

All schema changes are delivered as idempotent migrations (`if not exists`, guarded constraints, etc.).

- **`captures`**: `id`, `captured_at`, `camera`, `raw_object_path`, `status` (`uploaded` | `processing` | `done` | `failed`).
- **`sequences`**: `id`, `capture_id`, `created_at`, `name`, `road_ref` (nullable). A sequence is one continuous drive.
- **`images`**: `id`, `sequence_id`, `seq_index`, `geom` (`geography(Point, 4326)`), `captured_at`, `heading` (compass degrees), `altitude`, `original_path`, `masked_path`, `tiles_prefix`, `width`, `height`, `is_masked`.
- **`image_edges`** (the navigation graph): `from_image_id`, `to_image_id`, `kind` (`sequence` = next/previous within a drive, `spatial` = nearby image from another drive, e.g. at an intersection), `distance_m`, `bearing`.
- **`processing_jobs`**: `id`, `capture_id`, `kind`, `status`, `error`.

Indexes: GiST spatial index on `images.geom` for map bbox queries and nearest-neighbour lookups (used to build `spatial` edges and to jump between crossing drives).

## Ingest & Processing Pipeline

Upload tool (Python CLI): takes raw 360 video plus GPS track, uploads raw files to Supabase Storage, creates a `captures` row, enqueues a job.

Worker (Redis + arq). Each step records status so a capture can be safely re-run:

1. **Frame extraction (FFmpeg):** sample frames by distance via GPS (roughly one frame every 2 to 4 m) so coverage is even regardless of speed.
2. **GPS matching:** interpolate position and timestamp for each frame from the track; compute `heading` from the direction between consecutive points.
3. **Anonymization (mandatory):** run an existing open detection model to blur faces and license plates on the equirectangular image. No model training required.
4. **Tiling:** generate a few resolution levels (thumb / medium / full), plus optionally tiled full resolution, so the viewer loads quickly.
5. **Graph build:** connect consecutive frames within a drive (`sequence` edges) and spatially nearby frames across drives via PostGIS nearest-neighbour (`spatial` edges), enabling turns at intersections.
6. **Persist:** write rows to PostGIS, set capture status to `done`.

## API (FastAPI)

- `POST /captures` plus upload: register a capture, enqueue an arq job.
- `GET /tiles/{z}/{x}/{y}.mvt`: vector tiles from PostGIS via `ST_AsMVT` containing sequence lines and image points. This renders the coverage ("green lines").
- **Data-provider endpoints** consumed by the MapillaryJS custom provider: fetch image (geometry, heading, neighbour edges, image URLs per resolution), fetch sequence, fetch images within a tile/area. Responses match the MapillaryJS `ent` format.
- Image URLs point to Supabase Storage (masked images and tiles).

## Frontend (Nuxt 4)

- Full-screen MapLibre GL map; base map is a self-hosted Protomaps `.pmtiles` OSM style (single file on Coolify, no external tile dependency).
- Vector-tile layer from `/tiles` providing clickable sequence lines and points.
- Clicking opens the MapillaryJS panel (custom data provider against FastAPI) with smooth 360 navigation.
- Map and viewer are synced: a position marker plus a field-of-view cone follow the viewer's bearing; navigating in the viewer moves the marker.
- Tailwind CSS, Composition API, TypeScript.

## Privacy & Compliance

- Face and license-plate blurring is a mandatory pipeline step (GDPR; EU/Finland).
- A simple "report image" function supports takedown requests.

## Testing

- Unit-test each pipeline step against a short sample video plus GPX.
- Contract-test the API responses against the MapillaryJS data-provider format.
- One end-to-end test that loads a known sequence in the viewer.

## Deployment

- Coolify plus docker-compose: FastAPI, arq worker, Redis, Nuxt.
- Data in Supabase: Postgres with PostGIS, plus Storage.

## MVP Milestones

1. One driven road taken end to end through the pipeline and visible in the viewer (proves the hardest integration: MapillaryJS custom data provider against our own data).
2. All of Mariehamn covered.
3. The main Åland road network covered.
4. Polish: search, share links, forward/backward direction handling.

## Optional / Future

- Mirror raw imagery to KartaView (CC BY-SA, independent of Meta) for reach in the open ecosystem, without giving up ownership. Upload to any platform is non-exclusive, so this can coexist with the self-hosted service.
