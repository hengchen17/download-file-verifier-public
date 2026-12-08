<#
.SYNOPSIS
    Signs and verifies the tested second-version ZIP using your existing key pair.
.DESCRIPTION
    Place download-file-verifier-v2.zip beside this script. Use Python 3.11 or
    newer with cryptography 51.0.1 or newer installed in that Python environment.
    The destination is a new folder containing the ZIP, signature, and public key.
.EXAMPLE
    .\sign-release-v2.ps1 -PrivateKey 'D:\Signing Keys\publisher.key' -PublicKey 'D:\Signing Keys\publisher.pub'
.EXAMPLE
    .\sign-release-v2.ps1 -Algorithm ed25519 -PrivateKey '.\publisher.key' -PublicKey '.\publisher.pub' -OutputDirectory '.\release-ed25519'
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory)]
    [string] $PrivateKey,

    [Parameter(Mandatory)]
    [string] $PublicKey,

    [ValidateSet('ed25519', 'ml-dsa-65')]
    [string] $Algorithm = 'ml-dsa-65',

    [string] $OutputDirectory,

    [string] $PythonExecutable = 'python'
)

$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $false
$Algorithm = $Algorithm.ToLowerInvariant()
if (-not $PSBoundParameters.ContainsKey('OutputDirectory')) {
    $OutputDirectory = Join-Path $PSScriptRoot 'release-v2'
}

$zipName = 'download-file-verifier-v2.zip'
$expectedZipHash = 'A1B30C8701F907BC861D14A5CF1238A9E30E48A7855FACF92B61262FE2717B1D'
$sourceZip = Join-Path $PSScriptRoot $zipName
$privateFile = Get-Item -LiteralPath $PrivateKey
$publicFile = Get-Item -LiteralPath $PublicKey
if ($privateFile -isnot [IO.FileInfo] -or $publicFile -isnot [IO.FileInfo]) {
    throw 'PrivateKey and PublicKey must both point to files.'
}
if ($privateFile.FullName -eq $publicFile.FullName) {
    throw 'Select separate private and public key files.'
}

$python = Get-Command -Name $PythonExecutable -CommandType Application
$destination = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($OutputDirectory)
$parent = Split-Path -LiteralPath $destination
if (-not (Test-Path -LiteralPath $parent -PathType Container)) {
    throw "Output directory parent does not exist: $parent"
}
if (Test-Path -LiteralPath $destination) {
    throw "Output path already exists: $destination"
}

Add-Type -AssemblyName System.IO.Compression.FileSystem
$stage = Join-Path $parent ('.release-v2-' + [Guid]::NewGuid().ToString('N'))
$stagedZip = Join-Path $stage $zipName
$stagedPublic = Join-Path $stage "publisher-$Algorithm.pub"
$signature = "$stagedZip.sig"
$cli = Join-Path $stage 'file_verify.py'

function Invoke-Verifier([string] $Command, [string[]] $Arguments) {
    & $python.Source -B $cli $Command @Arguments --algorithm $Algorithm
    if ($LASTEXITCODE -ne 0) {
        throw "file_verify.py $Command failed (exit $LASTEXITCODE)."
    }
}

New-Item -ItemType Directory -Path $stage | Out-Null
try {
    Copy-Item -LiteralPath $sourceZip -Destination $stagedZip
    $zipStream = [IO.File]::OpenRead($stagedZip)
    $sha256 = [Security.Cryptography.SHA256]::Create()
    try {
        $zipHash = [BitConverter]::ToString($sha256.ComputeHash($zipStream)).Replace('-', '')
    } finally {
        $sha256.Dispose()
        $zipStream.Dispose()
    }
    if ($zipHash -ne $expectedZipHash) {
        throw 'The ZIP does not match the tested second-version archive.'
    }

    $archive = [IO.Compression.ZipFile]::OpenRead($stagedZip)
    try {
        [IO.Compression.ZipFileExtensions]::ExtractToFile($archive.GetEntry('file_verify.py'), $cli)
    } finally {
        $archive.Dispose()
    }

    Copy-Item -LiteralPath $publicFile.FullName -Destination $stagedPublic
    Invoke-Verifier 'sign' @($stagedZip, $privateFile.FullName, $signature)
    $null = Invoke-Verifier 'verify' @($stagedZip, $signature, $stagedPublic)
    $fingerprint = Invoke-Verifier 'fingerprint' @($stagedPublic)

    Remove-Item -LiteralPath $cli
    [IO.Directory]::Move($stage, $destination)
} finally {
    if (Test-Path -LiteralPath $stage -PathType Container) {
        foreach ($file in @($stagedZip, $stagedPublic, $signature, $cli)) {
            [IO.File]::Delete($file)
        }
        [IO.Directory]::Delete($stage)
    }
}

Write-Output 'Signature valid.'
Write-Output "Algorithm: $Algorithm"
Write-Output "Public key: $(Split-Path -Leaf $stagedPublic)"
Write-Output "Public key SHA-256 fingerprint: $fingerprint"
Write-Output "Release files: $destination"
