#!/bin/sh
# Build no cPanel/SSH: reduz threads do esbuild (Go) e tenta relaxar ulimit.
# Uso (na pasta do projeto): sh scripts/cpanel-build.sh

set -e
ROOT="$(CDPATH= cd -- "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

echo "[cpanel-build] ulimit -u antes: $(ulimit -u 2>/dev/null || echo '?')"

# Go (esbuild): menos threads paralelas — ajuda em errno=11 / "failed to create new OS thread"
export GOMAXPROCS="${GOMAXPROCS:-1}"

# Opcional: Node com menos pressão (ajuste se o host for muito limitado)
export NODE_OPTIONS="${NODE_OPTIONS:---max-old-space-size=2048}"

# Pode falhar sem permissão; ignora erro
ulimit -u 4096 2>/dev/null || ulimit -u 2048 2>/dev/null || ulimit -u 1024 2>/dev/null || true

echo "[cpanel-build] ulimit -u depois: $(ulimit -u 2>/dev/null || echo '?')"

echo "[cpanel-build] npm install (scripts em primeiro plano, menos concorrência)..."
# --foreground-scripts: roda preinstall/install de cada pacote em sequência
rm -rf node_modules
npm install --include=dev --foreground-scripts --no-audit --no-fund

echo "[cpanel-build] npm run build..."
npm run build

echo "[cpanel-build] Pronto. Envie o conteúdo de dist/ para public_html/... se o build tiver gerado a pasta."
