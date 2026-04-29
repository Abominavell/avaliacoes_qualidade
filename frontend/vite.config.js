import { defineConfig, loadEnv } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), '')
  const publicBase =
    env.VITE_PUBLIC_BASE ||
    env.VITE_BASENAME ||
    '/avaliacoes_fornecedor/'

  if (mode === 'production') {
    const api = (env.VITE_API_URL || '').trim()
    if (!api || api.includes('SEU_DOMINIO_BACKEND')) {
      console.warn(
        '\n[Vite] Defina VITE_API_URL em .env.production (copie de .env.production.example).\n' +
          'Sem isso, o build pode apontar para a API errada.\n',
      )
    }
  }

  return {
    plugins: [react()],
    base: publicBase,
    server: {
      port: 5173,
      proxy: {
        '/api': {
          target: 'http://127.0.0.1:8000',
          changeOrigin: true,
        },
      },
    },
  }
})
