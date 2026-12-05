# Ohio Preflight Read-Only Supplement (Review Only)

Prepared from the 10 unique operations actually denied during the latest tcss562-dev/us-east-2 preflight. No policy is applied, no account API is called in this preparation, no paid resource is created, and no build or test is repeated.

Policy file: [tlq-dev-aurora-preflight-supplement-readonly.json](tlq-dev-aurora-preflight-supplement-readonly.json).
Proposed customer-managed policy name: tlq-aurora-preflight-supplement-ohio. Attach only to tlq-dev after administrator review and explicit approval. Preserve the existing five-action preflight policy and browser-login policy. This supplement contains exactly the 10 denied read actions, not infrastructure deployment authority.

## Scope

| Action | Resource scope |
| --- | --- |
| cloudformation:DescribeStacks | Only foundation/infra stack names in account 803964124311, Ohio; wildcard only for generated stack ID |
| rds:DescribeDBClusters | Exact tcss562-sync-aurora ARN |
| rds:DescribeDBInstances | Exact tcss562-sync-writer ARN |
| ec2:DescribeVpcAttribute | Exact vpc-064db30f86f55ef36 ARN |
| iam:GetRole | Exact Load/Query/Init execution-role ARNs, no role-policy enumeration |
| cloudformation:ValidateTemplate | Resource=* required: no resource-level authorization |
| ec2:DescribeRouteTables, DescribeNetworkAcls, DescribeVpcEndpoints | Resource=* required: these inventory actions do not support individual resource ARNs |
| lambda:GetAccountSettings | Resource=* required: regional account limits/usage, not a function resource |

All non-IAM statements require aws:RequestedRegion=us-east-2. IAM is global; GetRole is restricted by exact role ARNs, not an Ohio condition that would deny the global endpoint. CLI requests still explicitly specify Ohio. No IAM writes/trust changes/PassRole, Secret access, database queries, or create/modify/delete action is included.

The unscopable network reads expose Ohio-wide inventory; VPC CLI filters do not establish a permission boundary. ValidateTemplate can validate other submitted templates but cannot create resources. GetAccountSettings reads Ohio account usage/limits across functions. Stack/role metadata can include configuration/trust policy, but Secret values are not requested. These additive Allow statements do not revoke existing grants or override Deny/SCP/boundaries.

## Administrator Console steps (future approval only)

1. In the existing authorized administrator Console session, open IAM > Policies. Check for the proposed policy name. If it exists, compare and stop on differences; do not overwrite or create another copy automatically.
2. If absent and approval is given, Create policy > JSON. Paste the complete file, review the 10 read actions/six statements and exact resources, then name it tlq-aurora-preflight-supplement-ohio and create it.
3. IAM > Users > tlq-dev > Permissions > Add permissions > Attach policies directly. Select only that exact customer-managed policy and confirm the attachment after approval. Do not replace existing policies or touch other users. A separate managed policy avoids adding to the user's aggregate inline-policy size limit; if policy attachment quota is full, stop and report rather than detach another policy.
4. Report completion; the next agent step will first verify STS identity, then retry only the denied reads. No new deployment, build, or business test is implied by attaching a read policy. No changes are performed by this document.

## References

AWS official authorization tables reviewed 2026-11-09:
- [CloudFormation](https://docs.aws.amazon.com/service-authorization/latest/reference/list_cloudformation.html)
- [RDS](https://docs.aws.amazon.com/service-authorization/latest/reference/list_rds.html)
- [EC2](https://docs.aws.amazon.com/service-authorization/latest/reference/list_ec2.html)
- [Lambda](https://docs.aws.amazon.com/service-authorization/latest/reference/list_lambda.html)
- [RequestedRegion and global services](https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_condition-keys.html#condition-keys-requestedregion)
