// https://nuxt.com/docs/api/configuration/nuxt-config
export default defineNuxtConfig({
  compatibilityDate: '2026-12-01',
  devtools: { enabled: false },
  css: ['~/assets/main.css'],
  modules: [
    '@nuxt/ui',
    '@nuxt/eslint',
    'nuxt-open-fetch',
    '@pinia/nuxt'
  ],
  srcDir: 'src/',
  ssr: false,
  app: {
    head: {
      title: 'MedVoice',
      htmlAttrs: { lang: 'uk' }
    }
  },
  // Every used icon is bundled into the app, so it does not depend on another site.
  icon: {
    clientBundle: { scan: { globInclude: ['src/**/*.{vue,ts}'], globExclude: [] }, sizeLimitKb: 512 }
  },
  openFetch: {
    disableNuxtPlugin: true,
    clients: {
      backend: {
        // Chosen at run time, see useClinic.
        baseURL: '',
        schema: './src/openapi.json'
      }
    }
  },
  // http://clinic.localhost:3000 works like a clinic's site: the server sees the same host.
  nitro: {
    devProxy: Object.fromEntries(['/api', '/media'].map(path => [path, {target: `http://localhost:8000${path}`, ws: true}]))
  },
  devServer: { host: process.env.TAURI_DEV_HOST || 'localhost' },
  vite: {
    // Better support for Tauri CLI output
    clearScreen: false,
    // Enable environment variables
    // Additional environment variables can be found at
    // https://v2.tauri.app/reference/environment-variables/
    envPrefix: ['VITE_', 'TAURI_'],
    server: {
      // Tauri requires a consistent port
      strictPort: true,
    },
    resolve: {
      alias: {
        html2canvas: 'html2canvas-pro'
      }
    }
  },

})
