import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

export default defineConfig({
  plugins: [vue()],
  server: {
    port: 5173, // Frontend runs on 5173
    proxy: {
      '/api': {
        target: 'http://127.0.0.1:4321', // Backend still on 4321
        changeOrigin: true,
        secure: false,
      }
    }
  }
})

