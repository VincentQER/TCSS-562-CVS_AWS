# RDS network selection: saved evidence and pending live acceptance

## Live acceptance supersedes prior uncertainty

2026-11-26 22:40 UTC: exact identity verified; new RDS available and dedicated SG sg-0b5a087c23914d72e exists. Prepare/Load/Query SG confirmed as sg-0eb53de41b6e5211c; new DB ingress and application egress TCP3306 are saved. See ../../test-output/rds-readonly-acceptance-20261126T224000Z and latest HANDOFF for full results. Prior blocked historical review below is preserved. No mutation or connection test occurred.

2026-11-26. READ ONLY / LOCAL REVIEW. STS with explicit tcss562-dev/us-east-2 failed locally because that profile is absent. No AWS identity was verified, no metadata query proceeded and no fallback was used. Browser access was previously stopped by the tool; it was not bypassed. Do not describe the following as a current live inventory.

## Exact recorded resources

- VPC: vpc-064db30f86f55ef36.
- Reuse candidate DB subnet group: tcss562-sync-db-subnets. Saved 2026-11-13 writer metadata reports Complete, same VPC, Active subnet-0e2f2a32aa80c0f5f in us-east-2a and subnet-0bc4a5d74fc15d7c9 in us-east-2b. Recheck current membership/status, free addresses and routes/NACL/DNS before selecting; Single-AZ does not mean a one-subnet DB subnet group.
- Lambda application SG: sg-0eb53de41b6e5211c, recorded GroupName tcss562-sync-infra-AppGroup-KyPkDCYdgM2I. The 2026-11-26 saved Load/Query preflight VpcConfig independently confirms this SG, same VPC and the two subnets. No current Prepare VpcConfig evidence was located; inspect Prepare's actual SG before finalizing sources. Transform has no database connectivity requirement.
- Old Aurora DB SG: sg-007c10a6d2277db10, recorded GroupName tcss562-sync-infra-DatabaseGroup-DCPU00yfoloS. Preserve it; do not use it as the new dedicated RDS SG or modify its ingress.
- New dedicated RDS SG proposed GroupName: tcss562-sync-rds-mysql-db-sg. Proposed description: Dedicated private RDS MySQL access from project Lambda functions. New group existence, uniqueness and GroupId are UNVERIFIED; no ID can be supplied before separate live lookup/authorized creation. Same VPC required. This is a proposed name, not an observed resource.

## Exact proposed rule relationship (NOT APPLIED)

1. New RDS SG inbound: TCP 3306-3306, source SG sg-0eb53de41b6e5211c, no IPv4/IPv6 CIDR ingress. Add another exact source only if actual Prepare uses another approved SG and that path is reviewed; do not assume its identity or change Lambda attachment to make the plan fit.
2. Application SG outbound: TCP 3306-3306, destination NEW RDS SG GroupId after it exists. Historical security-groups.json permits 3306 only to OLD DB SG, so the new inbound rule alone is insufficient. Preserve old DB egress for rollback and existing HTTPS 443 to Secrets endpoint SG sg-0df3cb0fc0f749ab3. Inspect current egress before deciding whether this addition is missing. No existing rule is changed here.
3. New RDS SG does not need an outbound rule for established inbound MySQL response traffic because SGs are stateful. No application-initiated DB outbound path is proposed. Review the eventual default egress explicitly; no unrestricted outbound is required by this connection flow and no removal is performed here. This statement does not replace route/NACL checks or prescribe copying the old SG's placeholder egress.
4. New DB instance should attach the dedicated new DB SG only, not default/application/old Aurora groups. Public access No. SG rules do not make a subnet private; inspect actual route tables and NACLs, including return-path ephemeral ports, separately. No connectivity test is run.

## Console read-only acceptance

Administrator account 803964124311, Ohio. RDS > Subnet groups > tcss562-sync-db-subnets: confirm VPC, status, both subnet IDs/AZs. Lambda > each Prepare/Load/Query > Configuration > VPC: record actual SG IDs and subnet/VPC metadata, not environment or Secret values. EC2 > Security Groups: inspect the recorded application SG and any proposed-name match, group IDs/VPC and inbound/outbound rules. Do not click Create security group, Edit rules, Save or final Create database. If drift exists, stop and report rather than changing resources.

Sources: test-output/ohio-v2-readonly-20261113/aurora/writer.json; network/security-groups.json; test-output/timing-cloud-1k-20261126T185732Z-a0bddb16/{load,query}-preflight.json. Historical evidence remains unchanged. No AWS writes, resource creation, IAM change, Lambda deployment/Prepare or data test occurred.
