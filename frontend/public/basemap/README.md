# Basemap (Protomaps pmtiles)

Place `aland.pmtiles` here. To generate a self-hosted OSM basemap for Åland:

1. Download a Protomaps build of the Nordics or extract Åland from an OSM PBF.
2. Use the Protomaps CLI to cut a small region:
   `pmtiles extract https://build.protomaps.com/<date>.pmtiles aland.pmtiles --bbox=19.0,59.7,21.5,60.5`
3. Confirm the `roads` source-layer name matches `CoverageMap.vue` (adjust the layer's `source-layer` if the basemap uses different layer names).

This keeps the basemap fully self-hosted with no external tile dependency.
