# Aurora Deployment: Administrator Initialization and Developer Function Updates

Current short-course schedule and hourly/residual cost estimate: [SHORT_COURSE_EXPERIMENT.md](SHORT_COURSE_EXPERIMENT.md). Prepare first, then concentrate deployment/testing and approved cleanup; do not assume a full month of runtime.

Status: prepared and tested locally only. No AWS deployment, policy application, or permission validation has occurred. This workflow supersedes the former developer-owned infrastructure workflow and Secret Project-tag prerequisite. Do not use historical commands from earlier reviews.

## Entry points and identity controls

- `python deployment/aurora/admin.py ACTION --admin-profile PROFILE --expected-admin-arn ARN`: explicit non-default, non-developer administrator profile and exact same-account IAM user or STS assumed-role session ARN. Every online action first checks STS account and exact ARN; root is rejected. Matching an ARN confirms identity, not administrative permissions. AccessDenied stops the action without widening or fallback.
- `python deployment/aurora/deploy.py ACTION`: developer-only entry, fixed `tcss562-dev`, exact `arn:aws:iam::803964124311:user/tlq-dev`, region `us-east-2`. No administrator profile override, Init, IAM write, or infrastructure lifecycle actions.
- `create.sh` remains a Git Bash wrapper for the developer entry only.
- Mutating actions without `--execute` print a local preview and make **no AWS calls**. With `--execute`, the preview is printed before STS and writes; all three local review gates must be true. A failed action stops without automatic retry, rollback, or permission changes. AWS waiters poll read-only status; they do not resubmit writes.
- `identity` is read-only and needs no completed deployment config. `plan` is local. `package` writes only ignored local artifacts and does not upload anything. `preflight`, `verify`, and `init-policy` use read-only account APIs; `init-policy` writes only an ignored ARN policy draft locally. `verify-schema` invokes the read-only SQL verification operation and requires `--execute` because invoking Lambda is not a control-plane Describe.

## First command

Replace both placeholders with the independently approved administrator identity. Do not use root or tcss562-dev. For federation, supply the exact current assumed-role session ARN, not an IAM role ARN.

```bash
python deployment/aurora/admin.py identity \
  --admin-profile YOUR_APPROVED_ADMIN_PROFILE \
  --expected-admin-arn 'arn:aws:iam::803964124311:user/YOUR_ADMIN_USER'
```

Impact: one `sts:GetCallerIdentity` request using the explicit profile and Ohio region. Prints only verified ARN/profile/region. Does not read secret values, create resources, modify permissions, or require database configuration. The repository cannot choose the administrator profile/ARN on the user's behalf.

## Configuration and local package

Preserve existing config.local.json. The user selected `8.4.mysql_aurora.8.4.10`; teammate version alignment remains pending. Example EngineVersion is intentionally empty. Supply at least two distinct-AZ reviewed subnets in the fixed reviewed VPC; policy drafts name the three previously inspected subnet IDs. Selecting other IDs requires review of the drafts first. The local config may remain incomplete, so identity can be checked before plan.

Review `EngineVersionConfirmed`, `NetworkReviewed`, and `SchemaReviewed`; never set them merely to bypass a gate. Keep single writer, db.t4g.large, Aurora Standard, private DB, backups 7 days, deletion protection, Java 21 x86_64, 512 MiB/30 seconds and concurrency 2 unless separately approved. Init uses 120 seconds/concurrency 1. Engine alignment and final subnet selection remain human decisions.

Build the existing Java code and obtain the reviewed public RDS CA bundle before packaging:

```bash
mvn clean package
python deployment/aurora/deploy.py package --ca-bundle test-output/us-east-2-bundle.pem
```

The public CA bundle is not a credential. Packaging retains normal JDK HTTPS roots and adds RDS CAs, then packages the current JAR/public truststore in ignored test-output/aurora-deploy/lambda.zip. Existing truststore stops repackaging: review/archive old local artifacts before another package. No S3 upload; direct ZIP must be at most 50 MiB. Review the printed SHA256. Credential values never enter the ZIP or CLI arguments.

