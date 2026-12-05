# Local reference only. No AWS calls, cloud invocation, persistent writes, or password logging.
param(
    [ValidateSet('Check', 'Verify')]
    [string]$Mode = 'Check',
    [string]$InputCsv = 'test-data/100K_RECORDS.csv',
    [string]$RunDirectory
)
& {
    $ErrorActionPreference = 'Stop'
    $projectRoot = [System.IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
    if (!(Test-Path -LiteralPath $projectRoot -PathType Container)) {
        throw 'Local Java working directory does not exist; stop.'
    }
    $runtimeJar = Join-Path $projectRoot 'test-output/aurora-round-v2-validated-20261113-8b65797a/client-sync-tlq-v2.jar'
    $referenceJar = Join-Path $projectRoot 'test-output/ohio-v2-100k-reference-ready-20261113/reference-verifier.jar'
    if (!(Test-Path -LiteralPath $runtimeJar) -or !(Test-Path -LiteralPath $referenceJar)) {
        throw 'Local reference package missing; stop.'
    }
    # Get-Command may return multiple Java installations; ProcessStartInfo requires one executable path.
    $javaCommand = Get-Command java.exe -CommandType Application -ErrorAction Stop | Select-Object -First 1
    $javaPath = (Get-Item -LiteralPath $javaCommand.Path -ErrorAction Stop).FullName
    if (!(Test-Path -LiteralPath $javaPath -PathType Leaf)) {
        throw 'Resolved java.exe is not an existing executable file; stop.'
    }
    Write-Output "Local Java executable: $javaPath"
    Write-Output "Local Java working directory: $projectRoot"
    $referenceArguments = 'check-stdin tlq_load_it'
    if ($Mode -eq 'Verify') {
        if ([string]::IsNullOrEmpty($RunDirectory)) { throw 'Completed cloud run directory is required.' }
        $csvPath = if ([System.IO.Path]::IsPathRooted($InputCsv)) { $InputCsv } else { Join-Path $projectRoot $InputCsv }
        $runPath = if ([System.IO.Path]::IsPathRooted($RunDirectory)) { $RunDirectory } else { Join-Path $projectRoot $RunDirectory }
        $csvPath = (Get-Item -LiteralPath $csvPath -ErrorAction Stop).FullName
        $runPath = (Get-Item -LiteralPath $runPath -ErrorAction Stop).FullName
        if (!(Test-Path -LiteralPath $csvPath -PathType Leaf) -or !(Test-Path -LiteralPath $runPath -PathType Container)) {
            throw 'Reference CSV or completed run directory is unavailable.'
        }
        $referenceArguments = 'verify-stdin "' + $csvPath + '" "' + $runPath + '" tlq_load_it'
    }
    $secret = Read-Host 'Existing local MySQL test account password (hidden)' -AsSecureString
    $pointer = [IntPtr]::Zero
    $characters = $null
    $bytes = $null
    $process = $null
    try {
        if ($secret.Length -eq 0) { throw 'No password entered; stop.' }
        $pointer = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secret)
        $characters = New-Object char[] $secret.Length
        for ($index = 0; $index -lt $secret.Length; $index++) {
            $characters[$index] = [char]([int][Runtime.InteropServices.Marshal]::ReadInt16($pointer, $index * 2) -band 0xffff)
        }
        $encoder = New-Object System.Text.UTF8Encoding($false, $true)
        $bytes = $encoder.GetBytes($characters)
        $prefix = [BitConverter]::GetBytes([int]$bytes.Length)
        if ([BitConverter]::IsLittleEndian) { [Array]::Reverse($prefix) }
        $start = New-Object System.Diagnostics.ProcessStartInfo
        $start.FileName = $javaPath
        $start.Arguments = '-Xmx1g -cp "' + $referenceJar + ';' + $runtimeJar + '" edu.uw.tcss562.tlq.CloudRoundReferenceMain ' + $referenceArguments
        $start.WorkingDirectory = $projectRoot
        $start.UseShellExecute = $false
        $start.RedirectStandardInput = $true
        # Suppress inherited JVM option injection without displaying environment values.
        foreach ($key in @('JAVA_TOOL_OPTIONS', 'JDK_JAVA_OPTIONS', '_JAVA_OPTIONS', 'CLASSPATH')) {
            $start.EnvironmentVariables.Remove($key)
        }
        $process = New-Object System.Diagnostics.Process
        $process.StartInfo = $start
        if (!$process.Start()) { throw 'Local Java process could not start.' }
        $pipe = $process.StandardInput.BaseStream
        $pipe.Write($prefix, 0, $prefix.Length)
        $pipe.Write($bytes, 0, $bytes.Length)
        $pipe.Flush()
        $process.StandardInput.Close()
        $process.WaitForExit()
        if ($process.ExitCode -ne 0) {
            throw 'Local reference check failed; preserve its diagnostic report. Do not start or repeat the cloud round.'
        }
    }
    finally {
        if ($null -ne $characters) { [Array]::Clear($characters, 0, $characters.Length) }
        if ($null -ne $bytes) { [Array]::Clear($bytes, 0, $bytes.Length) }
        if ($pointer -ne [IntPtr]::Zero) { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($pointer) }
        if ($null -ne $secret) { $secret.Dispose() }
        if ($null -ne $process) { $process.Dispose() }
    }
}
