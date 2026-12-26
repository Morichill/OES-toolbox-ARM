param(
    [ValidateSet('ARM64', 'x64')]
    [string] $Architecture = 'ARM64',
    [ValidatePattern('^\d+\.\d+\.\d+$')]
    [string] $AppVersion = '1.2.0'
)

$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true

Push-Location (Join-Path $PSScriptRoot '..')
try {
    $platform = if ($Architecture -eq 'ARM64') { 'win-arm64' } else { 'win-amd64' }
    $pythonArch = $platform.Substring(4)
    $appName = "OES-toolbox-Windows-$Architecture"
    $version = python -c "import sys, sysconfig; assert sysconfig.get_platform() == sys.argv[1], 'Use the native Python build for the requested architecture'; print(sys.version.split()[0])" $platform
    $build = New-Item -ItemType Directory -Force build
    $buildPath = Join-Path $build.FullName ([guid]::NewGuid().ToString())
    $app = New-Item -ItemType Directory (Join-Path $buildPath $appName)
    $runtimePath = Join-Path $app.FullName 'runtime'
    $runtimeZip = Join-Path $buildPath 'python.zip'
    Invoke-WebRequest "https://www.python.org/ftp/python/$version/python-$version-embed-$pythonArch.zip" -OutFile $runtimeZip
    Expand-Archive -LiteralPath $runtimeZip -DestinationPath $runtimePath

    $packages = Join-Path $runtimePath 'Lib/site-packages'
    $wheelDir = Join-Path $buildPath 'wheel'
    $previousVersion = $env:SETUPTOOLS_SCM_PRETEND_VERSION
    try {
        $env:SETUPTOOLS_SCM_PRETEND_VERSION = $AppVersion
        python -m pip wheel --no-deps --wheel-dir $wheelDir .
    } finally {
        $env:SETUPTOOLS_SCM_PRETEND_VERSION = $previousVersion
    }
    $wheel = Join-Path $wheelDir "oes_toolbox-$AppVersion-py3-none-any.whl"
    python -m pip install --target $packages --only-binary=:all: --no-binary=pyerfa,sif-parser $wheel
    $pathConfig = Get-ChildItem -LiteralPath $runtimePath -Filter 'python*._pth'
    Add-Content -LiteralPath $pathConfig.FullName -Value 'Lib\site-packages'

    Copy-Item -LiteralPath 'OES-toolbox.py', 'LICENSE' -Destination $app.FullName
    @'
@echo off
start "" "%~dp0runtime\pythonw.exe" "%~dp0OES-toolbox.py"
'@ | Set-Content -LiteralPath (Join-Path $app.FullName 'OES-toolbox.cmd') -Encoding ascii

    & (Join-Path $runtimePath 'python.exe') (Resolve-Path 'tests/smoke_desktop.py') $platform $AppVersion

    $dist = New-Item -ItemType Directory -Force dist
    $output = Join-Path $dist.FullName "$appName.zip"
    Compress-Archive -LiteralPath $app.FullName -DestinationPath $output -Force
    Write-Output $output
} finally {
    Pop-Location
}
