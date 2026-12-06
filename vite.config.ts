import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

import { demoApiPlugin } from './mock/server'
import { tokenAnalysisPlugin } from './configs/vite/tokenAnalysisPlugin'

export default defineConfig(({ mode }) => ({
  plugins: [vue(), tokenAnalysisPlugin(), ...(mode === 'development' ? [demoApiPlugin()] : [])],
  resolve: {
    alias: {
      '@': new URL('./src', import.meta.url).pathname,
    },
  },
}))
