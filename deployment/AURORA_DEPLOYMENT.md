## Latest developer-profile read-only preflight

STS confirmed arn:aws:iam::803964124311:user/tlq-dev in account 803964124311, using explicit tcss562-dev/us-east-2; no fallback. Sandbox profile visibility was resolved by running the authorized checks outside the sandbox, without reading/outputting credentials.

Confirmed by AWS reads: selected VPC is available; selected subnets are available in us-east-2a/us-east-2b with 4090/4091 free IPs, respectively; Aurora MySQL 8.4.mysql_aurora.8.4.10 is available and orderable with db.t4g.large/Aurora Standard in both AZs. One existing security group was returned, with no project-named/tagged group. Subnets have MapPublicIpOnLaunch=true; this does not override the template's PubliclyAccessible=false for the database and is not proof of a working private path.

Preflight is BLOCKED, not passed. Denied read operations: cloudformation:DescribeStacks, cloudformation:ValidateTemplate, ec2:DescribeVpcAttribute, ec2:DescribeRouteTables, ec2:DescribeNetworkAcls, ec2:DescribeVpcEndpoints, iam:GetRole, lambda:GetAccountSettings, rds:DescribeDBClusters, rds:DescribeDBInstances. DNS/routes/ACLs/endpoints/quotas/roles/effective deployment permissions and existing infra stack/cluster/writer could not be verified. Foundation CREATE_COMPLETE and its two supplied app ARNs remain user-confirmed evidence; they were not independently retrieved. No IAM changes were made. Do not infer resource absence from AccessDenied or click Submit before remaining checks/approvals.

Local validation: Maven package succeeded, 65 Java tests passed without failures/errors/skips; 25 offline deployment tests passed; Python compilation/Bash syntax and cached official CloudFormation specification checks passed. These are not real Aurora tests or AWS template/permission validation. The cached specification check covers known/required top-level properties and outputs only. Schema still has 75 LONGTEXT columns. Existing deployment ZIP does not contain the new JAR and must be freshly packaged/reviewed before future function deployment; it was not overwritten. Config keeps the two verified subnets and supplied Secret ARNs; NetworkReviewed, SchemaReviewed, EngineVersionConfirmed remain false. Compatibility does not confirm teammate engine alignment or shared schema approval.

Ignored reports: test-output/aurora-deploy/readonly-check-current.json, public-price-check-current.json and infra-parameters.review.json. No Secret value was requested. Infrastructure parameter draft has all six actual values but is not authorization to deploy.

Next approved creation, after missing reads and remaining human reviews: administrator Console, Ohio, Create stack/With new resources, upload deployment/aurora/infrastructure.template.json, name tcss562-sync-infra, enter six values from the reviewed local parameter draft, and tag Project=tcss562-sync. This creates one Aurora cluster/one db.t4g.large writer, one DB subnet group, three SGs/four SG rules, one two-AZ Secrets interface endpoint, and one RDS-managed master Secret as a service side effect. No reader/NAT/Proxy/Lambda/new VPC or foundation recreation. Review failure behavior explicitly; preserving successful resources rather than automatic rollback matches the prepared CLI and can leave billable partial resources. Stop at final review until separate creation authorization. Confirm no existing same-name infra resources first. Do not create or modify IAM through this step.

Ohio anonymous official bulk price lists were refreshed on 2026-11-09 (RDS publication 2026-10-29, VPC 2026-11-05, Secrets 2026-09-11). At 730 hours, 10 GB-month Standard storage and 1 million I/O: writer $106.58, storage $1.00, I/O $0.20, two-AZ endpoint $14.60, new master Secret $0.40 = $122.78 incremental monthly illustration. Existing two foundation app Secrets add $0.80, total $123.58 before API/data/CPU-surplus/extra backup/Lambda/log/transfer/tax charges. Rates: writer $0.146/hour; storage $0.10/GB-month; I/O $0.20/million; endpoint $0.01/AZ-hour plus first-tier $0.01/GB; Secrets $0.40/secret-month plus $0.05/10,000 API requests. No credits/free tiers are deducted. Not a guaranteed bill or spending cap. Existing Secrets already incur charges even while infra creation is blocked.

> Workflow update: administrator-owned initialization is now authoritative. Use [the current deployment runbook](aurora/README.md). Earlier developer infrastructure/Init permissions and Secret-tag prerequisites below are historical and must not be applied.

# Aurora MySQL Preflight and Minimal Deployment Plan

Read-only checks passed; no database exists and full networking is unverified. This is not deployment authorization.
Evidence date: 2026-11-09 (America/Los_Angeles); documentation reuses earlier results, not new AWS calls.
Latest exact-version check: STS arn:aws:iam::803964124311:user/tlq-dev, explicit tcss562-dev/us-east-2. 8.4.mysql_aurora.8.4.10 + db.t4g.large returned aurora and aurora-iopt1 across 2a/2b/2c.
Use Aurora MySQL, not PostgreSQL. The selected version is in ignored aurora/config.local.json; choose Standard. Teammate version alignment is pending and EngineVersionConfirmed remains false. No resources/permissions changed.

## Identity/permissions

