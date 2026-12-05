import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

import { demoApiPlugin } from './mock/server'

export default defineConfig(({ mode }) => ({
  plugins: [vue(), ...(mode === 'development' ? [demoApiPlugin()] : [])],
  resolve: {
    alias: {
      '@': new URL('./src', import.meta.url).pathname,
    },
  },
}))
