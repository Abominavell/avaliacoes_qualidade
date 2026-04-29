# avaliacoes_frontend

Frontend React (Vite) para Avaliação de Fornecedores

## Funcionalidades

- Login (avaliador ou gestor)
- Listagem de avaliações
- Nova avaliação (avaliador)
- Detalhe e aprovar/reprovar (gestor)
- Estilo verde e branco (IADVH)

## Como rodar

```bash
npm install
npm run dev
```

Acesse `http://localhost:5173`. A API deve estar rodando em `http://127.0.0.1:8000` (proxy configurado no Vite).

# frontend_avalicoes_fornecedor

## Deploy no cPanel (Frontend React/Vite)

### Variaveis de ambiente (producao)

Use `.env.production` (copie de `.env.production.example`) com:

```bash
VITE_API_URL=https://apiavaliacao.iadvh.org.br/api
VITE_BASENAME=/avaliacoes_fornecedor/
VITE_PUBLIC_BASE=/avaliacoes_fornecedor/
```

### Build no cPanel (Node App)

No terminal da aplicacao:

```bash
source /home2/iadvhorg/nodevenv/avaliacoes_fornecedor_frontend/20/bin/activate
cd /home2/iadvhorg/avaliacoes_fornecedor_frontend
bash scripts/cpanel-build.sh
```

No cPanel, configure:

- Startup file: `app.js`
- URL da app: `/avaliacoes_fornecedor`
- Variavel opcional: `APP_BASE=/avaliacoes_fornecedor`

Por fim, clique em **Reiniciar** na Node app.

### Observacoes importantes

- Nao suba `node_modules/` nem `dist/` no zip do projeto.
- O script `cpanel-build.sh` gera um `dist/` novo no servidor.
- Se aparecer tela em branco por cache, use Ctrl+F5 ou aba anonima.
