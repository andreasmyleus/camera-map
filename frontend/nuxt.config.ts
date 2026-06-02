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