## Reviewed permission documents

These are additive review drafts, not policies that have been applied. Other attached policies can grant additional access; removing an action from a draft does not revoke an existing AWS grant. An administrator must review and explicitly approve any attachment/replacement. Never attach administrator drafts to tlq-dev.

| File | Identity and scope |
| --- | --- |
| administrator-bootstrap-policy.review.json | Foundation stack, exactly three roles and two application Secret name patterns; conditional RDS service-linked role creation, only if confirmed absent and separately approved |
| administrator-infrastructure-policy.review.json | Exact project RDS resources/infra stack, fixed VPC/subnets, tag-scoped SG/endpoint creation; generated regional RDS managed-secret namespace and required KMS metadata |
| administrator-init-policy.review.json | Exact Init function/log/PassRole, reading two stack outputs, managing temporary inline policy on the exact Init role |
| administrator-cleanup-policy.review.json | Exact project RDS/infra stack and tag-scoped SG/endpoint cleanup; retains snapshot review requirement |
| developer-infrastructure-policy.review.json | Read-only DescribeStacks on the two exact stack-name patterns for configuration outputs; no RDS/network/Secrets writes |
| developer-functions-policy.review.json | Create/update/get/concurrency on Load/Query only; exact two role PassRole to Lambda; own logs, AWS_IAM URLs and signed calls |
| developer-cleanup-policy.review.json | Delete only Load/Query functions/URLs and their exact log groups; no Init/RDS/network/Secret/IAM deletion |

Administrator infrastructure CreateSecret/TagResource is restricted to `arn:aws:secretsmanager:us-east-2:803964124311:secret:rds!cluster-*` and Ohio, without assuming Project-tag propagation. This namespace can include other RDS cluster secrets in the account/region; it does not establish exact project ownership. It is administrator-only initialization authority, not a developer permission or a complete permissions boundary. There is no separate inquiry into tag propagation.

The administrator bootstrap/init IAM PutRolePolicy permissions can manage policies on their stated roles; they are not restricted by IAM to particular JSON contents. Administrator authority must remain controlled. The scripts do not attach developer policies. Existing AWS grants must be separately reconciled; no automatic expansion or revocation.

Resource-capable Describe operations remain exact-scoped. Unscopable regional inventories and GetRandomPassword require Resource=*. Default-service KMS metadata is shared. SG/endpoint Project tags are authorization labels, not proof of stack ownership: review stack physical IDs before cleanup. ModifyDBCluster permits other modifications to the exact cluster, not just deletion protection. No new snapshot deletion rights are included.

## Exact administrator and developer operation order

Run one action at a time, review its result, and stop on failure. The following Bash variables contain only profile/identity metadata, not credentials:

```bash
ADMIN_PROFILE='YOUR_APPROVED_ADMIN_PROFILE'
ADMIN_ARN='arn:aws:iam::803964124311:user/YOUR_ADMIN_USER'
CFG='deployment/aurora/config.local.json'
```

1. Run the administrator identity command above. Review all permission drafts through the administrator's existing authority. If needed, manually check AWSServiceRoleForRDS; creating it is separately approved, not an automatic fallback.
2. Review config and local plan, then run administrator read-only preflight. It saves network metadata for review and does not prove SQL/TLS connectivity.

```bash
python deployment/aurora/admin.py plan --admin-profile "$ADMIN_PROFILE" --expected-admin-arn "$ADMIN_ARN" --config "$CFG"
python deployment/aurora/admin.py preflight --admin-profile "$ADMIN_PROFILE" --expected-admin-arn "$ADMIN_ARN" --config "$CFG"
```

3. After subnet/engine/schema review and explicit deployment approval, preview and create foundation. Repeat the same preview-then-execute pattern for every later mutation.

