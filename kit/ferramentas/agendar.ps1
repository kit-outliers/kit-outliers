# Agenda a planilha diária no Windows. Se o computador estiver desligado na hora, roda quando ele ligar.
# Uso: powershell -ExecutionPolicy Bypass -File ferramentas\agendar.ps1 [-Hora 08:30] [-Remover]
param([string]$Hora = '08:30', [string]$Nome = 'Kit Outliers - planilha diaria', [switch]$Remover)
[Console]::OutputEncoding = [Text.Encoding]::UTF8
if ($Remover) {
    Unregister-ScheduledTask -TaskName $Nome -Confirm:$false -ErrorAction SilentlyContinue
    Write-Output 'Agendamento removido.'; exit 0
}
$kit = Split-Path -Parent $PSScriptRoot
$python = Join-Path $kit '.venv\Scripts\pythonw.exe'  # pythonw não abre janela
if (-not (Test-Path $python)) { Write-Output 'FALTA preparar o Python: rode antes o preparar.ps1'; exit 1 }
try {
    $acao = New-ScheduledTaskAction -Execute $python -Argument 'ferramentas\acompanhar.py diaria --agendado' -WorkingDirectory $kit
    $quando = New-ScheduledTaskTrigger -Daily -At ([datetime]::ParseExact($Hora, 'HH:mm', $null))
    $regras = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit (New-TimeSpan -Hours 12)
    Register-ScheduledTask -TaskName $Nome -Action $acao -Trigger $quando -Settings $regras -Force -ErrorAction Stop | Out-Null
} catch { Write-Output "FALHOU ao agendar: $($_.Exception.Message)"; exit 1 }
$t = Get-ScheduledTaskInfo -TaskName $Nome
Write-Output "PRONTO: planilha todo dia às $Hora. Próxima vez: $($t.NextRunTime.ToString('dd/MM/yyyy HH:mm'))"
