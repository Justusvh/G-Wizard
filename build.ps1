$ErrorActionPreference = 'Stop'
$repo = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $repo
$venv = Join-Path $repo '.venv'
if (-not (Test-Path $venv)) {
    python -m venv $venv
}
. (Join-Path $venv 'Scripts\Activate.ps1')
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
pyinstaller --noconfirm --clean --windowed --name "cnc_gcode_post_processor" --onefile --distpath .\dist --workpath .\.build .\cnc_gcode_post_processor.spec
Write-Host 'Build complete.'
