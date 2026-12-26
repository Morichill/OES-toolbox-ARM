param(
    [ValidateSet('ARM64', 'x64')]
    [string] $Architecture = 'ARM64',
    [string] $PortableZip = "dist/OES-toolbox-Windows-$Architecture.zip",
    [ValidatePattern('^\d+\.\d+\.\d+$')]
    [string] $AppVersion = '1.2.0',
    [string] $Compiler
)

$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true

$portablePath = (Resolve-Path -LiteralPath $PortableZip).Path
$repo = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$work = New-Item -ItemType Directory -Path (Join-Path $repo "build/installer-$([guid]::NewGuid().ToString('N'))")
[IO.Compression.ZipFile]::ExtractToDirectory($portablePath, $work.FullName)
$payload = Join-Path $work.FullName "OES-toolbox-Windows-$Architecture"
$metadata = Join-Path $payload "runtime/Lib/site-packages/oes_toolbox-$AppVersion.dist-info/METADATA"
if (!(Test-Path -LiteralPath $metadata -PathType Leaf)) {
    throw "The portable ZIP must contain OES Toolbox $AppVersion. Rebuild it with the matching -AppVersion."
}
$machine = if ($Architecture -eq 'ARM64') { 0xaa64 } else { 0x8664 }
$innoArch = if ($Architecture -eq 'ARM64') { 'arm64' } else { 'x64os' }

$python = [IO.BinaryReader]::new([IO.File]::OpenRead((Join-Path $payload 'runtime/pythonw.exe')))
try {
    $python.BaseStream.Position = 0x3c
    $python.BaseStream.Position = $python.ReadUInt32()
    if ($python.ReadUInt32() -ne 0x00004550 -or $python.ReadUInt16() -ne $machine) {
        throw "The portable ZIP must include native $Architecture Python."
    }
} finally {
    $python.Dispose()
}

if (!$Compiler) {
    $innoSetup = Join-Path $work.FullName 'innosetup-6.7.4.exe'
    Invoke-WebRequest 'https://github.com/jrsoftware/issrc/releases/download/is-6_7_4/innosetup-6.7.4.exe' -OutFile $innoSetup -MaximumRetryCount 4 -RetryIntervalSec 3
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
$languages = [ordered]@{
    'ChineseSimplified.isl' = '7d544b9bb1d142cfa11f2e5d3cc8abe2e55f8e066c5124e3772675aa236e1278'
    'ChineseTraditional.isl' = 'ab22b0ebf82969d1c9a7208e0e9f60e5119c0c95b9dacc00eb8e5582c7d3c604'
}
foreach ($language in $languages.GetEnumerator()) {
    $translation = Join-Path $work.FullName $language.Key
    Invoke-WebRequest "https://raw.githubusercontent.com/jrsoftware/issrc/is-6_7_4/Files/Languages/Unofficial/$($language.Key)" -OutFile $translation -MaximumRetryCount 4 -RetryIntervalSec 3
    if ((Get-FileHash -LiteralPath $translation -Algorithm SHA256).Hash -ne $language.Value) {
        throw "Inno Setup translation checksum mismatch for $($language.Key)."
    }
}
$script = Join-Path $repo 'installer/windows.iss'
& $Compiler '/Qp' "/DAppVersion=$AppVersion" "/DPayload=$payload" "/DInnoArch=$innoArch" "/DArchitecture=$Architecture" "/DLanguages=$($work.FullName)" "/O$($dist.FullName)" $script
$installer = Get-Item -LiteralPath (Join-Path $dist.FullName "OES-Toolbox-Windows-$Architecture-Setup.exe")
$hash = Get-FileHash -LiteralPath $installer.FullName -Algorithm SHA256
"$($hash.Hash.ToLowerInvariant())  $($installer.Name)" | Set-Content -Encoding ascii -LiteralPath "$($installer.FullName).sha256"
Write-Output $installer.FullName
