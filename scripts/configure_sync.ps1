$ErrorActionPreference = 'Stop'
$secretDir = Join-Path $env:LOCALAPPDATA 'VoiceQRCollection'
$secretFile = Join-Path $secretDir 'supabase-key.xml'
$secret = $null
try {
    $secret = Read-Host 'Pega UNA VEZ la clave legacy service_role de Supabase (entrada oculta)' -AsSecureString
    if ($secret.Length -lt 30) { throw 'La clave parece incompleta; no se ha guardado.' }
    $plain = [System.Net.NetworkCredential]::new('', $secret).Password
    # Verificar acceso antes de guardar; no mostrar resultados ni cabeceras.
    $headers = @{ apikey=$plain; Authorization=('Bearer ' + $plain) }
    $null = Invoke-RestMethod -Uri 'https://etyabuzgiposbhzpmadm.supabase.co/rest/v1/voice_takes?select=id&limit=1' -Headers $headers -TimeoutSec 30
    Remove-Variable plain,headers
    New-Item -ItemType Directory -Path $secretDir -Force | Out-Null
    # DPAPI del usuario actual. Fuera de OneDrive y Git.
    $secret | Export-Clixml -LiteralPath $secretFile
    Write-Host 'Acceso comprobado y clave guardada cifrada para tu usuario de Windows.'
    & (Join-Path $PSScriptRoot 'sync_recordings.ps1')
    if ($LASTEXITCODE -ne 0) { throw 'La descarga inicial fallo. Revisa el mensaje anterior.' }
} catch {
    Write-Host 'No se pudo completar la activacion. Comprueba la clave y la conexion.'
    exit 1
} finally {
    if ($secret) { $secret.Dispose() }
    Remove-Variable plain,headers -ErrorAction SilentlyContinue
}