```bash
python deployment/aurora/admin.py create-foundation --admin-profile "$ADMIN_PROFILE" --expected-admin-arn "$ADMIN_ARN" --config "$CFG"
python deployment/aurora/admin.py create-foundation --admin-profile "$ADMIN_PROFILE" --expected-admin-arn "$ADMIN_ARN" --config "$CFG" --execute
python deployment/aurora/admin.py create-infra --admin-profile "$ADMIN_PROFILE" --expected-admin-arn "$ADMIN_ARN" --config "$CFG"
python deployment/aurora/admin.py create-infra --admin-profile "$ADMIN_PROFILE" --expected-admin-arn "$ADMIN_ARN" --config "$CFG" --execute
python deployment/aurora/admin.py verify --admin-profile "$ADMIN_PROFILE" --expected-admin-arn "$ADMIN_ARN" --config "$CFG"
```

Foundation creates the existing two generated application Secrets and three runtime roles. Ref on each Secret resolves to its actual ARN, so Load/Query role permissions already use actual app ARNs. Infrastructure creates the private DB/network/endpoint and uses ManageMasterUserPassword=true, not a supplied master password. No master password values are retrieved by these scripts. Stack creation waits for completion; disabled rollback preserves failures for review and can leave billable partial resources. Never blindly resubmit.

4. Package the current JAR locally. Administrator previews/deploys Init without its master grant; developer separately checks identity and previews/deploys Load/Query. Add --execute only after reviewing each preview.

```bash
python deployment/aurora/admin.py deploy-init --admin-profile "$ADMIN_PROFILE" --expected-admin-arn "$ADMIN_ARN" --config "$CFG"
python deployment/aurora/deploy.py identity
python deployment/aurora/deploy.py deploy-functions --config "$CFG"
```

5. Administrator generates/reviews the exact master ARN policy, grants it only to Init, and invokes existing schema/user initialization. Each of the following mutations is shown as preview first; rerun individually with --execute after review.

```bash
python deployment/aurora/admin.py init-policy --admin-profile "$ADMIN_PROFILE" --expected-admin-arn "$ADMIN_ARN" --config "$CFG"
python deployment/aurora/admin.py grant-init --admin-profile "$ADMIN_PROFILE" --expected-admin-arn "$ADMIN_ARN" --config "$CFG"
python deployment/aurora/admin.py initialize --admin-profile "$ADMIN_PROFILE" --expected-admin-arn "$ADMIN_ARN" --config "$CFG"
python deployment/aurora/admin.py verify-schema --admin-profile "$ADMIN_PROFILE" --expected-admin-arn "$ADMIN_ARN" --config "$CFG"
python deployment/aurora/admin.py revoke-init --admin-profile "$ADMIN_PROFILE" --expected-admin-arn "$ADMIN_ARN" --config "$CFG"
python deployment/aurora/admin.py remove-init --admin-profile "$ADMIN_PROFILE" --expected-admin-arn "$ADMIN_ARN" --config "$CFG"
```

Review the current actual master ARN policy before grant-init; it is regenerated from current stack outputs at execution. Temporary access is GetSecretValue on that exact ARN plus Init SourceFunctionArn, not a master namespace grant. Init also reads the two actual app secrets already referenced by foundation. No secret values are printed or stored locally. Load/Query never receive master access.

Initialization uses the existing DDL: database tcss562_sync, payments_raw, 75 string fields, generated row_id, run_id index; two SSL-required app users, Load SELECT/INSERT and Query SELECT. DDL can commit partially; failures stop without retry. Preserve source duplicates/run isolation and the existing query rules. verify-schema uses app credentials for SQL/TLS/schema checks, not master credentials; it is not full cloud TLQ validation.

Even if initialization fails, explicitly review/revoke the temporary master grant before pausing; diagnose partial DDL without rerunning automatically. Successful verification evidence under test-output belongs to the reviewed cluster; remove/archive stale evidence after human review before a fresh deployment. remove-init checks that the named temporary grant is absent, but does not prove no other policy grants master access; administrator reviews actual effective permissions.

