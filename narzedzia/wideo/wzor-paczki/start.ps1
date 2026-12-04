# Uruchamia lokalny serwer oceny paczki filmu (przykład; zmień tytuł w ocena.html i poniżej).
$ErrorActionPreference = 'Stop'
$port = 8842
$url = "http://127.0.0.1:$port/ocena.html"

function Test-Serwer {
    try {
        $odpowiedz = Invoke-WebRequest $url -UseBasicParsing -TimeoutSec 2
        $odpowiedz.StatusCode -eq 200 -and $odpowiedz.Content -match '<title>Roboty w Chinach'
    }
    catch { $false }
}

if (-not (Test-Serwer)) {
    $env:ROBOTY_OCENA_PORT = [string]$port
    $proces = Start-Process python -ArgumentList '-I', '-B', "`"$PSScriptRoot\serwer.py`"" -WorkingDirectory $PSScriptRoot -WindowStyle Hidden -PassThru
    for ($i = 0; $i -lt 50 -and -not (Test-Serwer); $i++) { Start-Sleep -Milliseconds 200 }
    if (-not (Test-Serwer)) { throw "Serwer nie wystartowal (port $port zajety?)" }
    Write-Host "PID serwera $($proces.Id)"
}

Write-Host $url
