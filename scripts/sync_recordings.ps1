param([switch]$Scheduled)
# Evitar que una ejecución aplazada descargue al encender el equipo otro día/hora.
if ($Scheduled) {
    $madrid = [System.TimeZoneInfo]::FindSystemTimeZoneById('Romance Standard Time')
    $nowMadrid = [System.TimeZoneInfo]::ConvertTime([System.DateTimeOffset]::UtcNow, $madrid)
    if ($nowMadrid.DayOfWeek -ne [System.DayOfWeek]::Monday -or $nowMadrid.Hour -ne 10 -or $nowMadrid.Minute -ne 0) {
        Write-Output 'OMITIDA_FUERA_DE_HORARIO'
        exit 0
    }
}
$ErrorActionPreference = 'Stop'
$repoRoot = Split-Path -Parent $PSScriptRoot
$secretFile = Join-Path $env:LOCALAPPDATA 'VoiceQRCollection\supabase-key.xml'
if (-not (Test-Path -LiteralPath $secretFile)) {
    Write-Output 'PENDIENTE_CONFIGURACION: abrir Activar-descargas.cmd una vez.'
    exit 2
}
$mutex = [System.Threading.Mutex]::new($false, 'Local\VoiceQRCollectionDownload')
$held = $false
$secret = $null
$previousUrl = $env:SUPABASE_URL
$previousKey = $env:SUPABASE_SERVICE_ROLE_KEY
try {
    try { $held = $mutex.WaitOne(0) } catch [System.Threading.AbandonedMutexException] { $held = $true }
    if (-not $held) { Write-Output 'Sincronizacion ya en curso.'; exit 0 }
    $secret = Import-Clixml -LiteralPath $secretFile
    $env:SUPABASE_URL = 'https://etyabuzgiposbhzpmadm.supabase.co'
    $env:SUPABASE_SERVICE_ROLE_KEY = [System.Net.NetworkCredential]::new('', $secret).Password
    $outputFolder = Join-Path $repoRoot 'downloads\recogida'
    & (Join-Path $repoRoot '.venv\Scripts\python.exe') (Join-Path $PSScriptRoot 'admin.py') download $outputFolder
    if ($LASTEXITCODE -ne 0) { throw 'No se completo la sincronizacion.' }
    Write-Output "DESTINO: $outputFolder"
} finally {
    $env:SUPABASE_URL = $previousUrl
    $env:SUPABASE_SERVICE_ROLE_KEY = $previousKey
    if ($secret) { $secret.Dispose() }
    if ($held) { $mutex.ReleaseMutex() }
    $mutex.Dispose()
    Remove-Variable secret, previousKey -ErrorAction SilentlyContinue
}
