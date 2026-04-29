# =============================================================================
# Worker de notificacoes (e-mails agendados)
# =============================================================================
# O sistema NAO envia e-mail no momento do clique "Salvar" no agendamento.
# E preciso deixar ESTE processo rodando (ou o Agendador de Tarefas com
# processar_uma_vez a cada 1-5 minutos) para enfileirar e enviar na hora.
#
# Uso (PowerShell, na pasta backend):
#   .\scripts\iniciar_worker_notificacoes.ps1
#
# Parametro opcional -IntervaloSegundos (padrao 30)
# =============================================================================
param(
    [int] $IntervaloSegundos = 30
)

$ErrorActionPreference = "Stop"
$BackendRoot = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
Set-Location $BackendRoot

if (-not (Test-Path ".\venv\Scripts\python.exe")) {
    Write-Error "Nao encontrei venv em $BackendRoot\venv. Ative/crie o ambiente virtual primeiro."
}
$env:DB_ENGINE = "django.db.backends.sqlite3"

Write-Host "Iniciando worker (intervalo=${IntervaloSegundos}s). Ctrl+C para parar." -ForegroundColor Cyan
& ".\venv\Scripts\python.exe" manage.py processar_notificacoes --intervalo $IntervaloSegundos
