# Lokalny backup vaulta z historią zmian (git bez remote, nic nie wychodzi z dysku).
# Historia: <ten folder>\historia.git. W samym vaulcie nie powstaje żaden .git.
#
# Użycie: pwsh -NoProfile -File backup.ps1 -Opis "co się zmieniło" [-Vault <folder>]
# Vault: parametr -Vault albo zmienna VAULT_DIR. Brak zmian = nic nie zapisuje.

param([string]$Opis = '', [string]$Vault = $env:VAULT_DIR)

$ErrorActionPreference = 'Stop'
$Historia = Join-Path $PSScriptRoot 'historia.git'
if (-not $Vault) { throw 'Ustaw VAULT_DIR albo podaj -Vault' }
if (-not (Test-Path -LiteralPath (Join-Path $Vault 'SCHEMA.md'))) { throw "Nie widzę vaulta w $Vault" }
if (-not (Test-Path -LiteralPath $Historia)) { & git init -q --bare $Historia; if ($LASTEXITCODE) { throw 'git init się nie udał' } }

Push-Location $PSScriptRoot   # git zawsze z folderu backupu, nigdy z wnętrza vaulta
try {
  & git --git-dir="$Historia" --work-tree="$Vault" add -A
  if ($LASTEXITCODE) { throw 'git add się nie udał' }
  & git --git-dir="$Historia" --work-tree="$Vault" diff --cached --quiet
  if ($LASTEXITCODE -eq 0) { 'Bez zmian od ostatniego backupu.'; return }
  $msg = 'backup ' + (Get-Date -Format 'yyyy-MM-dd HH:mm')
  if ($Opis) { $msg += ' - ' + $Opis }
  & git --git-dir="$Historia" --work-tree="$Vault" commit -q -m $msg
  if ($LASTEXITCODE) { throw 'git commit się nie udał' }
  & git --git-dir="$Historia" --work-tree="$Vault" log -1 --shortstat --format='%h %s'
} finally { Pop-Location }
