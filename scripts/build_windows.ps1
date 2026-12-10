$ErrorActionPreference = 'Stop'
Set-Location (Split-Path -Parent $PSScriptRoot)

python -m pip install --disable-pip-version-check -r requirements.txt 'pyinstaller==6.22.3'
if ($LASTEXITCODE -ne 0) { throw 'No se pudieron instalar las dependencias.' }

python -m PyInstaller --noconfirm --clean --onefile --noconsole --name GuardianesDelCantero --add-data "assets:assets" src/huerta.py
if ($LASTEXITCODE -ne 0) { throw 'Falló PyInstaller.' }

$exe = Resolve-Path 'dist/GuardianesDelCantero.exe'
$prueba = Start-Process -FilePath $exe.Path -ArgumentList '--smoke-test' -PassThru -Wait
if ($prueba.ExitCode -ne 0) { throw "Falló la prueba de arranque ($($prueba.ExitCode))." }

$archivos = @($exe.Path, 'README.md', 'CHANGELOG.md', 'docs/Guardianes_del_Cantero_GDD.pdf')
Compress-Archive -Path $archivos -DestinationPath 'dist/GuardianesDelCantero-Windows.zip' -Force
