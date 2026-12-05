param(
    [Parameter(Mandatory = $true)]
    [ValidatePattern('^http://127\.0\.0\.1:[0-9]+$')]
    [string]$BaseUrl,
    [ValidatePattern('^[A-Za-z0-9_]+$')]
    [string]$LocalUser = 'tlq_load_it'
)

# Manual foreground validation only. Java prompts for passwords without echo.
$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
$bashExecutable = 'C:\Program Files\Git\usr\bin\bash.exe'
if (-not (Test-Path -LiteralPath $bashExecutable)) {
    throw 'Git Bash was not found at the documented path.'
}
$outputRoot = Join-Path $projectRoot ('test-output\local-round-real-' + [guid]::NewGuid().ToString('N'))
$classPath = 'target/test-classes;target/client-sync-tlq.jar'

Push-Location $projectRoot
try {
    if (-not (Test-Path -LiteralPath 'target/client-sync-tlq.jar') -or
        -not (Test-Path -LiteralPath 'target/test-classes/edu/uw/tcss562/tlq/LocalRoundVerifyMain.class')) {
        throw 'Build the updated sources with mvn -o package before validation.'
    }
    $workloads = @(
        @{ Name = '1k'; File = '1K_RECORDS.csv'; Rows = 998 },
        @{ Name = '10k'; File = '10K_RECORDS.csv'; Rows = 9998 }
    )
    # Resolve both inputs before any destructive preparation starts.
    foreach ($workload in $workloads) {
        $candidate = Join-Path 'test-data' $workload.File
        if (-not (Test-Path -LiteralPath $candidate)) { $candidate = $workload.File }
        if (-not (Test-Path -LiteralPath $candidate)) { throw ('Input not found: ' + $workload.File) }
        $workload.Csv = (Resolve-Path -LiteralPath $candidate).Path
    }
    foreach ($workload in $workloads) {
        $workloadOutput = Join-Path $outputRoot $workload.Name
        Write-Host ('Starting local functional validation: ' + $workload.Name + '; expected rows=' + $workload.Rows)
        Write-Host 'Preparation rebuilds ONLY tcss562_round_it.payments_raw and tcss562_round_it.loaded_destination_objects.'
        & $bashExecutable scripts/tlq-round.sh --local-db-user $LocalUser `
            --csv $workload.Csv --batch-size 200 --auth none --output-root $workloadOutput `
            --transform-url ($BaseUrl + '/transform') --load-url ($BaseUrl + '/load') --query-url ($BaseUrl + '/query')
        if ($LASTEXITCODE -ne 0) { throw 'Pipeline failed or commit is uncertain. Stop; do not retry or start the next workload.' }
        $runs = @(Get-ChildItem -LiteralPath $workloadOutput -Directory)
        if ($runs.Count -ne 1) { throw 'Expected exactly one new run directory.' }
        $runDirectory = $runs[0].FullName
        & java -cp $classPath edu.uw.tcss562.tlq.LocalRoundVerifyMain $workload.Csv $runDirectory $LocalUser $workload.Rows
        if ($LASTEXITCODE -ne 0) { throw 'Read-only verification failed. Stop; do not start the next workload.' }
        $verification = Get-Content -Raw -LiteralPath (Join-Path $runDirectory 'verification.json') | ConvertFrom-Json
        if ($verification.status -ne 'PASSED' -or $verification.checkedRows -ne $workload.Rows) {
            throw 'Verification report is not a complete pass.'
        }
        foreach ($group in @('overall', 'state', 'hospital')) {
            $check = $verification.queries.$group
            if ($check.status -ne 'PASSED' -or $check.totalRecordCount -ne $workload.Rows) {
                throw ('Incomplete group verification: ' + $group)
            }
            Write-Host ('Verified ALL ' + $group + ' groups: ' + $check.groupsChecked)
            Write-Host ('Full result: ' + (Join-Path $runDirectory ('responses\query-' + $group + '.json')))
        }
        Write-Host ('Saved functional evidence: ' + $runDirectory)
        # The next workload can only start after every check above succeeds.
    }
    Write-Host '1K and 10K local real-MySQL functional validation passed. This is NOT a formal benchmark.'
    Write-Host ('Evidence root: ' + $outputRoot)
} finally {
    Pop-Location
}
