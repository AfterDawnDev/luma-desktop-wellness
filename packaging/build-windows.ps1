param(
    [string]$BuildTools = (Join-Path $PSScriptRoot '..\build\tools'),
    [string]$Version,
    [ValidatePattern('^[a-f0-9]{8}$')][string]$OutputSuffix,
    [ValidateSet('Both', 'Installer', 'Portable')][string]$Package = 'Both'
)

$ErrorActionPreference = 'Stop'
$repo = Split-Path -Parent $PSScriptRoot
$python = Join-Path $repo '.venv\Scripts\python.exe'
$makensis = Join-Path $BuildTools 'nsis\makensis.exe'
$project = Join-Path $repo 'pyproject.toml'
if (-not $Version) {
    $Version = & $python -B -c "import sys,tomllib; print(tomllib.load(open(sys.argv[1],'rb'))['project']['version'])" $project
    if ($LASTEXITCODE -ne 0) { throw 'Cannot read the project version.' }
}
if ($version -notmatch '^[0-9]{1,5}(\.[0-9]{1,5}){2}$' -or ($version.Split('.') | Where-Object { [int]$_ -gt 65535 })) {
    throw 'Invalid Luma version.'
}
$work = Join-Path $repo ('build\windows-' + [guid]::NewGuid().ToString('N'))
$release = Join-Path $repo "dist\v$version"
if (-not $OutputSuffix -and (Test-Path -LiteralPath $release)) { $OutputSuffix = [guid]::NewGuid().ToString('N').Substring(0, 8) }
if ($OutputSuffix) { $release += "-$OutputSuffix" }
$staged = Join-Path $work 'release'
New-Item -ItemType Directory -Path $staged | Out-Null

$icon = Join-Path $PSScriptRoot 'Luma.ico'
$versionFile = Join-Path $work 'file-version.txt'
$versionTemplate = Get-Content -LiteralPath (Join-Path $PSScriptRoot 'file-version.txt') -Raw -Encoding UTF8
$resource = $versionTemplate.Replace('@VERSION@', $version).Replace('@NUMBERS@', ($version.Replace('.', ', ') + ', 0'))
[IO.File]::WriteAllText($versionFile, $resource, [Text.UTF8Encoding]::new($false))
$previousPythonPath = $env:PYTHONPATH
$previousPyInstallerConfig = $env:PYINSTALLER_CONFIG_DIR
try {
    $env:PYTHONPATH = Join-Path $BuildTools 'pyinstaller-tools'
    $env:PYINSTALLER_CONFIG_DIR = Join-Path $BuildTools 'pyinstaller-cache'
    & $python -B -m PyInstaller --windowed --onedir --noupx --name Luma --icon $icon `
        --version-file $versionFile --hidden-import PySide6.QtSvg --paths "$repo\src" `
        --add-data "$repo\src\luma_desktop\ui\assets:luma_desktop/ui/assets" `
        --workpath "$work\obj" --specpath $work --distpath "$staged" "$repo\src\luma_desktop\__main__.py"
    if ($LASTEXITCODE -ne 0) { throw 'PyInstaller build failed.' }
} finally {
    $env:PYTHONPATH = $previousPythonPath
    $env:PYINSTALLER_CONFIG_DIR = $previousPyInstallerConfig
}

$payload = Join-Path $staged 'Luma'
Copy-Item -LiteralPath "$repo\LICENSE", "$repo\THIRD_PARTY_NOTICES.md", "$repo\docs\INSTALL.md" -Destination $payload
Copy-Item -LiteralPath (Join-Path $BuildTools 'licenses') -Destination (Join-Path $payload 'licenses') -Recurse
if ($Package -ne 'Portable') {
    $setup = Join-Path $staged "Luma-$version-Setup-x64.exe"
    $previousTemp, $previousTmp = $env:TEMP, $env:TMP
    try {
        $env:TEMP = $env:TMP = $work
        & $makensis '/INPUTCHARSET' 'UTF8' "/DVERSION=$version" "/DPAYLOAD=$payload" "/DSETUP=$setup" "/DICON_FILE=$icon" "$PSScriptRoot\Luma.nsi"
        if ($LASTEXITCODE -ne 0) { throw 'Installer build failed.' }
    } finally {
        $env:TEMP, $env:TMP = $previousTemp, $previousTmp
    }
}
if ($Package -ne 'Installer') {
    & $python -B -m zipfile -c (Join-Path $staged "Luma-$version-Portable-x64.zip") $payload
    if ($LASTEXITCODE -ne 0) { throw 'Portable ZIP build failed.' }
}
$verifyTemplate = @'
@echo off
rem Checks the installer against SHA256SUMS.txt before starting it.
setlocal
set "HERE=%~dp0"
set "SETUP=Luma-@VERSION@-Setup-x64.exe"
powershell -NoProfile -ExecutionPolicy Bypass -Command "$d='%HERE%'; $n='%SETUP%'; $s=Join-Path $d $n; $line=(Get-Content (Join-Path $d 'SHA256SUMS.txt') | Where-Object { $_ -match [regex]::Escape($n) }); $e=($line -split '\s+')[0]; $a=(Get-FileHash $s -Algorithm SHA256).Hash.ToLower(); if ($a -eq $e) { Start-Process $s } else { Write-Host 'Checksum mismatch. The installer was not started.' -ForegroundColor Red; pause }"
'@
$verify = $verifyTemplate.Replace('@VERSION@', $version)
$verifyPath = Join-Path $staged 'verify-and-run.cmd'
[IO.File]::WriteAllText($verifyPath, $verify, [Text.UTF8Encoding]::new($false))

$sha = [Security.Cryptography.SHA256]::Create()
Get-ChildItem -LiteralPath $staged -File | ForEach-Object {
    $stream = $_.OpenRead()
    try { $hash = [BitConverter]::ToString($sha.ComputeHash($stream)).Replace('-', '').ToLowerInvariant() }
    finally { $stream.Dispose() }
    "$hash  $($_.Name)"
} |
    Set-Content -LiteralPath (Join-Path $staged 'SHA256SUMS.txt') -Encoding ASCII
$sha.Dispose()

$releaseRoot = Split-Path -Parent $release
New-Item -ItemType Directory -Path $releaseRoot -Force | Out-Null
foreach ($folder in @($work, $staged, $releaseRoot)) {
    if (Test-Path -LiteralPath $folder) {
        $item = Get-Item -LiteralPath $folder
        if (-not $item.FullName.StartsWith($repo + '\', [StringComparison]::OrdinalIgnoreCase) -or
            ($item.Attributes -band [IO.FileAttributes]::ReparsePoint)) { throw "Invalid output path: $folder" }
    }
}
[IO.Directory]::Move($staged, $release)
Get-ChildItem -LiteralPath $release
