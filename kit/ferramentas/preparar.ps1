# Prepara o Python do kit: cria a pasta .venv e instala o que está em requisitos.txt. Não instala o Python.
# Uso: powershell -ExecutionPolicy Bypass -File ferramentas\preparar.ps1 [-Video] [-Edicao]
# -Video instala também o que o /breakdown precisa e confere o ffmpeg.
# -Edicao faz o mesmo e instala o HyperFrames, usado pelo /editar (precisa do Node 22.19 ou mais novo).
param([switch]$Video, [switch]$Edicao)
if ($Edicao) { $Video = $true }
[Console]::OutputEncoding = [Text.Encoding]::UTF8
$kit = Split-Path -Parent $PSScriptRoot
$venv = Join-Path $kit '.venv\Scripts\python.exe'
if (-not (Test-Path $venv)) {
    # O "python" da pasta WindowsApps é só um atalho para a loja, por isso fica de fora
    $opcoes = @(Get-ChildItem "$env:LOCALAPPDATA\Programs\Python\Python3*\python.exe", "$env:LOCALAPPDATA\Python\pythoncore-3*\python.exe", "$env:ProgramFiles\Python3*\python.exe" -ErrorAction SilentlyContinue | ForEach-Object { $_.FullName })
    $opcoes += @(Get-Command python -All -ErrorAction SilentlyContinue | Where-Object { $_.Source -notlike '*WindowsApps*' } | ForEach-Object { $_.Source })
    $python = $null
    foreach ($p in $opcoes) {
        & $p -c "import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)"
        if ($LASTEXITCODE -eq 0) { $python = $p; break }
    }
    if (-not $python) { Write-Output 'PYTHON NAO ENCONTRADO (precisa ser 3.10 ou mais novo)'; exit 2 }
    Write-Output "Usando $python"
    & $python -m venv (Join-Path $kit '.venv')
    if ($LASTEXITCODE -ne 0) { Write-Output 'FALHOU ao criar a pasta .venv'; exit 1 }
}
$listas = @('requisitos.txt')
if ($Video) { $listas += 'requisitos-video.txt' }
foreach ($l in $listas) {
    & $venv -m pip install --quiet --upgrade --disable-pip-version-check -r (Join-Path $PSScriptRoot $l)
    if ($LASTEXITCODE -ne 0) { Write-Output 'FALHOU ao instalar os complementos. Confira a internet.'; exit 1 }
}
if ($Video) {
    & $venv -c "import sys; sys.path.insert(0, r'$PSScriptRoot'); import medir_video; medir_video.achar_ffmpeg()"
    if ($LASTEXITCODE -ne 0) { Write-Output 'FFMPEG NAO ENCONTRADO'; exit 3 }
}
if ($Edicao) {
    if (-not (Get-Command node -ErrorAction SilentlyContinue)) { $env:Path = "$env:ProgramFiles\nodejs;$env:Path" }
    $versao = $null
    if (Get-Command node -ErrorAction SilentlyContinue) { $versao = [version]((& node --version).TrimStart('v')) }
    if (-not $versao -or $versao -lt [version]'22.19.0') { Write-Output 'NODE NAO ENCONTRADO (precisa ser 22.19 ou mais novo)'; exit 4 }
    $motor = Join-Path $kit '.video'
    New-Item -ItemType Directory -Force $motor | Out-Null
    Copy-Item (Join-Path $PSScriptRoot 'edicao-package.json') (Join-Path $motor 'package.json') -Force
    $env:DO_NOT_TRACK = '1'
    Push-Location $motor
    & npm.cmd install --no-fund --no-audit --loglevel=error
    if ($LASTEXITCODE -eq 0) { & npx.cmd hyperframes browser ensure | Out-Null }
    $ok = $LASTEXITCODE -eq 0
    Pop-Location
    if (-not $ok) { Write-Output 'FALHOU ao instalar o HyperFrames. Confira a internet.'; exit 1 }
    # As instruções do HyperFrames para a IA vêm no próprio pacote. Copiar daqui deixa tudo na pasta do kit;
    # o comando "hyperframes skills" instalaria no computador inteiro.
    foreach ($pasta in '.claude\skills', '.agents\skills') {
        $destino = Join-Path $kit $pasta
        if (Test-Path $destino) { Copy-Item (Join-Path $motor 'node_modules\hyperframes\dist\skills\*') $destino -Recurse -Force }
    }
}
Write-Output 'PRONTO: programas do kit preparados.'
