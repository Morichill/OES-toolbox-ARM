param(
    [Parameter(Mandatory)] [string] $Installer,
    [Parameter(Mandatory)] [ValidatePattern('^[0-9a-fA-F]{40}$')] [string] $Thumbprint,
    [string] $SignTool = 'signtool.exe',
    [string] $TimestampServer = 'http://timestamp.digicert.com'
)

$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
$path = (Resolve-Path -LiteralPath $Installer).Path
$certificate = Get-Item -LiteralPath "Cert:\CurrentUser\My\$Thumbprint"
if (!$certificate.HasPrivateKey -or $certificate.NotAfter -le (Get-Date)) {
    throw 'The certificate must have an accessible private key and be valid for signing.'
}

& $SignTool sign /sha1 $Thumbprint /fd SHA256 /tr $TimestampServer /td SHA256 $path
& $SignTool verify /pa /tw $path
$signature = Get-AuthenticodeSignature -FilePath $path
if ($signature.Status -ne 'Valid' -or !$signature.TimeStamperCertificate -or
    $signature.SignerCertificate.Thumbprint -ne $Thumbprint) {
    throw "Installer signature verification failed: $($signature.StatusMessage)"
}

$hash = Get-FileHash -LiteralPath $path -Algorithm SHA256
"$($hash.Hash.ToLowerInvariant())  $(Split-Path -Leaf $path)" | Set-Content -Encoding ascii -LiteralPath "$path.sha256"
