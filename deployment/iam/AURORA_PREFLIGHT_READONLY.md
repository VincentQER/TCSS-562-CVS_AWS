# Aurora Preflight Read-Only Permissions

The user reported administrator application; all five Describe calls succeeded as tlq-dev on 2026-11-09. The live policy body was not enumerated, so exact equality is not claimed. No database exists; networking is not fully verified. See [Aurora](../AURORA_DEPLOYMENT.md).
Account: 803964124311; user: tlq-dev; resource region: us-east-2.
File: `tlq-dev-aurora-preflight-readonly.json`; inline name: `tlq-aurora-preflight-readonly-ohio`.

## Scope

- `rds:DescribeDBEngineVersions`: engine versions.
- `rds:DescribeOrderableDBInstanceOptions`: orderable engine/class combinations.
- `ec2:DescribeVpcs`, `ec2:DescribeSubnets`, `ec2:DescribeSecurityGroups`: network and rules inventory.
- All require `aws:RequestedRegion = us-east-2`.
- These five inventory actions do not support resource ARN authorization, so use `Resource: "*"`. This exposes corresponding region-wide inventory, not only project metadata.
- Engine/class CLI filters are not IAM boundaries restricting the two RDS inventory actions to Aurora MySQL/db.t4g.large.
- No create/modify/delete, SQL connection, password access, PassRole, or IAM enumeration.
- This is an additional Allow, not a permissions boundary or removal of existing grants. Explicit Deny/SCP/boundaries still apply.
- Do not change us-west-2 localhost browser-login permission; login and resource regions can differ.

## Administrator application record (do not repeat automatically)

1. Use an existing authorized non-root administrator Console session in account 803964124311; no new access keys.
2. IAM → Users → tlq-dev → Permissions. Check same-name inline policy; compare existing content and stop on differences, never overwrite.
3. If absent, Add permissions → Create inline policy → JSON, paste the complete file.
4. Confirm only five Describe actions, two Ohio conditions, and `Resource: "*"`. Do not add Console browsing permissions merely to satisfy Console UI prompts.
5. After user approval, save under the stated name only on tlq-dev, preserving existing policies.
6. Developer runs the read-only commands below. Report AccessDenied actions, never expand permissions automatically.

## Developer verification after application

Proceed only if STS ARN is `arn:aws:iam::803964124311:user/tlq-dev`.

```bash
aws sts get-caller-identity --profile tcss562-dev --region us-east-2 --query Arn --output text
```

```bash
aws rds describe-db-engine-versions --engine aurora-mysql --profile tcss562-dev --region us-east-2 --query 'DBEngineVersions[].{Version:EngineVersion,Status:Status}' --output json
aws rds describe-orderable-db-instance-options --engine aurora-mysql --db-instance-class db.t4g.large --profile tcss562-dev --region us-east-2 --query 'OrderableDBInstanceOptions[].{Version:EngineVersion,Class:DBInstanceClass,StorageType:StorageType,AZs:AvailabilityZones[].Name}' --output json
aws ec2 describe-vpcs --profile tcss562-dev --region us-east-2 --output json
aws ec2 describe-subnets --profile tcss562-dev --region us-east-2 --output json
aws ec2 describe-security-groups --profile tcss562-dev --region us-east-2 --output json
```

This inventory does not examine routes, ACLs, DNS attributes, or existing DB subnet groups; it does not prove full connectivity.

## References

Reviewed 2026-11-09.
- [RDS authorization](https://docs.aws.amazon.com/service-authorization/latest/reference/list_rds.html)
- [EC2 authorization](https://docs.aws.amazon.com/service-authorization/latest/reference/list_ec2.html)
- [EC2 region conditions](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/iam-policies-for-amazon-ec2.html)
