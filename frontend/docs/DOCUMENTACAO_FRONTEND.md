# Documentação técnica — Frontend (`avaliacoes_frontend`)

## Visão geral

O frontend foi construído em **React (Vite)** para consumir a API do backend e permitir:
- login por token
- listagem de avaliações
- criação de avaliação (avaliador)
- validação aprovar/reprovar (gestor)
- visualização do resultado (pontuação e classificação)
- download do **PDF** por avaliação

## Tecnologias e bibliotecas

- **React**
- **Vite**
- **react-router-dom** (rotas)
- **Fetch API** (requisições HTTP)
- **CSS** (estilo global em `src/index.css`)

## Estrutura do projeto

- `index.html`: entry do Vite
- `vite.config.js`: config do dev server (proxy para a API)
- `src/`
  - `main.jsx`: bootstrap do React
  - `App.jsx`: rotas/layout
  - `api.js`: cliente de API (token + requests)
  - `index.css`: estilos globais e badges
  - `pages/`
    - `Login.jsx`: login e persistência do token
    - `AvaliacoesList.jsx`: lista de avaliações
    - `AvaliacaoForm.jsx`: criação de avaliação (CT81)
    - `AvaliacaoDetail.jsx`: detalhe, resultado, aprovar/reprovar e exportar PDF

## Autenticação (token)

### Persistência

Após login:
- o token é salvo em `localStorage` (chave: `token`)
- o usuário (`/api/me/`) é salvo em `localStorage` (chave: `user`)

### Header de autenticação

As requisições autenticadas enviam:
- `Authorization: Token <token>`

Isso é implementado em `src/api.js`:
- `getToken()`
- `getHeaders(useAuth)`
- `request(method, path, body, useAuth)`

## Rotas (telas)

As rotas são definidas em `src/App.jsx` e usam `react-router-dom`.

Telas:
- **Login**
- **Listagem de avaliações**
- **Nova avaliação**
- **Detalhe da avaliação**

## Fluxo de Avaliação (CT81)

### Criação

Em `AvaliacaoForm.jsx`:
- o formulário cria uma avaliação com os campos CT81
- as opções de nota seguem a escala do backend: **0/25/50/100**

### Visualização e “resultado por item”

Em `AvaliacaoDetail.jsx`:
- cada critério CT81 é exibido como:
  - **resultado ponderado** (nota × peso)
  - rótulo da nota (ex.: “Ótimo - 100%”)

Os pesos são definidos localmente para consistência visual:
- `PESOS_CT81 = { a1:7, a2:7, a3:5, b1:3, b2:3, c1:1 }`

Além disso, a tela mostra:
- `pontuacao_total`
- `classificacao`

## Validação (Gestor)

Em `AvaliacaoDetail.jsx`:
- se o usuário logado tiver perfil `gestor` e a avaliação estiver `PENDENTE`,
  aparecem botões para:
  - **Aprovar** (`PATCH /api/avaliacoes/<id>/` com `status=APROVADO`)
  - **Reprovar** (`PATCH /api/avaliacoes/<id>/` com `status=REPROVADO`)

## Download do PDF

### Problema resolvido

Abrir o link do relatório com `window.open()` não envia o token automaticamente.

### Solução

Foi criado o método `api.downloadRelatorioAvaliacao(id)` em `src/api.js` que:
- faz `fetch` no endpoint do PDF
- envia o header `Authorization`
- recebe o blob
- cria download via `URL.createObjectURL`

O botão “Exportar PDF” chama esse método.

## UI (CSS) e hierarquia visual

O estilo global está em `src/index.css`.

Destaques implementados:
- layout tipo “card”
- grids para telas grandes e adaptação para mobile
- badges de status (pendente/aprovado/reprovado)
- badge de classificação (cores por classificação)

## Integração com o backend

### Base URL

`src/api.js` usa `BASE='/api'`.

No dev, o Vite encaminha `/api` para o backend (proxy) conforme `vite.config.js`.

### Contrato de dados esperado

O frontend espera que o backend retorne:
- `fornecedor_nome`, `contrato_nome`
- `pontuacao_total`, `classificacao`
- CT81 em escala 0/25/50/100

