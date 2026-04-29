# Documentação técnica — Backend (`avaliacoes_fornecedor`)

> Este arquivo consolida a documentação técnica principal do sistema (backend e integração com frontend), substituindo o conteúdo que estava em `DOCUMENTACAO_PROFISSIONAL.md`.

## Resumo do projeto

Sistema de Avaliação de Fornecedores com autenticação por token, regras CT81 de pontuação/classificação e geração de relatório PDF corporativo por avaliação.

## Objetivo do sistema

Padronizar a avaliação de fornecedores, reduzindo erros manuais e garantindo:
- cálculo consistente de pontuação,
- classificação automática,
- rastreabilidade e auditoria por meio de relatório PDF.

## Problema que resolve

Sem um sistema padronizado, avaliações ficam suscetíveis a inconsistências, divergência de critérios e falta de histórico formal de validação.

## Público-alvo

- Avaliadores (registro das avaliações);
- Gestores (validação/aprovação/reprovação);
- Administração (manutenção de cadastros).

## Visão geral

O backend foi construído em **Django** com **Django REST Framework (DRF)** para expor uma API de **Avaliação de Fornecedores**.  
Ele centraliza as regras de negócio (pontuação CT81 e classificação), controle de permissões (avaliador x gestor) e a **geração do relatório PDF**.

## Visão geral do sistema

### Componentes principais

- Frontend: `avaliacoes_frontend` (React/Vite)
- Backend: `avaliacoes_fornecedor` (Django/DRF)
- Banco de dados: MySQL

### Fluxo básico da aplicação

1. Usuário autentica e recebe token.
2. Avaliador cria avaliação CT81.
3. Sistema calcula `pontuacao_total` e `classificacao`.
4. Gestor aprova/reprova.
5. Usuário autenticado exporta PDF.

## Arquitetura

### Tipo

Arquitetura cliente-servidor com backend monolítico em Django.

### Camadas

- Apresentação: React
- API/aplicação: Views/Serializers DRF
- Domínio: Models e regras de negócio
- Persistência: ORM Django + MySQL

## Tecnologias e bibliotecas

- **Python**
- **Django**
- **Django REST Framework (DRF)**
- **Token Authentication** (`rest_framework.authtoken`)
- **ReportLab**: geração programática do PDF (layout corporativo) via `reportlab.platypus`
- **Pillow (PIL)**: tratamento da logo (remoção de fundo/alpha) antes de usar no PDF
- **Banco de dados**: configurado para **MySQL** em `config/settings.py`

## Estrutura do projeto

- `manage.py`: entrypoint de comandos Django
- `config/`: configurações do projeto (settings/urls/wsgi/asgi)
- Apps Django:
  - `avaliacoes/`: modelo da avaliação, regras CT81, endpoints e geração de PDF
  - `fornecedores/`: cadastro e endpoints de fornecedores
  - `contratos/`: cadastro e endpoints de contratos
  - `usuarios/`: perfil do usuário (setor/cargo/perfil) e endpoints
  - `core/`: endpoints e utilitários centrais (ex.: `/api/token/`, `/api/me/`)

## Autenticação e sessão

### Token

O login retorna um **Token** e o frontend passa o token em todas as requisições autenticadas:

- Header: `Authorization: Token <token>`

### Endpoint de login

- `POST /api/token/`  
  Retorna: `{"token": "..."}` se credenciais estiverem corretas.

### Endpoint do usuário logado

- `GET /api/me/`  
  Retorna dados do usuário e do perfil (incluindo `setor` e `cargo`).

## Perfis e permissões

O perfil do usuário (avaliador/gestor/admin) está no modelo `usuarios.PerfilUsuario`.

Regras principais:
- **Avaliador**: pode **criar** avaliação e ver as próprias avaliações.
- **Gestor**: pode **aprovar/reprovar** avaliações e listar todas.

As permissões estão implementadas em `usuarios/permissions.py` e utilizadas nas views de `avaliacoes/views.py`.

## Modelo de Avaliação (CT81)

O modelo principal é `avaliacoes.models.AvaliacaoFornecedor`.

### Escala de notas (choices)

As notas CT81 usam a escala:
- 0 = Péssimo
- 25 = Ruim
- 50 = Bom
- 100 = Ótimo

