param([double]$Budget = 0, [switch]$SansVideo)
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
if ($Budget -le 0 -or $Budget -gt 100) { throw 'Indiquer un budget USD explicite avec -Budget.' }
if (!(Test-Path .venv\Scripts\python.exe)) { py -3 -m venv .venv; if ($LASTEXITCODE) { exit $LASTEXITCODE } }
$python = '.\.venv\Scripts\python.exe'
& $python -m pip install -r requirements.txt
if ($LASTEXITCODE) { exit $LASTEXITCODE }
if (!(Test-Path .env)) { Copy-Item .env.example .env; notepad .env | Out-Null; Write-Host 'Enregistrer la cle dans .env puis relancer la commande.'; exit 2 }
$arguments = @('finish.py', '--live', '--budget', $Budget.ToString([Globalization.CultureInfo]::InvariantCulture))
if ($SansVideo -or !(Get-Command ffmpeg -ErrorAction SilentlyContinue)) { $arguments += '--no-video'; Write-Host 'Video desactivee. Installer FFmpeg puis lancer make_video.py.' }
& $python @arguments
exit $LASTEXITCODE
