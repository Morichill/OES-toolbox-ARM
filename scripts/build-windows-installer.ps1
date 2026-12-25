param(
    [string] $PortableZip = 'dist/OES-toolbox-Windows-ARM64.zip',
    [ValidatePattern('^\d+\.\d+\.\d+$')]
    [string] $AppVersion = '1.0.0',
    [string] $Compiler
)

$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true

$portablePath = (Resolve-Path -LiteralPath $PortableZip).Path
$repo = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$work = New-Item -ItemType Directory -Path (Join-Path $repo "build/installer-$([guid]::NewGuid().ToString('N'))")
Expand-Archive -LiteralPath $portablePath -DestinationPath $work.FullName
$payload = Join-Path $work.FullName 'OES-toolbox-Windows-ARM64'

$python = [IO.BinaryReader]::new([IO.File]::OpenRead((Join-Path $payload 'runtime/pythonw.exe')))
try {
    $python.BaseStream.Position = 0x3c
    $python.BaseStream.Position = $python.ReadUInt32()
    if ($python.ReadUInt32() -ne 0x00004550 -or $python.ReadUInt16() -ne 0xaa64) {
        throw 'The portable ZIP must include native ARM64 Python.'
    }
} finally {
    $python.Dispose()
}

if (!$Compiler) {
    $innoSetup = Join-Path $work.FullName 'innosetup-6.7.4.exe'
    Invoke-WebRequest 'https://github.com/jrsoftware/issrc/releases/download/is-6_7_4/innosetup-6.7.4.exe' -OutFile $innoSetup
    if ((Get-FileHash -LiteralPath $innoSetup -Algorithm SHA256).Hash -ne 'a549929319f9120716677c685535ca4671e4b937b5fdc87e2585f32d8eb30e8c') {
        throw 'Inno Setup download checksum mismatch.'
    }
    $compilerDir = Join-Path $work.FullName 'Inno Setup'
    $process = Start-Process -FilePath $innoSetup -ArgumentList @('/VERYSILENT', '/SUPPRESSMSGBOXES', '/NORESTART', '/CURRENTUSER', '/PORTABLE=1', "/DIR=`"$compilerDir`"") -PassThru -Wait -WindowStyle Hidden
    if ($process.ExitCode -ne 0) {
        throw "Inno Setup compiler installation failed with exit code $($process.ExitCode)."
    }
    $Compiler = Join-Path $compilerDir 'ISCC.exe'
}

$dist = New-Item -ItemType Directory -Force -Path (Join-Path $repo 'dist')
$script = Join-Path $repo 'installer/windows-arm64.iss'
& $Compiler '/Qp' "/DAppVersion=$AppVersion" "/DPayload=$payload" "/O$($dist.FullName)" $script
$installer = Get-Item -LiteralPath (Join-Path $dist.FullName 'OES-Toolbox-Windows-ARM64-Setup.exe')
$hash = Get-FileHash -LiteralPath $installer.FullName -Algorithm SHA256
"$($hash.Hash.ToLowerInvariant())  $($installer.Name)" | Set-Content -Encoding ascii -LiteralPath "$($installer.FullName).sha256"
Write-Output $installer.FullName
