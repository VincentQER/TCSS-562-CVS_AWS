"""Update existing handoff/progress with the read-only audit; no cloud actions."""
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
text='''## Full Query request-chain audit found a missing execution-environment refresh step - 2026-11-27 UTC

READ-ONLY audit and local no-network diagnostics ONLY: no IAM/Secret/helper change, invocation, DDL, deployment, Prepare or data test. Complete result test-output/query-request-chain-20261127T043850Z/REQUEST_CHAIN.md and request-chain-summary.json. Fresh role/three resource policies/endpoint/KMS/helper artifact checked, not just simulation. All three actual requests have the same visible assumed-role ARN/principal/session creation04:14:46Z, account/Ohio/VPC endpoint/SDK/TLS/host; their actual resource ARNs match grants. Prepare/Load versions and AWSCURRENT directly match. Failed Query requestParameters is NULL and no additionalEventData supplies fields: its historical VersionId/Stage are UNKNOWN, not proven omitted. Current role policy equals phase B; no attached/boundary or Secret resource policies; endpoint helper principal/region/patterns cover all three. No visible field-based policy mismatch was proved.

Frozen deployed ZIP/hash/JAR bytecode confirm exact request setters; anonymous/no-network actual-SDK marshalling captured correct ARN/version/AWSCURRENT/host for each pin. Zero real credentials, values or network requests in that local test. This is NOT historical wire capture. Query CloudTrail canonical denial is no identity-based allow, request5c14712b-3574-4a65-8cd4-2ed3538baf59. Do not assert password mismatch, propagation delay or an invented missing grant.

Specific documented workflow gap: runtime session issued04:14:46Z, Query permission update submitted04:14:58Z, failure04:15:07Z; helper LastModified is still04:05:49Z. No helper update followed adding execution-role permission. AWS explicitly directs a trivial function code/config update after such permission additions to replace instances with outdated credentials (https://docs.aws.amazon.com/lambda/latest/dg/permissions-executionrole-update.html). Our orchestration omitted this step. This proves a workflow omission, not every internal historical authorization mechanism.

ONE unapplied repair proposal: admin-helper/helper-execution-refresh.REVIEW.json and helper-execution-refresh.request.REVIEW.json (under rds-mysql-alignment from deployment/) contain a Description-only update for existing helper with RevisionId guard. No IAM, role, code, environment/VPC/runtime/memory/timeout, Secret or business change. No rebuild required. After explicit approval, fresh-state checks, single update and Active/Successful/newRevision/config acceptance, perform ONE separately authorized read-only inspectExactRecovery and verify actual3 requests plus new visible session creation after grant. First resumeExactRecovery/DDL and reviewed downstream deployment/one1K/cleanup only after acceptance. Do not create Query, run old initialize/recover or clear existing STOP files. No further permission broadening proposed.

If needed, a no-value diagnostic plan allowlists request ARN/version/stage/region/host/attempt in readPinned and aborts before HTTP transport; no headers/credentials/response/body/debug/password hashes. It would require helper-code/invocation approval and has not been deployed. Only the offline equivalent ran. Persistent failure with matching fields should use the exact request evidence for AWS-side evaluation, not guessed grants. All current3 Secrets/temporary resources/old Aurora/packages/reports remain; zero RDS1K/timing samples, no cleanup or running request. Joe startTime clarification remains non-blocking.

'''
for relative in ['deployment/HANDOFF.md','deployment/PROGRESS.md','deployment/rds-mysql-alignment/IMPLEMENTATION.md']:
    p=ROOT/relative; old=p.read_text(encoding='utf-8-sig'); header,body=old.split('\n',1)
    p.write_text(header+'\n\n'+text+body.lstrip('\n'),encoding='utf-8')
print('Recorded read-only chain audit and unapplied single-refresh proposal.')
