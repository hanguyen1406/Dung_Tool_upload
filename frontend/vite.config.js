import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  server: {
    port: 3000,
    proxy: {
      // Browser tool backend (Flask :5000)
      '/api': 'http://localhost:5000',
 
      // Upload tool backend (FastAPI :8000)
      '/scheduler': 'http://localhost:8000',
      '/devices':   'http://localhost:8000',
      '/settings':  'http://localhost:8000',
      '/accounts': 'http://localhost:8000'
    },
  },
  build: {
    outDir: '../templates/react',
  },
})
