# =============================================================================
# Executa UM ciclo do worker (para Agendador de Tarefas / cron a cada N min)
# =============================================================================
# Crie uma Tarefa Agendada do Windows (ex.: a cada 1 minuto) com:
#   Programa:  powershell.exe
#   Argumentos: -ExecutionPolicy Bypass -File "C:\caminho\para\Avaliações_Fornecedor\backend\scripts\processar_notificacoes_uma_vez.ps1"
# =============================================================================
$ErrorActionPreference = "Stop"
$BackendRoot = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
Set-Location $BackendRoot
$env:DB_ENGINE = "django.db.backends.sqlite3"

& ".\venv\Scripts\python.exe" manage.py processar_notificacoes --uma-vez
