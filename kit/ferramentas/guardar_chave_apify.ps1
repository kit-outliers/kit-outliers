# Guarda a chave da Apify que a pessoa acabou de copiar. A chave não aparece na tela nem vai para nenhum arquivo.
[Console]::OutputEncoding = [Text.Encoding]::UTF8
$chave = "$(Get-Clipboard -Raw)".Trim()
if ($chave -notmatch '^apify_api_\w+$') {
    Write-Host 'Não achei a chave da Apify. Volte ao site, copie a chave e abra este arquivo de novo.'
    exit 1
}
try {
    Invoke-RestMethod 'https://api.apify.com/v2/users/me' -Headers @{ Authorization = "Bearer $chave" } -TimeoutSec 60 | Out-Null
} catch {
    if ($_.Exception.Response -and [int]$_.Exception.Response.StatusCode -eq 401) {
        Write-Host 'A Apify não aceitou essa chave. Crie outra no site, copie e tente de novo.'
    } else {
        Write-Host 'Não consegui falar com a Apify. Confira a internet e tente de novo.'
    }
    exit 1
}
[Environment]::SetEnvironmentVariable('APIFY_TOKEN', $chave, 'User')
Set-Clipboard -Value ' '
Write-Host 'PRONTO! A chave foi conferida e guardada neste computador.'
Write-Host 'Ela também foi apagada da área de transferência. Pode fechar esta janela.'
