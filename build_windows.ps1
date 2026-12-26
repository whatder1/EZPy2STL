# Builds the Windows app: dist\EZPy2STL\EZPy2STL.exe, a zip of that folder,
# and (if Inno Setup is installed) an installer.
#
#   powershell -ExecutionPolicy Bypass -File build_windows.ps1
#
# Needs: uv (https://docs.astral.sh/uv/). Inno Setup 6 is optional:
#   winget install JRSoftware.InnoSetup
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

Write-Host "Installing build-time dependencies (PyInstaller)..."
uv sync --extra build
if ($LASTEXITCODE -ne 0) { throw "uv sync failed" }

Write-Host "`nGenerating the Windows third-party notices (includes the Windows-only packages)..."
uv run python tools/generate_notices.py --out build/notices/THIRD_PARTY_NOTICES.md
if ($LASTEXITCODE -ne 0) { throw "Generating the notices failed" }

Write-Host "`nBuilding EZPy2STL..."
uv run pyinstaller ezpy2stl.spec --noconfirm --clean
if ($LASTEXITCODE -ne 0) { throw "PyInstaller failed" }

Write-Host "`nSmoke-testing the build (the imports user scripts rely on)..."
$check = Join-Path $env:TEMP "ezpy2stl_check.py"
@'
import build123d, lib3mf, numpy, manifold3d
from PIL import Image
import potrace
# anyio loads its backend by name at runtime; the server dies without it.
import anyio._core._eventloop as _ev
_ev.get_async_backend("asyncio")
print("bundle imports OK")
'@ | Set-Content -Path $check -Encoding utf8
$exe = "dist\EZPy2STL\EZPy2STL.exe"
# The app has no console, so capture its output through a process object.
$p = Start-Process -FilePath $exe -ArgumentList @("--run-user-script", $check) `
    -NoNewWindow -Wait -PassThru -RedirectStandardOutput "dist\smoke.out" -RedirectStandardError "dist\smoke.err"
Get-Content "dist\smoke.out", "dist\smoke.err" -ErrorAction SilentlyContinue
Remove-Item $check -ErrorAction SilentlyContinue
if ($p.ExitCode -ne 0 -or -not (Select-String -Path "dist\smoke.out" -Pattern "bundle imports OK" -Quiet)) {
    throw "The built app cannot import a required package (see above). Do not use this build. Check the collect_all(...) list in ezpy2stl.spec."
}

$version = (Select-String -Path pyproject.toml -Pattern '^version\s*=\s*"([^"]+)"').Matches[0].Groups[1].Value

Write-Host "`nMaking the zip..."
$zip = "dist\EZPy2STL-$version-windows.zip"
if (Test-Path $zip) { Remove-Item $zip }
Compress-Archive -Path "dist\EZPy2STL" -DestinationPath $zip

$iscc = Get-Command iscc.exe -ErrorAction SilentlyContinue
if (-not $iscc) {
    $known = "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe", "$env:ProgramFiles\Inno Setup 6\ISCC.exe", "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe"
    $iscc = $known | Where-Object { Test-Path $_ } | Select-Object -First 1
} else { $iscc = $iscc.Source }

if ($iscc) {
    Write-Host "`nMaking the installer..."
    & $iscc "/DAppVersion=$version" "installer\ezpy2stl.iss"
    if ($LASTEXITCODE -ne 0) { throw "Inno Setup failed" }
} else {
    Write-Host "`nInno Setup not found; skipping the installer (the zip is still usable)."
}

Write-Host "`nDone. Files in dist\:"
Get-ChildItem dist -Filter "EZPy2STL-*" | ForEach-Object { Write-Host "  $($_.Name)" }
Write-Host "`nThese builds are not code-signed, so Windows SmartScreen will warn on first run:"
Write-Host "  click 'More info' then 'Run anyway'."
