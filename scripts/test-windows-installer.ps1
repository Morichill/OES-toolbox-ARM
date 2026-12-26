param(
    [ValidateSet('ARM64', 'x64')]
    [string] $Architecture = 'ARM64',
    [ValidatePattern('^\d+\.\d+\.\d+$')]
    [string] $AppVersion = '1.2.0'
)

$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true

$repo = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$installer = Join-Path $repo "dist/OES-Toolbox-Windows-$Architecture-Setup.exe"
$platform = if ($Architecture -eq 'ARM64') { 'win-arm64' } else { 'win-amd64' }
$testDir = New-Item -ItemType Directory -Path (Join-Path $env:RUNNER_TEMP "OES Toolbox $([guid]::NewGuid().ToString('N'))")
$app = Join-Path $testDir.FullName 'Application'
$uninstallKey = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\{BA76CBB0-A929-48F8-B78C-310CB47BFDAA}_is1'
$shortcut = Join-Path ([Environment]::GetFolderPath('Programs')) 'OES Toolbox.lnk'
$helpShortcut = Join-Path ([Environment]::GetFolderPath('Programs')) 'OES Toolbox Help.lnk'

$options = @('/VERYSILENT', '/SUPPRESSMSGBOXES', '/NORESTART')
$install = Start-Process -FilePath $installer -ArgumentList ($options + "/DIR=`"$app`"" + '/LANG=english') -PassThru -Wait -WindowStyle Hidden
if ($install.ExitCode -ne 0) {
    throw "Installing OES Toolbox failed with exit code $($install.ExitCode)."
}
try {
    $registeredApp = Get-ItemProperty -LiteralPath $uninstallKey
    $shell = New-Object -ComObject WScript.Shell
    $link = $shell.CreateShortcut((Resolve-Path -LiteralPath $shortcut).Path)
    $helpLink = $shell.CreateShortcut((Resolve-Path -LiteralPath $helpShortcut).Path)
    if ($registeredApp.DisplayName -notlike 'OES Toolbox*' -or $registeredApp.DisplayVersion -ne $AppVersion -or
        $link.TargetPath -ne (Join-Path $app 'runtime/pythonw.exe') -or
        $link.Arguments -ne ('"' + (Join-Path $app 'OES-toolbox.py') + '"') -or
        $helpLink.TargetPath -ne $link.TargetPath -or $helpLink.Arguments -ne ($link.Arguments + ' --show-help')) {
        throw 'Installation did not register the application and its Start menu shortcut.'
    }

    & (Join-Path $app 'runtime/python.exe') (Join-Path $repo 'tests/smoke_desktop.py') $platform $AppVersion
} finally {
    $uninstaller = Get-ChildItem -LiteralPath $app -Filter 'unins*.exe' | Select-Object -First 1
    $uninstall = Start-Process -FilePath $uninstaller.FullName -ArgumentList $options -PassThru -Wait -WindowStyle Hidden
    if ($uninstall.ExitCode -ne 0) {
        throw "Uninstalling OES Toolbox failed with exit code $($uninstall.ExitCode)."
    }
    if ((Test-Path -LiteralPath (Join-Path $app 'runtime/pythonw.exe')) -or
        (Test-Path -LiteralPath $shortcut) -or (Test-Path -LiteralPath $helpShortcut) -or
        (Test-Path -LiteralPath $uninstallKey)) {
        throw 'Uninstall left application files, the shortcut, or Windows registration behind.'
    }
}
