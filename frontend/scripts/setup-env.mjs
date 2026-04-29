/**
 * Cria .env a partir de .env.example, sem sobrescrever.
 * Para produção, copie manualmente .env.production.example -> .env.production
 * (evita criar um .env.production com placeholder que sobrescreva o .env no build).
 * Uso: node scripts/setup-env.mjs
 */
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const root = path.join(path.dirname(fileURLToPath(import.meta.url)), '..')
const src = path.join(root, '.env.example')
const dest = path.join(root, '.env')

if (fs.existsSync(dest)) {
  console.log('[setup-env] Mantido existente: .env')
  process.exit(0)
}
if (!fs.existsSync(src)) {
  console.warn('[setup-env] Não encontrado: .env.example')
  process.exit(1)
}
fs.copyFileSync(src, dest)
console.log('[setup-env] Criado .env — edite com a URL da API e os caminhos VITE_*.')
