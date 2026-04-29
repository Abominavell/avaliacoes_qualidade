# avaliacoes_fornecedor

API de Avaliação de Fornecedores  — Django REST Framework.

## Funcionalidades

- Login por token (avaliador ou gestor)
- CRUD de avaliações: avaliador cria, gestor aprova/reprova
- Endpoints: `/api/token/`, `/api/me/`, `/api/avaliacoes/`, `/api/fornecedores/`, `/api/contratos/`

## Como rodar

```bash
python -m venv venv
venv\Scripts\activate   # Windows
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

A API fica em `http://127.0.0.1:8000`.

## Deploy no cPanel (Python 3.12.12)

1. No cPanel, em **Setup Python App**, selecione **Python 3.12.12**.
2. Configure o **Application root** para esta pasta do projeto.
3. Defina o **Startup file** como `passenger_wsgi.py` e o **Entry point** como `application`.
4. No terminal do cPanel, instale dependências:

```bash
pip install -r requirements.txt
python manage.py migrate
python manage.py collectstatic --noinput
```

### Variáveis de ambiente obrigatórias

Copie `.env.production.example` (ou `.env.example`) para `.env` e ajuste:

- `SECRET_KEY`
- `DEBUG` (`False` em produção)
- `ALLOWED_HOSTS` (separado por vírgula)
- `DB_NAME`
- `DB_USER`
- `DB_PASSWORD`
- `DB_HOST`
- `DB_PORT`
- `AUTO_BOOTSTRAP`
- `DJANGO_SUPERUSER_USERNAME`
- `DJANGO_SUPERUSER_EMAIL`
- `DJANGO_SUPERUSER_PASSWORD`

Essas variáveis são compatíveis com Python 3.12.12 e lidas via `python-decouple`.

Com `AUTO_BOOTSTRAP=True`, o `passenger_wsgi.py` roda `migrate` no startup e
garante um superuser automaticamente (por padrão `admin/admin`).

## Notificações agendadas (e-mail)

Cadastrar um agendamento na interface **não envia** e-mail na hora. O Django
só enfileira e envia quando o processador roda no servidor:

```bash
python manage.py processar_notificacoes --uma-vez
```

Configure **cron** (ex.: a cada 1 minuto) ou o modo contínuo `--intervalo 30`.
Sem isso, nada é enviado.

Destinatários: gestores e fiscais em **FornecedorResponsavel** (tela *Delegação
de responsáveis*). O endereço usado é o `User.email` de cada `PerfilUsuario`.
Se estiver vazio, o destinatário é ignorado.

Diagnóstico rápido no servidor:

```bash
python manage.py diagnostico_notificacoes
```
