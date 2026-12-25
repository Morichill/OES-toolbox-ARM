$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true

Push-Location (Join-Path $PSScriptRoot '..')
try {
    $version = python -c "import sys, sysconfig; assert sysconfig.get_platform() == 'win-arm64', 'Use native Windows ARM64 Python'; print(sys.version.split()[0])"
    $build = New-Item -ItemType Directory -Force build
    $buildPath = Join-Path $build.FullName ([guid]::NewGuid().ToString())
    $app = New-Item -ItemType Directory (Join-Path $buildPath 'OES-toolbox-Windows-ARM64')
    $runtimePath = Join-Path $app.FullName 'runtime'
    $runtimeZip = Join-Path $buildPath 'python.zip'
    Invoke-WebRequest "https://www.python.org/ftp/python/$version/python-$version-embed-arm64.zip" -OutFile $runtimeZip
    Expand-Archive -LiteralPath $runtimeZip -DestinationPath $runtimePath

    $packages = Join-Path $runtimePath 'Lib/site-packages'
    python -m pip install --target $packages --only-binary=:all: --no-binary=pyerfa,sif-parser .
    $pathConfig = Get-ChildItem -LiteralPath $runtimePath -Filter 'python*._pth'
    Add-Content -LiteralPath $pathConfig.FullName -Value 'Lib\site-packages'

    Copy-Item -LiteralPath 'OES-toolbox.py', 'LICENSE' -Destination $app.FullName
    @'
@echo off
start "" "%~dp0runtime\pythonw.exe" "%~dp0OES-toolbox.py"
'@ | Set-Content -LiteralPath (Join-Path $app.FullName 'OES-toolbox.cmd') -Encoding ascii

    & (Join-Path $runtimePath 'python.exe') (Resolve-Path 'tests/smoke_windows_arm64.py')

    $dist = New-Item -ItemType Directory -Force dist
    $output = Join-Path $dist.FullName 'OES-toolbox-Windows-ARM64.zip'
    Compress-Archive -LiteralPath $app.FullName -DestinationPath $output -Force
    Write-Output $output
} finally {
    Pop-Location
}