- Observed STS: `arn:aws:iam::803964124311:user/tlq-dev`.
- Every account request used `--profile tcss562-dev --region us-east-2`; browser login is us-west-2.
- User reported tlq-aurora-preflight-readonly-ohio application; its five Describe calls passed without AccessDenied.
- No IAM-body enumeration/create-permission test. Read success does not authorize deployment; no root or resource/IAM modification.

## Orderable db.t4g.large versions

Evidence: `rds describe-db-engine-versions --engine aurora-mysql` and `rds describe-orderable-db-instance-options --engine aurora-mysql --db-instance-class db.t4g.large`.
All listed versions were available with Standard (`aurora`) in us-east-2a/b/c. Ranges include both endpoints; do not infer unlisted versions.

| MySQL-compatible series | Full prefix | Version suffixes |
| --- | --- | --- |
| 5.7 | `5.7.mysql_aurora.` | `2.11.1–2.11.6`, `2.12.0–2.12.6` |
| 8.0 | `8.0.mysql_aurora.` | `3.04.0–3.04.4`, `3.04.6`, `3.08.0–3.08.2`, `3.09.0`, `3.10.0–3.10.6`, `3.11.1`, `3.12.0`, `3.13.0`, `3.14.0` |
| 8.4 | `8.4.mysql_aurora.` | `8.4.7`, `8.4.8`, `8.4.10` |

8.4.mysql_aurora.8.4.10 shares local MySQL 8.4.9's series and is now the user's selection. Teammate matching, application compatibility, and lifecycle still need validation; orderability alone does not establish them.

## Read-only network inventory

Only returned VPC: `vpc-064db30f86f55ef36`, default, `172.31.0.0/16`, available.

| AZ | Subnet | CIDR | Free IPs at inspection |
| --- | --- | --- | ---: |
| us-east-2a | `subnet-0e2f2a32aa80c0f5f` | `172.31.0.0/20` | 4090 |
| us-east-2b | `subnet-0bc4a5d74fc15d7c9` | `172.31.16.0/20` | 4091 |
| us-east-2c | `subnet-044ed71eff5575d0b` | `172.31.32.0/20` | 4090 |

All available, MapPublicIpOnLaunch=true; this does not prove routes or public database access.
Only returned SG: sg-09dc937b2f0a6868f, default in this VPC. Inbound TCP 22/ICMP from one /32, no TCP 3306; outbound all IPv4. Do not modify/reuse it for this project.
Routes, ACLs, DNS attributes, existing DB subnet groups, TLS, secret access paths, and Lambda→database connectivity remain unchecked. Current five-action permissions do not cover those extra checks; no automatic expansion.

## Minimal unexecuted plan

- Confirmed Aurora MySQL/db.t4g.large/us-east-2, independent clusters.
- One provisioned cluster, single writer, no reader, Standard (`aurora`), encrypted.
- Reuse the VPC with at least two reviewed AZ subnets. No reader does not remove subnet-group multi-AZ requirements.
- PubliclyAccessible=false. Automatic subnet public-IP settings do not change this requirement. Additional private subnet construction would need separate review/approval.
- New project DB SG accepts TCP 3306 only from the project Lambda SG. Init shares that group. Never change default SG.
- Load/Query in the same Ohio VPC use writer endpoint for load-then-query consistency. Existing west-region Transform migration is undecided.
- Separate admin/application accounts; table-level SELECT/INSERT only as needed, secure credentials, TLS verification, no secrets in code/logs.
- No assumed Proxy/NAT/reader/S3. Explicitly agree on credential access and initialization/maintenance paths.
- A single writer has no reader promotion target; multi-AZ storage is not reader failover capacity.

## Cost baseline

2026-11-09 [Ohio price list](https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/AmazonRDS/current/us-east-2/index.json), publicationDate 2026-10-29T07:06:35Z, USD on-demand:

| Item | Rate | Monthly example |
| --- | --- | --- |
| One db.t4g.large writer | $0.146/hour | 730 hours: $106.58 |
| Standard storage | $0.10/GB-month | Average 10 GB: $1.00 |
| Read/write I/O | $0.20/million | 1 million: $0.20 |
| Example subtotal | Assumed usage above | $107.78/month |

Assumptions, not measured usage or a complete bill. Excludes surplus CPU credits, extra backups, network, logs, credentials service, taxes, and possible Extended Support. T4g Unlimited surplus credits cost $0.09/vCPU-hour, see [pricing](https://aws.amazon.com/rds/aurora/pricing/). Recheck before deployment; record credit state during comparisons.

## Pending agreement and order

1. Match exact engine versions; independent clusters are confirmed. Keep comparison conditions aligned.
2. Confirm names, DDL, character set/collation, amount/null/precision, and shared queries.
3. Authorized route/DNS/ACL/credential-path checks, subnet/writer AZ, safe SQL initialization.
4. Backup/maintenance/upgrades/deletion protection/final snapshot/budget/retention/cleanup.
5. Credentials/rotation/TLS, Lambda connections/timeouts/memory, AWS_IAM, roles, west-region Transform.
6. Review separate deploy permissions; read-only grants cannot create resources. Only after authorization create and validate Aurora/cloud handlers/full pipeline.

See [review plan](AURORA_REVIEW_PLAN.md), [executable files](aurora/README.md), and latest [policy/cleanup review](aurora/POLICY_REVIEW.md). Prepared files are not deployed or cloud-validated.
