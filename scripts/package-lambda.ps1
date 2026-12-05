param(
    [Parameter(Mandatory=$true)][string]$PublicTruststore,
    [Parameter(Mandatory=$true)][string]$OutputZip
)
$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path $PSScriptRoot -Parent
$jar = Join-Path $projectRoot 'target/client-sync-tlq.jar'
if (!(Test-Path -LiteralPath $jar -PathType Leaf)) { throw 'Build the shaded JAR first with mvn package.' }
if (!(Test-Path -LiteralPath $PublicTruststore -PathType Leaf)) { throw 'Supply a separately reviewed certificate-only RDS truststore.' }
if (Test-Path -LiteralPath $OutputZip) { throw 'Output already exists; choose a new ZIP filename.' }
Add-Type -AssemblyName System.IO.Compression.FileSystem
$zip = [System.IO.Compression.ZipFile]::Open($OutputZip, [System.IO.Compression.ZipArchiveMode]::Create)
try {
    [System.IO.Compression.ZipFileExtensions]::CreateEntryFromFile($zip, $jar, 'lib/client-sync-tlq.jar') | Out-Null
    [System.IO.Compression.ZipFileExtensions]::CreateEntryFromFile($zip, (Resolve-Path -LiteralPath $PublicTruststore).Path, 'rds-truststore.p12') | Out-Null
} finally { $zip.Dispose() }
Write-Output 'Created local Lambda ZIP. No deployment or AWS request was performed.'
