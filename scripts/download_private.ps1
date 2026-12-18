$ErrorActionPreference = 'Stop'
$repoRoot = Split-Path -Parent $PSScriptRoot
$pythonExe = Join-Path $repoRoot '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $pythonExe)) { throw 'No se encuentra el entorno Python del proyecto.' }
$previousUrl = $env:SUPABASE_URL
$previousKey = $env:SUPABASE_SERVICE_ROLE_KEY
try {
    $env:SUPABASE_URL = 'https://etyabuzgiposbhzpmadm.supabase.co'
    $privateKey = Read-Host 'Pega la clave legacy service_role de Supabase (entrada oculta)' -AsSecureString
    $env:SUPABASE_SERVICE_ROLE_KEY = [System.Net.NetworkCredential]::new('', $privateKey).Password
    $outputFolder = Join-Path $repoRoot ('downloads\revision-' + (Get-Date -Format 'yyyyMMdd-HHmmss'))
    & $pythonExe (Join-Path $PSScriptRoot 'admin.py') download $outputFolder
    if ($LASTEXITCODE -ne 0) { throw 'No se completo la descarga. Revisa el error anterior.' }
    Write-Host "Descarga terminada: $outputFolder"
} finally {
    $env:SUPABASE_URL = $previousUrl
    $env:SUPABASE_SERVICE_ROLE_KEY = $previousKey
    if ($privateKey) { $privateKey.Dispose() }
    Remove-Variable privateKey, previousKey -ErrorAction SilentlyContinue
}
