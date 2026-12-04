# Uruchamia serwer timeline'u w tle (jeśli jeszcze nie działa) i otwiera stronę w domyślnej przeglądarce.
$ErrorActionPreference = 'Stop'
$serwer = Join-Path $PSScriptRoot 'serwer.py'
$wywolanie = @($args | Where-Object { $_ -ne '--adres' })
$url = & python -I $serwer @wywolanie --adres
if ($LASTEXITCODE -ne 0) { throw 'Nie udalo sie odczytac ustawien timeline.' }
if ($args -contains '--adres') {
    Write-Output $url
    return
}
$port = ([uri]$url).Port
$argumenty = @('-I', ('"{0}"' -f $serwer))
$argumenty += $args | ForEach-Object { '"{0}"' -f ($_ -replace '([\\]+)$', '$1$1') }

function Test-Serwer {
    try { (Invoke-WebRequest "http://127.0.0.1:$port/wybory" -UseBasicParsing -TimeoutSec 2).StatusCode -eq 200 }
    catch { $false }
}

if (-not (Test-Serwer)) {
    Start-Process python -ArgumentList $argumenty -WorkingDirectory $PWD.Path -WindowStyle Hidden
    for ($i = 0; $i -lt 50 -and -not (Test-Serwer); $i++) { Start-Sleep -Milliseconds 200 }
    if (-not (Test-Serwer)) { throw "Serwer nie wystartowal (port $port zajety?)" }
}

Start-Process $url
Write-Host $url
