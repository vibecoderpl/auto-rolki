# Darmowy głos Windows (Paulina) -> glos/NN.wav i NN.mp3.
# Domyślnie tylko sceny bez pliku mp3 (nowe). Zmienione zdania: -Nr '04a','05a'. Wszystko od nowa: -Wszystkie.
param([string[]]$Nr, [switch]$Wszystkie)
Add-Type -AssemblyName System.Speech
$root = $PSScriptRoot
$sceny = (Get-Content -Raw -Encoding utf8 (Join-Path $root '..\04-scenariusz\sceny.json') | ConvertFrom-Json).sceny
$s = New-Object System.Speech.Synthesis.SpeechSynthesizer
$v = $s.GetInstalledVoices() | Where-Object { $_.VoiceInfo.Name -like '*Paulina*' } | Select-Object -First 1
if (-not $v) { throw 'Brak głosu Paulina' }
$s.SelectVoice($v.VoiceInfo.Name); $s.Rate = 0
$zrobione = @()
foreach ($sc in $sceny) {
    if (-not $sc.tekst) { continue }
    $num = [string]$sc.nr
    $mp3 = Join-Path $root "glos\$num.mp3"
    if ($Nr) { if ($Nr -notcontains $num) { continue } }
    elseif (-not $Wszystkie -and (Test-Path $mp3)) { continue }
    $wav = Join-Path $root "glos\$num.wav"
    $s.SetOutputToWaveFile($wav); $s.Speak($sc.tekst); $s.SetOutputToNull()
    ffmpeg -y -loglevel error -i $wav -ac 1 -b:a 32k $mp3
    Remove-Item $wav
    $zrobione += $num
}
$s.Dispose(); "ok $($v.VoiceInfo.Name): $($zrobione -join ', ')"
