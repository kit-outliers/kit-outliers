# Guarda o token da Meta que a pessoa acabou de copiar, depois de conferir se ele serve. O token não aparece na tela.
[Console]::OutputEncoding = [Text.Encoding]::UTF8
function Parar($msg) { Write-Host $msg; Write-Host 'Nada foi guardado.'; exit 1 }
$token = "$(Get-Clipboard -Raw)".Trim()
if ($token -notmatch '^EAA\w{50,}$') { Parar 'Não achei o token da Meta. Volte ao site, copie o token e abra este arquivo de novo.' }
$api = 'https://graph.facebook.com'
$h = @{ Authorization = "Bearer $token" }
try {
    $d = (Invoke-RestMethod "$api/debug_token?input_token=$token" -Headers $h -TimeoutSec 60).data
} catch {
    if ($_.Exception.Response) { Parar 'A Meta não aceitou esse token. Gere outro no site, copie e tente de novo.' }
    Parar 'Não consegui falar com a Meta. Confira a internet e tente de novo.'
}
if (-not $d.is_valid) { Parar 'A Meta diz que esse token não vale mais. Gere outro no site, copie e tente de novo.' }
$vence = $null
if ($d.expires_at) { $vence = [DateTimeOffset]::FromUnixTimeSeconds([long]$d.expires_at).LocalDateTime }
if ($vence -and $vence -lt (Get-Date).AddDays(7)) { Parar 'Esse é o token curto, que vence logo. Falta clicar em "Estender token de acesso" e copiar o token novo.' }
$faltam = @('instagram_basic', 'instagram_manage_insights', 'pages_read_engagement', 'pages_show_list') | Where-Object { $d.scopes -notcontains $_ }
if ($faltam) { Parar "Faltam permissões nesse token: $($faltam -join ', '). Marque todas no site e gere outro." }
try {
    $paginas = @((Invoke-RestMethod "$api/me/accounts?fields=name,instagram_business_account{username}&limit=100" -Headers $h -TimeoutSec 60).data)
} catch { Parar 'A Meta não respondeu à segunda conferência. Espere um minuto e abra este arquivo de novo.' }
if ($paginas.Count -eq 0) {
    $dica = ''
    if ($d.scopes -notcontains 'business_management') { $dica = ' Inclua também a permissão business_management.' }
    Parar "O token veio sem nenhuma Página do Facebook. Gere outro e, na janela do Facebook, clique em `"Editar acesso`" e marque a sua Página e o seu Instagram.$dica"
}
$ig = $paginas | Where-Object { $_.instagram_business_account } | Select-Object -First 1
if (-not $ig) { Parar 'Achei a sua Página, mas nenhum Instagram profissional ligado a ela. Ligue os dois e gere outro token.' }
[Environment]::SetEnvironmentVariable('META_TOKEN_KIT', $token, 'User')
Set-Clipboard -Value ' '
Write-Host "PRONTO! O token foi conferido e guardado neste computador. Conta: @$($ig.instagram_business_account.username)"
if ($vence) { Write-Host "Ele vale até $($vence.ToString('dd/MM/yyyy')). Anote essa data para renovar antes." }
Write-Host 'Pode fechar esta janela.'