### Pesos e pontuação total

Critérios e pesos:
- A1 (peso 7)
- A2 (peso 7)
- A3 (peso 5)
- B1 (peso 3)
- B2 (peso 3)
- C1 (peso 1)

Pontuação total é a soma ponderada:
\[
7\cdot A1 + 7\cdot A2 + 5\cdot A3 + 3\cdot B1 + 3\cdot B2 + 1\cdot C1
\]

Essa regra fica no `@property pontuacao_total` do modelo.

### Classificação

Classificação (string) derivada de `pontuacao_total`:
- 0 → **INSUFICIENTE**
- 0–1.000 → **INSATISFATÓRIO**
- 1.001–1.299 → **SATISFATÓRIO COM RESTRIÇÕES**
- 1.300–2.000 → **SATISFATÓRIO**
- 2.001–2.600 → **EXCELENTE**

Implementada no `@property classificacao` do modelo.

## Serialização (API)

`avaliacoes/serializers.py` expõe:
- campos do modelo
- `pontuacao_total` e `classificacao` via `SerializerMethodField`
- campos auxiliares como `fornecedor_nome` e `contrato_nome`

## Endpoints principais

Avaliações:
- `GET /api/avaliacoes/`
- `POST /api/avaliacoes/`
- `GET /api/avaliacoes/<id>/`
- `PATCH /api/avaliacoes/<id>/` (gestor aprova/reprova via `status`)
- `GET /api/avaliacoes/<id>/relatorio/` (**PDF**, autenticado)

Fornecedores:
- `GET /api/fornecedores/` (+ CRUD conforme implementado)

Contratos:
- `GET /api/contratos/` (+ CRUD conforme implementado)

### Exemplo de autenticação

Requisição:
```json
{ "username": "usuario", "password": "senha" }
```

Resposta:
```json
{ "token": "TOKEN_AQUI" }
```

## Relatório PDF (como foi construído)

### Decisão técnica

Para Windows, evitou-se bibliotecas que exigem dependências do sistema para renderização HTML→PDF.  
A geração foi feita com **ReportLab**, que é **pure Python**.

### Arquivo principal

- `avaliacoes/reports.py`

O PDF é construído por “seções” com `reportlab.platypus`:
- `Table` + `TableStyle` para grids, zebra, bordas
- `Paragraph` para quebra de linha e tipografia consistente
- callbacks `onFirstPage`/`onLaterPages` para **cabeçalho e rodapé fixos**

### Logo no cabeçalho

A logo usada no PDF fica em:
- `assets/iadvh_logo_transparente.png`

E é configurada via:
- `RELATORIO_CABECALHO["logo_path"] = "assets/iadvh_logo_transparente.png"` em `config/settings.py`

### Tratamento da logo (fundo transparente)

Foi gerado um PNG com canal alpha (transparência real) usando **Pillow**, evitando “fundo escuro” durante o render no PDF.

## Timezone e idioma

O projeto foi ajustado para:
- `TIME_ZONE = "America/Sao_Paulo"`
- `LANGUAGE_CODE = "pt-br"`

Isso garante que a **data/hora do relatório** fique compatível com o horário local.

## Migrações (histórico de evolução)

Principais mudanças implementadas via migrations:
- alteração dos defaults CT81
- migração de dados convertendo valores antigos para a nova escala (0/25/50/100)
- adição de `setor` e `cargo` no perfil de usuário

## Pontos de extensão

- **Campos da Identificação**: ajustar em `avaliacoes/reports.py` (seção IDENTIFICAÇÃO)
- **Cores/tema**: constantes de cores no mesmo arquivo
- **Regras de classificação**: `avaliacoes/models.py`

## Boas práticas aplicadas

- API REST com responsabilidades separadas por app.
- Regra de negócio no domínio (`models.py`) e não no frontend.
- Serialização de campos computados via DRF.
- Documentação técnica versionada no repositório.

## Diferenciais

- Cálculo CT81 e classificação integrados ao fluxo.
- PDF profissional em ReportLab, com cabeçalho customizado e layout padronizado.
- Controle por perfil (avaliador x gestor) com autenticação por token.

## Execução rápida (ambiente)

Backend:
```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

Frontend:
```bash
npm install
npm run dev
```