6. After successful verification and administrator revocation/removal, developer previews then executes expose-urls. It requires local success evidence; it does not independently prove administrator revocation. Administrator confirms that separately.

```bash
python deployment/aurora/deploy.py expose-urls --config "$CFG"
```

## Later application updates

Rebuild/test/package first, then preview:

```bash
python deployment/aurora/deploy.py update-functions --config "$CFG"
# Run only after reviewing the package and configuration changes.
python deployment/aurora/deploy.py update-functions --config "$CFG" --execute
```

Only Load/Query are updated. The script checks each expected runtime role and successful update state, uses RevisionId for both code/config changes, waits between them, and sets reviewed concurrency. It restores the reviewed handler/runtime/role/memory/timeout/VPC/environment configuration; extra console-added environment variables are replaced. It does not alter URL authentication or update Init/Transform.

Updates are sequential, not atomic across code/config/functions. A failure can leave a partial update: stop and report it; no automatic retry or rollback. Reserved concurrency must fit the account quota; no changes to other functions or quota increases.

## Cleanup order and retained resources

All deletion requires separate approval. Each action is a local preview without --execute.

1. Stop clients/in-flight Load, preserve metrics, and decide final snapshot/log retention. Administrator revokes InitMasterSecret and removes Init if present. Do not rerun remove-init if already removed; review actual state.
2. Developer previews then executes cleanup-functions; it removes only Load/Query. Keep logs until evidence review. Administrator waits for Lambda-managed ENIs to release with runtime roles still present; no direct ENI deletion is added.
3. Administrator previews then executes cleanup-infra. It disables deletion protection on the exact cluster and deletes the infrastructure stack, waiting for completion. Final snapshot is retained; project endpoint/subnet group/SGs are removed. Check partial failures/physical IDs. A generated snapshot name outside the reviewed pattern must stop for exact review, not policy widening.
4. After ENIs and temporary grants are gone, administrator previews then executes cleanup-foundation. Application Secrets deliberately survive it. Do not remove roles while Lambda still needs them for ENI cleanup.

```bash
python deployment/aurora/deploy.py cleanup-functions --config "$CFG"
python deployment/aurora/admin.py cleanup-infra --admin-profile "$ADMIN_PROFILE" --expected-admin-arn "$ADMIN_ARN" --config "$CFG"
python deployment/aurora/admin.py cleanup-foundation --admin-profile "$ADMIN_PROFILE" --expected-admin-arn "$ADMIN_ARN" --config "$CFG"
```

5. Administrator independently inventories retained Load/Query Secrets and RDS-managed secret lifecycle/orphans, final/manual snapshots, retained automated backups, endpoint/ENIs, and all three log groups. Schedule app Secret deletion with a recovery window using exact reviewed ARNs; never force-delete. Snapshot deletion is not granted by these drafts and needs separate administrator authorization. No automatic deletion of residuals is added. Developer cleanup policy permits exact Load/Query log deletion; admin-init policy permits exact Init log deletion, but scripts retain logs.
6. Administrator reviews removal of temporary deployment grants. Preserve existing VPC/subnets/default SG, west-region Transform, teammate resources, and AWS-managed keys. Stack deletion is not proof that all billable residuals are gone.

## Cost and validation limits

No new resource type is introduced by the identity split. Aurora, storage/I/O/backups, three Secrets/API requests, interface endpoint AZ-hours/data, Lambda/logs and transfer remain the same cost sources. IAM responsibility changes do not create additional ongoing infrastructure charges. Old numeric estimates are historical, not refreshed quotes; partial failed stacks and retained resources can continue billing.

Offline tests intercept every AWS subprocess. They cover separate entry points, exact non-root identity/account/profile, no-call previews, execute gates, project-only update/PassRole scope, no developer Secret/Init/infrastructure writes, exact Init grant, update ordering/failure stop, and existing template constraints. They are not live IAM/SCP, Aurora, TLS/network, or end-to-end validation.
