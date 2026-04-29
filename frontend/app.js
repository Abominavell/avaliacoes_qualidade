import http from 'node:http'
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const __filename = fileURLToPath(import.meta.url)
const __dirname = path.dirname(__filename)

const distDir = path.join(__dirname, 'dist')
const appBase = (process.env.APP_BASE || '/avaliacoes_fornecedor').replace(/\/+$/, '')

const MIME_TYPES = {
  '.css': 'text/css; charset=utf-8',
  '.html': 'text/html; charset=utf-8',
  '.ico': 'image/x-icon',
  '.jpeg': 'image/jpeg',
  '.jpg': 'image/jpeg',
  '.js': 'application/javascript; charset=utf-8',
  '.json': 'application/json; charset=utf-8',
  '.png': 'image/png',
  '.svg': 'image/svg+xml',
  '.webp': 'image/webp',
}

function sendFile(res, filePath) {
  fs.readFile(filePath, (err, data) => {
    if (err) {
      res.writeHead(404, { 'Content-Type': 'text/plain; charset=utf-8' })
      res.end('Not found')
      return
    }

    const ext = path.extname(filePath).toLowerCase()
    res.writeHead(200, {
      'Content-Type': MIME_TYPES[ext] || 'application/octet-stream',
      'Cache-Control': ext === '.html' ? 'no-cache' : 'public, max-age=31536000, immutable',
    })
    res.end(data)
  })
}

function normalizeRequestPath(urlPath) {
  const pathOnly = decodeURIComponent((urlPath || '/').split('?')[0] || '/')
  if (pathOnly.startsWith(`${appBase}/`)) return pathOnly.slice(appBase.length)
  if (pathOnly === appBase) return '/'
  return pathOnly
}

function toRelativePath(p) {
  return String(p || '/').replace(/^\/+/, '')
}

const server = http.createServer((req, res) => {
  const requestPath = normalizeRequestPath(req.url)
  const relativePath = toRelativePath(requestPath)
  let filePath = path.join(distDir, relativePath)

  if (!filePath.startsWith(distDir)) {
    res.writeHead(403, { 'Content-Type': 'text/plain; charset=utf-8' })
    res.end('Forbidden')
    return
  }

  fs.stat(filePath, (err, stats) => {
    if (!err && stats.isDirectory()) {
      filePath = path.join(filePath, 'index.html')
      return sendFile(res, filePath)
    }

    if (!err && stats.isFile()) {
      return sendFile(res, filePath)
    }

    // SPA fallback para rotas do React Router.
    return sendFile(res, path.join(distDir, 'index.html'))
  })
})

const port = Number(process.env.PORT || 3000)
server.listen(port)
