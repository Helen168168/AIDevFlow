import { defineConfig, loadEnv } from 'vite'
import vue from '@vitejs/plugin-vue'

import { demoApiPlugin } from './mock/server'
import { tokenAnalysisPlugin } from './configs/vite/tokenAnalysisPlugin'

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), '')
  return {
    plugins: [
      vue(),
      tokenAnalysisPlugin(),
      ...(mode === 'development' && env.VITE_USE_MOCK === 'true' ? [demoApiPlugin()] : []),
    ],
    server: {
      proxy: {
        '/api': {
          target: 'http://127.0.0.1:8001',
          changeOrigin: true,
        },
      },
    },
    resolve: {
      alias: {
        '@': new URL('./src', import.meta.url).pathname,
      },
    },
  }
})
