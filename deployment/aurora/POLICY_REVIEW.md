# Current Policy Review: Administrator-Owned Infrastructure

This review supersedes the earlier developer-owned infrastructure and Secret Project-tag compatibility draft. No policy has been applied and no AWS resources have been changed. See [the current operation order and cleanup inventory](README.md).

## Developer changes

- developer-infrastructure-policy.review.json now grants only DescribeStacks on tcss562-sync-foundation and tcss562-sync-infra in us-east-2. No RDS/network/Secrets/KMS actions.
- developer-functions-policy.review.json adds UpdateFunctionCode and UpdateFunctionConfiguration for exact Load/Query ARNs, alongside first creation, inspection, concurrency, logs, IAM-only URLs and signed invocation. PassRole targets only the two corresponding execution roles and Lambda service.
- All Init function, Init PassRole, and direct Init invocation permissions are removed from developer drafts.
- developer-cleanup-policy.review.json deletes only Load/Query functions/URLs and their logs; infrastructure cleanup is administrator-owned.
- Developers cannot modify IAM policies/trust or read/create/tag any Secret through these drafts. Function configuration permission can modify all supported configuration fields of these two functions, not just memory/timeout.

## Administrator review files

- administrator-bootstrap-policy.review.json: existing foundation stack/three roles/two app-secret patterns and conditional RDS service-linked role bootstrap.
- administrator-infrastructure-policy.review.json: former project-scoped infrastructure creation, now administrator-only; managed-secret CreateSecret/TagResource uses the account/region rds!cluster-* namespace with no Project request/resource-tag assumption. That namespace is broader than this project's eventual exact master ARN; do not grant it to the developer.
- administrator-init-policy.review.json: exact Init function/logs/PassRole and temporary inline-policy management on Init role, plus stack-output reads. IAM PutRolePolicy is not restricted to particular policy contents.
- administrator-cleanup-policy.review.json: exact cluster/writer/subnet-group/stack and tagged project SG/endpoint deletion; no Secret/snapshot delete expansion.

Unscopable inventory remains region-wide Resource=*. Scoped Describe operations use exact ARNs. Project tags are authorization labels, not ownership guarantees; resources elsewhere with the same Project value can enter those tag-scoped permissions. Review actual physical IDs. These additive Allow policies are not IAM boundaries and do not revoke other existing grants.

ModifyDBCluster is authorized for the exact project cluster and can modify other supported parameters. It is not a deletion-protection-only IAM permission. Existing administrator bootstrap Secret deletion scope covers the app-secret patterns; final snapshots/backups/orphan master secrets require separately reviewed administrator handling. No new automatic residual deletion is included.

Application runtime policies use CloudFormation Ref to resolve actual app Secret ARNs. Init's temporary master permission is generated only after creation, with the actual master ARN and Init SourceFunctionArn. Revoke it before deleting Init. Load/Query never receive master access.

[POLICY_CHANGES.diff](POLICY_CHANGES.diff) is an exact comparison of the prior review baseline with current developer drafts; it is not evidence of AWS policy application. Full current JSON files in this directory are authoritative for review.
