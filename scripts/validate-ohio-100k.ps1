# One manual Ohio v2 100K functional validation; no automatic retries.
# Login region: us-west-2. Resource and signing region: us-east-2.
& {
    $ErrorActionPreference = 'Stop'
    $runtimeJar = 'test-output/aurora-round-v2-validated-20261113-8b65797a/client-sync-tlq-v2.jar'
    & (Join-Path $PSScriptRoot 'check-ohio-local-reference.ps1') -Mode Check
    if (Test-Path -LiteralPath '.local-round.lock') { throw 'Existing round lock requires reconciliation; do not remove it automatically.' }
    if ((Get-FileHash -LiteralPath 'test-data/100K_RECORDS.csv' -Algorithm SHA256).Hash.ToLowerInvariant() -ne 'c331ae9768ca713327fc51feb06e2240a806c953beac182399b34e7b5e8d1fb5') { throw 'Input CSV hash mismatch.' }
    if ((Get-FileHash -LiteralPath $runtimeJar -Algorithm SHA256).Hash.ToLowerInvariant() -ne '62e11aebbce6004e3cc5816baed82a43c88c9a12f3d67824477040adfa38e607') { throw 'Validated runtime JAR hash mismatch.' }

    & aws login --profile tcss562-dev --region us-west-2
    if ($LASTEXITCODE -ne 0) { throw 'Login failed; do not start the cloud round.' }
    $identityText = & aws sts get-caller-identity --profile tcss562-dev --region us-east-2 --output json
    if ($LASTEXITCODE -ne 0) { throw 'Identity check failed.' }
    $identity = ($identityText -join "`n") | ConvertFrom-Json
    if ($identity.Account -ne '803964124311' -or $identity.Arn -ne 'arn:aws:iam::803964124311:user/tlq-dev') { throw 'Unexpected identity; stop.' }
    & python scripts/login_expiry_metadata.py
    if ($LASTEXITCODE -ne 0) { throw 'Login provider metadata unavailable; stop.' }
    $clusterState = & aws rds describe-db-clusters --db-cluster-identifier tcss562-sync-aurora --query 'DBClusters[0].Status' --output text --profile tcss562-dev --region us-east-2
    if ($LASTEXITCODE -ne 0 -or $clusterState -ne 'available') { throw 'Aurora cluster is not confirmed available; stop without starting it.' }
    $writerState = & aws rds describe-db-instances --db-instance-identifier tcss562-sync-writer --query 'DBInstances[0].DBInstanceStatus' --output text --profile tcss562-dev --region us-east-2
    if ($LASTEXITCODE -ne 0 -or $writerState -ne 'available') { throw 'Aurora writer is not confirmed available; stop.' }

    $validationRoot = 'test-output/ohio-v2-100k-functional-' + [guid]::NewGuid().ToString()
    New-Item -ItemType Directory -Path $validationRoot | Out-Null
    $env:AWS_MAX_ATTEMPTS = '1'
    # Keep a dedicated terminal open; do not enable shell tracing or sleep the computer.
    & 'C:\Program Files\Git\bin\bash.exe' scripts/tlq-round.sh `
      --csv test-data/100K_RECORDS.csv --batch-size 200 `
      --auth aws-iam --profile tcss562-dev --region us-east-2 --timeout-seconds 60 `
      --prepare-url https://xl72e6jctn67akchdqbxy4yfyu0cxdze.lambda-url.us-east-2.on.aws/ `
      --transform-url https://ctzkgzwmo5wmvgbv3u5kao4fgq0ouqst.lambda-url.us-east-2.on.aws/ `
      --load-url https://g4q3okzlbvf6wglm7wvspvirnu0clrwz.lambda-url.us-east-2.on.aws/ `
      --query-url https://u3flfvylmu7yjjyafbnz4almmq0cemac.lambda-url.us-east-2.on.aws/ `
      --jar $runtimeJar --output-root "$validationRoot/runs" 2>&1 | Tee-Object -FilePath "$validationRoot/client.log"
    if ($LASTEXITCODE -ne 0) { throw 'Cloud round stopped; preserve its lock and report. Do not retry.' }
    $runs = @(Get-ChildItem -LiteralPath "$validationRoot/runs" -Directory)
    if ($runs.Count -ne 1) { throw 'Unexpected run directory count; stop.' }
    & (Join-Path $PSScriptRoot 'check-ohio-local-reference.ps1') -Mode Verify -InputCsv 'test-data/100K_RECORDS.csv' -RunDirectory $runs[0].FullName
    Write-Output "Functional validation passed. Report: $($runs[0].FullName)/reference-verification.json"
}
