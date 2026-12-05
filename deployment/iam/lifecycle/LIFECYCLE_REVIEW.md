# Complete Ohio Project Lifecycle Permission Review

Status: REVIEW ONLY. No AWS account request, policy application, resource creation, deployment-framework change, build, or test was performed. Account 803964124311, region us-east-2, project tcss562-sync. Preserve existing administrator-owned infrastructure and Init / developer-owned Load/Query responsibilities. Prior repeated AccessDenied is unresolved; this consolidation is not proof of effective IAM access.

## Canonical policy assignment

| Identity | Canonical review policy | Assignment |
| --- | --- | --- |
| tlq-dev | developer-read.review.json | One merged Ohio read policy replacing historical preflight fragments |
| tlq-dev | developer-functions.review.json | One Load/Query creation/update/invocation/log/cleanup policy replacing three developer lifecycle drafts |
| Existing approved administrator | administrator-infrastructure.review.json | Project resource creation and cleanup scope; not a developer grant and not a standalone administrator bootstrap identity |
| Existing approved administrator | administrator-init-secrets.review.json | Init lifecycle/Init PassRole/logs and exact app Secret scheduled deletion; no arbitrary IAM writes |
| tcss562-sync-load-exec | runtime-load.review.json | Existing runtime policy resolved to actual Load Secret ARN; no new role grant is applied |
| tcss562-sync-query-exec | runtime-query.review.json | Existing runtime policy resolved to actual Query Secret ARN; no master access |
| tcss562-sync-init-exec | runtime-init.review.json | Existing base runtime policy for both app Secrets; temporary master access is separate and exact-ARN only |

Keep tlq-local-login (us-west-2 browser CLI login) and tlq-transform-deploy (existing us-west-2 Transform). They are deliberately not merged into Ohio grants: global login endpoint/region and west-region workload remain unchanged. Do not duplicate those actions in Ohio files.

The full JSON for all seven files is included below, not just filenames. Files are review artifacts, not an installer or a new deployment framework. No policy uses AdministratorAccess, IAM Action=*, IAM policy/trust modification, or access-key creation. No developer PassRole to Init. Administrator PassRole is only Init; developer PassRole only Load/Query, each only to lambda.amazonaws.com. Shared read policy permits GetRole on exactly the three Ohio roles; IAM is global, so no incompatible Ohio condition on IAM.

## Consolidation with existing grants

We have local policy sources and user reports, not an enumerated snapshot of live attachments, groups, boundaries or SCPs. Administrator must inspect Console effective context; do not claim the previous policies were correctly attached or diagnose their denial cause from local JSON alone.

- Replace, rather than append forever: tlq-aurora-preflight-readonly-ohio and tlq-aurora-preflight-supplement-ohio are superseded by the merged developer read policy after exact comparison and successful approved verification.
- developer-infrastructure-policy.review.json, developer-functions-policy.review.json and developer-cleanup-policy.review.json are historical alternatives; do not attach them alongside these canonical two policies. If a corresponding live policy exists, administrator identifies its actual name before deciding removal.
- The four older administrator-*.review.json under deployment/aurora are reference history, not additional required attachments. Their foundation IAM/bootstrap and generated-master-Secret permissions are not silently given to developer. Current foundation is already CREATE_COMPLETE: never recreate it as permission setup.
- Retain browser login and existing Transform policies. Never alter another user/group/shared policy. Prefer new customer-managed policies with controlled names, then remove redundant attachments only from tlq-dev after verifying replacement. If a policy is shared, detaching this user is different from deleting or editing the shared policy.
- Additive Allow policies do not override explicit Deny, permissions boundaries, session policy or SCP. Existing other grants can widen effective permissions. This review does not remove them or promise a complete account-wide boundary.

## Resource and action boundaries

- Regional metadata inventory is allowed only in Ohio where resource scoping is unsupported. Filters remain required operationally but do not narrow IAM inventory access. Includes engine/class, VPC/subnet/SG/routes/ACLs/endpoints/ENIs/AZs, Lambda quota and template validation. No S3/data access or full IAM enumeration.
- Stack metadata: exact foundation/infra name ARN patterns (wildcard only stack ID). Cluster, writer and subnet group are exact ARNs. Snapshot inventory is limited to the source cluster and reserved tcss562-sync-* snapshot namespace. VPC DNS and GetSecurityGroupsForVpc use the exact existing VPC ARN.
- Load/Query writes and deletes use their two exact function ARNs. Create/config-update additionally requires the selected VPC and only the two reviewed subnets; the current script supplies that VPC configuration. SG ID is generated and is not hardcoded before creation. This condition does not restrict the request to the eventual AppGroup ID; existing template/script selects AppGroup, and administrator reviews actual IDs before execution.
- Function configuration authority can change supported handler/environment/memory/runtime/role/VPC-related fields, not just code. IAM PassRole still restricts assignable roles to the two project application roles. No layers/event triggers/S3/SES/new business feature permissions are added. TagResource is included because tagged CreateFunction needs it. AWS_IAM-only URL create/update/invoke; no AddPermission/public policy. Function deletion/URL deletion are explicit project cleanup rights.
- Logs use only exact Load/Query groups for developer and exact Init group for administrator, with correct log-stream ARNs for GetLogEvents. Group creation/tagging permissions include both supported bare and ARN:* forms for the same exact group names; log events use explicit log-stream ARNs. Retention and DeleteLogGroup are real destructive/lifecycle capabilities, requiring separate execution authorization.
- Administrator RDS writes target exact cluster/writer/subnet group. ModifyDBCluster is not restricted to toggling deletion protection; it can change other supported fields of that exact cluster. There is no automatic DB data deletion/retry path.
- New SG/endpoint creation uses exact VPC and two selected subnet references plus mandatory Project=tcss562-sync. Existing SG/endpoint mutation/delete uses that Project label. Generated SG/endpoint IDs require ARN suffix wildcards. Project tags are labels, not proof of creator/stack ownership; resources assigned the same tag by another authorized identity can enter these administrator scopes. Review physical IDs from the stack before deletion. Default/teammate resources must not share the project label or be removed.
- Snapshot creation/tag namespace is tcss562-sync-*; administrator snapshot deletion also requires the existing Project tag. This is new, explicit administrator-only cleanup authority for review, not an automatic addition to developer grants. Missing Project tag, unexpected generated name, retained automated backups or another residual needs exact resource review under existing administrator authority; do not widen patterns automatically. Prefix/tag matching is not complete ownership proof.
- Only the two real application Secret ARNs can be scheduled for deletion by the administrator review policy. Numeric conditions require explicit recovery window 7-30 days; ForceDeleteWithoutRecovery must be false or absent. No Secret value read for human/developer policies, no wildcard Secret namespace, no long-term key creation, no random new IAM permissions.

## One-time operations that remain with administrator Console

The administrator uses an already authorized Console identity. These review policies do not create an administrator, grant AdministratorAccess or claim that an arbitrary identity can perform bootstrap. Do not give administrator policies to tlq-dev.

| Stage | Exact targets / operations | Handling |
| --- | --- | --- |
| Policy reconciliation | Actual tlq-dev attachments/groups/boundaries and reviewed customer-managed policy names | Existing administrator authority; no IAM policy-management grant to tlq-dev |
| Foundation | Existing tcss562-sync-foundation, three execution roles and existing two app Secrets | Already created. Compare runtime policies/trust to current foundation template, never recreate or change trust merely to fix a denial |
| RDS service-linked role | AWSServiceRoleForRDS | Only if absent and needed, administrator uses iam:CreateServiceLinkedRole restricted operationally to rds.amazonaws.com; no arbitrary role-creation grant here |
| Infrastructure | tcss562-sync-infra, exact Aurora resources, selected VPC/subnets, tagged SG/endpoint | Administrator Console with existing template. No new framework or developer database/network write permission |
| Managed master password | ManageMasterUserPassword=true for this exact cluster, AWS-managed Secrets encryption key | Official supported RDS workflow through existing administrator authority, including its required Secrets CreateSecret/TagResource and KMS DescribeKey dependencies. Do not attach a broad rds!cluster-* creation grant to developer or pretend an unknown exact master ARN is available now. No tag-propagation research/assumption |
| Exact master binding | Actual post-creation MasterUserSecret.SecretArn and tcss562-sync-init-exec | Existing administrator Console authority adds GetSecretValue only for that actual ARN plus Init SourceFunctionArn; the existing init-policy operation can prepare it later. No human password retrieval. No new arbitrary PutRolePolicy or UpdateAssumeRolePolicy grant in this package |
| Initialization | Exact Init function, no URL, existing 75-column DDL/SSL app users | Administrator creates/tags/invokes once. Load SELECT/INSERT; Query SELECT; no source dedup, no automatic INSERT/DDL retry |
| Revoke/remove Init | Delete InitMasterSecret inline policy, remove exact Init function | Administrator Console. IAM DeleteRolePolicy on that named Init role under existing authority; verify no remaining master grant. Developer never gets Init invoke/code update/PassRole |
| Final removal | Exact final snapshot/retained backups/app Secrets/logs, foundation roles/stack and project grants | Administrator after separate cleanup approval and ownership review. Foundation role removal needs existing iam:DeleteRole/DeleteRolePolicy on the three project roles, and CloudFormation DeleteStack on the exact foundation stack. These IAM lifecycle writes remain Console-only existing authority, not developer grants |

Important scope limitation: the two administrator JSON files are project operation review scopes, not a self-sufficient fresh administrator role. The deliberately non-delegated IAM bootstrap/reconciliation and RDS-managed master Secret creation dependencies above remain with existing administrator authority. It would be false to claim the generated master Secret can already be exact-ARN-scoped before creation. The only deferred credential-read grant is the actual post-creation master ARN binding. Do not silently add generated-secret namespace writes to make a new administrator role self-sufficient.

## Runtime policies and standard VPC exception

Full runtime documents below are resolved copies of the current foundation template, not new deployed changes. Load reads only load-uAT5Wu; Query only query-j7vk3K; Init base reads both. Application code uses the SDK default credential chain and secret caching; no credential strings are placed in policy/event/log files. Lambda deployment authority inherently lets a deployer run code with that application's execution role: lack of direct GetSecretValue in tlq-dev policy is not a claim that deployed application code cannot access its own credentials. It still cannot read the master secret through these roles.

The existing standard Lambda VPC ENI execution-role statements use Resource=* for service-managed ENI lifecycle. This is a runtime service exception, not a developer EC2 write grant and not proof that every execution-role write is exact-ARN scoped. The SourceFunctionArn Deny blocks the function code from directly using these ENI actions; Lambda service management remains allowed. Trust is lambda.amazonaws.com, and human PassRole targets only the specified project roles. No existing runtime role is automatically changed by this review. Review whether this documented AWS standard pattern is acceptable; do not claim it is a strict project-ENI ARN boundary or silently invent post-creation IDs/untested condition keys. Wait for ENI release before removing roles.

The current endpoint policy does not independently grant credential reads; runtime IAM must also allow the actual Secret ARN. Its existing master namespace filter is not a permission granted to Load/Query. Temporary master IAM permission must be exact-ARN and revoked after initialization. Default AWS-managed Secret key is retained; no new customer key/KMS grant/decrypt design.

## Administrator Console application steps (not executed)

1. Review this whole document and JSONs; record the actual current tlq-dev user/group attachments, inline policies, managed policy versions and any boundary/SCP. Do not contact credentials pages or create keys. Stop on unexplained Deny rather than declaring a new Allow will fix it.
2. IAM > Policies: create customer-managed policies tlq-ohio-project-read and tlq-ohio-project-functions from the two developer JSONs, after checking same-name policies. If a same-name policy is shared or differs, stop for exact comparison; do not overwrite. Check attachment quota before proceeding, without removing unrelated permissions.
3. IAM > Users > tlq-dev > Permissions > Add permissions > Attach policies directly: attach exactly these two after approval. Preserve tlq-local-login and west-region Transform policy. No administrator/managed-Secret/master/Init execution policy is attached to developer.
4. After separately approved read-only verification confirms the replacement permissions and correct tlq-dev identity, detach redundant older Ohio preflight/developer fragments from this user only. Handle old inline fragments separately through administrator Console. Do not delete a shared policy or touch another user. This order intentionally permits brief overlap to avoid a gap; steady-state has no duplicated Ohio fragments.
5. Existing administrator can use its own authority directly; it does not need to attach project administrator policies to itself if already authorized. If a scoped administrator identity is separately used, review administrator-infrastructure, administrator-init-secrets and common read policy together, plus the explicitly non-delegated Console tasks above. Do not pretend these grant IAM policy administration.
6. Runtime policy reconciliation, actual master grant and revocation occur only on the stated execution roles through administrator Console with separate resource authorization. No copy/paste placeholder ARN is applied. Only later authorize infrastructure creation/initialization or destructive cleanup; policy review/application is not that authorization.

## Complete cleanup ownership and sequence

1. Stop client runs/in-flight Load, preserve evidence, decide final snapshot/log retention. Administrator revokes any master grant and removes Init; developer deletes only Load/Query after approval.
2. Wait for Lambda-managed ENIs while execution roles still exist. Do not grant developer DeleteNetworkInterface or remove another function's ENI.
3. Administrator disables exact cluster deletion protection, removes the exact writer/cluster/infra stack. Review actual final snapshot ID/tags, project subnet group/SG/endpoint deletions and any partial failures. Preserve shared VPC/subnets/default SG and teammate resources.
4. Administrator handles retained application Secrets using exact ARNs and explicit recovery windows; verifies managed-master-secret deletion/orphan state, final/manual snapshots and retained automated backups. Snapshot DeleteDBClusterSnapshot is allowed only on project-prefix+Project-tag resources in the administrator file, never all snapshots. Backup residuals not covered by that grant remain exact administrator Console review, not a reason to auto-expand developer rights.
5. Delete the three project log groups only after evidence retention approval; retention expiry does not delete a group. Remove foundation roles/stack only after temporary inline policies and ENIs are gone, then retire project grants through administrator Console. Do not recreate foundation, delete the west Transform or modify its grants automatically.
6. Track actual resource end times and retained GB/days: [short course plan](../../aurora/SHORT_COURSE_EXPERIMENT.md). Concentrated preparation/deployment/testing/cleanup remains the plan; do not quote a full month as the inevitable course bill.

## Validation limits

Only local policy construction/deduplication/serialization and public official documentation review were performed. No repeated build/tests, IAM simulation, account enumeration, policy application, runtime updates, resource creation or cleanup. The latest live retry still denied all targeted operations; it has not been relabeled passed. New review files do not repair that automatically.

## Sources

- [Lambda VPC permissions and SourceFunctionArn ENI Deny](https://docs.aws.amazon.com/lambda/latest/dg/configuration-vpc.html)
- [Lambda actions and tagged CreateFunction dependencies](https://docs.aws.amazon.com/service-authorization/latest/reference/list_lambda.html)
- [EC2 GetSecurityGroupsForVpc and resource scoping](https://docs.aws.amazon.com/service-authorization/latest/reference/list_ec2.html)
- [Logs ARN/action types](https://docs.aws.amazon.com/service-authorization/latest/reference/list_logs.html)
- [Secret recovery-window authorization keys](https://docs.aws.amazon.com/service-authorization/latest/reference/list_secretsmanager.html)
- [Customer-managed versus inline policies](https://docs.aws.amazon.com/IAM/latest/UserGuide/access_policies-choosing-managed-or-inline.html)

## Full policy documents

### developer-read.review.json

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "OhioInventoryAndTemplateValidation",
      "Effect": "Allow",
      "Action": [
        "rds:DescribeDBEngineVersions",
        "rds:DescribeOrderableDBInstanceOptions",
        "ec2:DescribeVpcs",
        "ec2:DescribeSubnets",
        "ec2:DescribeSecurityGroups",
        "ec2:DescribeRouteTables",
        "ec2:DescribeNetworkAcls",
        "ec2:DescribeVpcEndpoints",
        "ec2:DescribeNetworkInterfaces",
        "ec2:DescribeAvailabilityZones",
        "lambda:GetAccountSettings",
        "cloudformation:ValidateTemplate"
      ],
      "Resource": "*",
      "Condition": {
        "StringEquals": {
          "aws:RequestedRegion": "us-east-2"
        }
      }
    },
    {
      "Sid": "ProjectStacks",
      "Effect": "Allow",
      "Action": [
        "cloudformation:DescribeStacks",
        "cloudformation:DescribeStackEvents",
        "cloudformation:DescribeStackResources",
        "cloudformation:GetTemplate"
      ],
      "Resource": [
        "arn:aws:cloudformation:us-east-2:803964124311:stack/tcss562-sync-foundation/*",
        "arn:aws:cloudformation:us-east-2:803964124311:stack/tcss562-sync-infra/*"
      ],
      "Condition": {
        "StringEquals": {
          "aws:RequestedRegion": "us-east-2"
        }
      }
    },
    {
      "Sid": "SelectedVpc",
      "Effect": "Allow",
      "Action": [
        "ec2:DescribeVpcAttribute",
        "ec2:GetSecurityGroupsForVpc"
      ],
      "Resource": "arn:aws:ec2:us-east-2:803964124311:vpc/vpc-064db30f86f55ef36",
      "Condition": {
        "StringEquals": {
          "aws:RequestedRegion": "us-east-2"
        }
      }
    },
    {
      "Sid": "ProjectCluster",
      "Effect": "Allow",
      "Action": [
        "rds:DescribeDBClusters"
      ],
      "Resource": "arn:aws:rds:us-east-2:803964124311:cluster:tcss562-sync-aurora",
      "Condition": {
        "StringEquals": {
          "aws:RequestedRegion": "us-east-2"
        }
      }
    },
    {
      "Sid": "ProjectWriter",
      "Effect": "Allow",
      "Action": [
        "rds:DescribeDBInstances"
      ],
      "Resource": "arn:aws:rds:us-east-2:803964124311:db:tcss562-sync-writer",
      "Condition": {
        "StringEquals": {
          "aws:RequestedRegion": "us-east-2"
        }
      }
    },
    {
      "Sid": "ProjectSubnetGroup",
      "Effect": "Allow",
      "Action": [
        "rds:DescribeDBSubnetGroups"
      ],
      "Resource": "arn:aws:rds:us-east-2:803964124311:subgrp:tcss562-sync-db-subnets",
      "Condition": {
        "StringEquals": {
          "aws:RequestedRegion": "us-east-2"
        }
      }
    },
    {
      "Sid": "ProjectSnapshotInventory",
      "Effect": "Allow",
      "Action": [
        "rds:DescribeDBClusterSnapshots"
      ],
      "Resource": [
        "arn:aws:rds:us-east-2:803964124311:cluster:tcss562-sync-aurora",
        "arn:aws:rds:us-east-2:803964124311:cluster-snapshot:tcss562-sync-*"
      ],
      "Condition": {
        "StringEquals": {
          "aws:RequestedRegion": "us-east-2"
        }
      }
    },
    {
      "Sid": "ProjectExecutionRoleMetadata",
      "Effect": "Allow",
      "Action": [
        "iam:GetRole"
      ],
      "Resource": [
        "arn:aws:iam::803964124311:role/tcss562-sync-load-exec",
        "arn:aws:iam::803964124311:role/tcss562-sync-query-exec",
        "arn:aws:iam::803964124311:role/tcss562-sync-init-exec"
      ]
    },
    {
      "Sid": "ApplicationSecretMetadataOnly",
      "Effect": "Allow",
      "Action": [
        "secretsmanager:DescribeSecret"
      ],
      "Resource": [
        "arn:aws:secretsmanager:us-east-2:803964124311:secret:tcss562-sync/load-uAT5Wu",
        "arn:aws:secretsmanager:us-east-2:803964124311:secret:tcss562-sync/query-j7vk3K"
      ],
      "Condition": {
        "StringEquals": {
          "aws:RequestedRegion": "us-east-2"
        }
      }
    }
  ]
}
```

### developer-functions.review.json

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "ApplicationVpcConfiguration",
      "Effect": "Allow",
      "Action": [
        "lambda:CreateFunction",
        "lambda:UpdateFunctionConfiguration"
      ],
      "Resource": [
        "arn:aws:lambda:us-east-2:803964124311:function:tcss562-sync-load",
        "arn:aws:lambda:us-east-2:803964124311:function:tcss562-sync-query"
      ],
      "Condition": {
        "StringEquals": {
          "aws:RequestedRegion": "us-east-2",
          "lambda:VpcIds": "vpc-064db30f86f55ef36"
        },
        "ForAllValues:StringEquals": {
          "lambda:SubnetIds": [
            "subnet-0e2f2a32aa80c0f5f",
            "subnet-0bc4a5d74fc15d7c9"
          ]
        },
        "Null": {
          "lambda:SubnetIds": "false"
        }
      }
    },
    {
      "Sid": "ApplicationFunctions",
      "Effect": "Allow",
      "Action": [
        "lambda:UpdateFunctionCode",
        "lambda:GetFunction",
        "lambda:GetFunctionConfiguration",
        "lambda:PutFunctionConcurrency",
        "lambda:DeleteFunction",
        "lambda:GetFunctionUrlConfig",
        "lambda:DeleteFunctionUrlConfig",
        "lambda:TagResource"
      ],
      "Resource": [
        "arn:aws:lambda:us-east-2:803964124311:function:tcss562-sync-load",
        "arn:aws:lambda:us-east-2:803964124311:function:tcss562-sync-query"
      ],
      "Condition": {
        "StringEquals": {
          "aws:RequestedRegion": "us-east-2"
        }
      }
    },
    {
      "Sid": "IamUrlsOnly",
      "Effect": "Allow",
      "Action": [
        "lambda:CreateFunctionUrlConfig",
        "lambda:UpdateFunctionUrlConfig",
        "lambda:InvokeFunctionUrl"
      ],
      "Resource": [
        "arn:aws:lambda:us-east-2:803964124311:function:tcss562-sync-load",
        "arn:aws:lambda:us-east-2:803964124311:function:tcss562-sync-query"
      ],
      "Condition": {
        "StringEquals": {
          "lambda:FunctionUrlAuthType": "AWS_IAM",
          "aws:RequestedRegion": "us-east-2"
        }
      }
    },
    {
      "Sid": "InvokeApplicationsOnlyViaUrl",
      "Effect": "Allow",
      "Action": [
        "lambda:InvokeFunction"
      ],
      "Resource": [
        "arn:aws:lambda:us-east-2:803964124311:function:tcss562-sync-load",
        "arn:aws:lambda:us-east-2:803964124311:function:tcss562-sync-query"
      ],
      "Condition": {
        "Bool": {
          "lambda:InvokedViaFunctionUrl": "true"
        },
        "StringEquals": {
          "aws:RequestedRegion": "us-east-2"
        }
      }
    },
    {
      "Sid": "PassOnlyApplicationRoles",
      "Effect": "Allow",
      "Action": [
        "iam:PassRole"
      ],
      "Resource": [
        "arn:aws:iam::803964124311:role/tcss562-sync-load-exec",
        "arn:aws:iam::803964124311:role/tcss562-sync-query-exec"
      ],
      "Condition": {
        "StringEquals": {
          "iam:PassedToService": "lambda.amazonaws.com"
        }
      }
    },
    {
      "Sid": "ApplicationLogGroups",
      "Effect": "Allow",
      "Action": [
        "logs:CreateLogGroup",
        "logs:PutRetentionPolicy",
        "logs:DeleteLogGroup",
        "logs:DescribeLogStreams",
        "logs:FilterLogEvents"
      ],
      "Resource": [
        "arn:aws:logs:us-east-2:803964124311:log-group:/aws/lambda/tcss562-sync-load:*",
        "arn:aws:logs:us-east-2:803964124311:log-group:/aws/lambda/tcss562-sync-query:*",
        "arn:aws:logs:us-east-2:803964124311:log-group:/aws/lambda/tcss562-sync-load",
        "arn:aws:logs:us-east-2:803964124311:log-group:/aws/lambda/tcss562-sync-query"
      ],
      "Condition": {
        "StringEquals": {
          "aws:RequestedRegion": "us-east-2"
        }
      }
    },
    {
      "Sid": "ApplicationLogTags",
      "Effect": "Allow",
      "Action": [
        "logs:TagResource",
        "logs:TagLogGroup"
      ],
      "Resource": [
        "arn:aws:logs:us-east-2:803964124311:log-group:/aws/lambda/tcss562-sync-load",
        "arn:aws:logs:us-east-2:803964124311:log-group:/aws/lambda/tcss562-sync-query",
        "arn:aws:logs:us-east-2:803964124311:log-group:/aws/lambda/tcss562-sync-load:*",
        "arn:aws:logs:us-east-2:803964124311:log-group:/aws/lambda/tcss562-sync-query:*"
      ],
      "Condition": {
        "StringEquals": {
          "aws:RequestedRegion": "us-east-2"
        }
      }
    },
    {
      "Sid": "ApplicationLogEvents",
      "Effect": "Allow",
      "Action": [
        "logs:GetLogEvents"
      ],
      "Resource": [
        "arn:aws:logs:us-east-2:803964124311:log-group:/aws/lambda/tcss562-sync-load:log-stream:*",
        "arn:aws:logs:us-east-2:803964124311:log-group:/aws/lambda/tcss562-sync-query:log-stream:*"
      ],
      "Condition": {
        "StringEquals": {
          "aws:RequestedRegion": "us-east-2"
        }
      }
    }
  ]
}
```

### administrator-infrastructure.review.json

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "cloudformation:CreateStack",
        "cloudformation:DeleteStack",
        "cloudformation:TagResource"
      ],
      "Resource": [
        "arn:aws:cloudformation:us-east-2:803964124311:stack/tcss562-sync-infra/*"
      ],
      "Condition": {
        "StringEquals": {
          "aws:RequestedRegion": "us-east-2"
        }
      },
      "Sid": "ProjectInfrastructure1"
    },
    {
      "Effect": "Allow",
      "Action": [
        "rds:CreateDBCluster",
        "rds:CreateDBInstance",
        "rds:CreateDBSubnetGroup",
        "rds:AddTagsToResource"
      ],
      "Resource": [
        "arn:aws:rds:us-east-2:803964124311:cluster:tcss562-sync-aurora",
        "arn:aws:rds:us-east-2:803964124311:db:tcss562-sync-writer",
        "arn:aws:rds:us-east-2:803964124311:subgrp:tcss562-sync-db-subnets"
      ],
      "Condition": {
        "StringEquals": {
          "aws:RequestedRegion": "us-east-2"
        }
      },
      "Sid": "ProjectInfrastructure2"
    },
    {
      "Effect": "Allow",
      "Action": [
        "ec2:CreateSecurityGroup"
      ],
      "Resource": "arn:aws:ec2:us-east-2:803964124311:security-group/*",
      "Condition": {
        "StringEquals": {
          "aws:RequestedRegion": "us-east-2",
          "aws:RequestTag/Project": "tcss562-sync"
        }
      },
      "Sid": "ProjectInfrastructure3"
    },
    {
      "Effect": "Allow",
      "Action": [
        "ec2:CreateSecurityGroup"
      ],
      "Resource": "arn:aws:ec2:us-east-2:803964124311:vpc/vpc-064db30f86f55ef36",
      "Condition": {
        "StringEquals": {
          "aws:RequestedRegion": "us-east-2"
        }
      },
      "Sid": "ProjectInfrastructure4"
    },
    {
      "Effect": "Allow",
      "Action": [
        "ec2:CreateVpcEndpoint"
      ],
      "Resource": "arn:aws:ec2:us-east-2:803964124311:vpc-endpoint/*",
      "Condition": {
        "StringEquals": {
          "aws:RequestedRegion": "us-east-2",
          "aws:RequestTag/Project": "tcss562-sync"
        }
      },
      "Sid": "ProjectInfrastructure5"
    },
    {
      "Effect": "Allow",
      "Action": [
        "ec2:CreateVpcEndpoint"
      ],
      "Resource": [
        "arn:aws:ec2:us-east-2:803964124311:vpc/vpc-064db30f86f55ef36",
        "arn:aws:ec2:us-east-2:803964124311:subnet/subnet-0e2f2a32aa80c0f5f",
        "arn:aws:ec2:us-east-2:803964124311:subnet/subnet-0bc4a5d74fc15d7c9"
      ],
      "Condition": {
        "StringEquals": {
          "aws:RequestedRegion": "us-east-2"
        }
      },
      "Sid": "ProjectInfrastructure6"
    },
    {
      "Effect": "Allow",
      "Action": [
        "ec2:CreateVpcEndpoint",
        "ec2:AuthorizeSecurityGroupIngress",
        "ec2:AuthorizeSecurityGroupEgress",
        "ec2:RevokeSecurityGroupEgress",
        "ec2:DeleteSecurityGroup",
        "ec2:RevokeSecurityGroupIngress"
      ],
      "Resource": "arn:aws:ec2:us-east-2:803964124311:security-group/*",
      "Condition": {
        "StringEquals": {
          "aws:RequestedRegion": "us-east-2",
          "ec2:ResourceTag/Project": "tcss562-sync"
        }
      },
      "Sid": "ProjectInfrastructure7"
    },
    {
      "Effect": "Allow",
      "Action": [
        "ec2:CreateTags"
      ],
      "Resource": [
        "arn:aws:ec2:us-east-2:803964124311:security-group/*",
        "arn:aws:ec2:us-east-2:803964124311:vpc-endpoint/*"
      ],
      "Condition": {
        "StringEquals": {
          "aws:RequestedRegion": "us-east-2",
          "ec2:CreateAction": [
            "CreateSecurityGroup",
            "CreateVpcEndpoint"
          ],
          "aws:RequestTag/Project": "tcss562-sync"
        }
      },
      "Sid": "ProjectInfrastructure8"
    },
    {
      "Effect": "Allow",
      "Action": [
        "rds:ModifyDBCluster",
        "rds:DeleteDBCluster"
      ],
      "Resource": "arn:aws:rds:us-east-2:803964124311:cluster:tcss562-sync-aurora",
      "Condition": {
        "StringEquals": {
          "aws:RequestedRegion": "us-east-2"
        }
      },
      "Sid": "ProjectInfrastructure11"
    },
    {
      "Effect": "Allow",
      "Action": [
        "rds:DeleteDBInstance"
      ],
      "Resource": "arn:aws:rds:us-east-2:803964124311:db:tcss562-sync-writer",
      "Condition": {
        "StringEquals": {
          "aws:RequestedRegion": "us-east-2"
        }
      },
      "Sid": "ProjectInfrastructure12"
    },
    {
      "Effect": "Allow",
      "Action": [
        "rds:DeleteDBSubnetGroup"
      ],
      "Resource": "arn:aws:rds:us-east-2:803964124311:subgrp:tcss562-sync-db-subnets",
      "Condition": {
        "StringEquals": {
          "aws:RequestedRegion": "us-east-2"
        }
      },
      "Sid": "ProjectInfrastructure13"
    },
    {
      "Effect": "Allow",
      "Action": [
        "rds:CreateDBClusterSnapshot"
      ],
      "Resource": [
        "arn:aws:rds:us-east-2:803964124311:cluster:tcss562-sync-aurora",
        "arn:aws:rds:us-east-2:803964124311:cluster-snapshot:tcss562-sync-*"
      ],
      "Condition": {
        "StringEquals": {
          "aws:RequestedRegion": "us-east-2"
        }
      },
      "Sid": "ProjectInfrastructure14"
    },
    {
      "Effect": "Allow",
      "Action": [
        "rds:AddTagsToResource"
      ],
      "Resource": "arn:aws:rds:us-east-2:803964124311:cluster-snapshot:tcss562-sync-*",
      "Condition": {
        "StringEquals": {
          "aws:RequestedRegion": "us-east-2"
        }
      },
      "Sid": "ProjectInfrastructure16"
    },
    {
      "Effect": "Allow",
      "Action": [
        "ec2:DeleteVpcEndpoints"
      ],
      "Resource": "arn:aws:ec2:us-east-2:803964124311:vpc-endpoint/*",
      "Condition": {
        "StringEquals": {
          "aws:RequestedRegion": "us-east-2",
          "ec2:ResourceTag/Project": "tcss562-sync"
        }
      },
      "Sid": "ProjectInfrastructure18"
    },
    {
      "Sid": "RemoveReviewedProjectSnapshots",
      "Effect": "Allow",
      "Action": [
        "rds:DeleteDBClusterSnapshot"
      ],
      "Resource": "arn:aws:rds:us-east-2:803964124311:cluster-snapshot:tcss562-sync-*",
      "Condition": {
        "StringEquals": {
          "aws:ResourceTag/Project": "tcss562-sync",
          "aws:RequestedRegion": "us-east-2"
        }
      }
    }
  ]
}
```

### administrator-init-secrets.review.json

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "TemporaryInitLifecycle",
      "Effect": "Allow",
      "Action": [
        "lambda:CreateFunction",
        "lambda:GetFunction",
        "lambda:GetFunctionConfiguration",
        "lambda:PutFunctionConcurrency",
        "lambda:InvokeFunction",
        "lambda:DeleteFunction",
        "lambda:TagResource"
      ],
      "Resource": [
        "arn:aws:lambda:us-east-2:803964124311:function:tcss562-sync-init"
      ],
      "Condition": {
        "StringEquals": {
          "aws:RequestedRegion": "us-east-2"
        }
      }
    },
    {
      "Sid": "PassOnlyInitRole",
      "Effect": "Allow",
      "Action": [
        "iam:PassRole"
      ],
      "Resource": [
        "arn:aws:iam::803964124311:role/tcss562-sync-init-exec"
      ],
      "Condition": {
        "StringEquals": {
          "iam:PassedToService": "lambda.amazonaws.com"
        }
      }
    },
    {
      "Sid": "InitLogLifecycle",
      "Effect": "Allow",
      "Action": [
        "logs:CreateLogGroup",
        "logs:PutRetentionPolicy",
        "logs:DeleteLogGroup",
        "logs:DescribeLogStreams",
        "logs:FilterLogEvents"
      ],
      "Resource": [
        "arn:aws:logs:us-east-2:803964124311:log-group:/aws/lambda/tcss562-sync-init:*",
        "arn:aws:logs:us-east-2:803964124311:log-group:/aws/lambda/tcss562-sync-init"
      ],
      "Condition": {
        "StringEquals": {
          "aws:RequestedRegion": "us-east-2"
        }
      }
    },
    {
      "Sid": "InitLogTags",
      "Effect": "Allow",
      "Action": [
        "logs:TagResource",
        "logs:TagLogGroup"
      ],
      "Resource": [
        "arn:aws:logs:us-east-2:803964124311:log-group:/aws/lambda/tcss562-sync-init",
        "arn:aws:logs:us-east-2:803964124311:log-group:/aws/lambda/tcss562-sync-init:*"
      ],
      "Condition": {
        "StringEquals": {
          "aws:RequestedRegion": "us-east-2"
        }
      }
    },
    {
      "Sid": "InitLogEvents",
      "Effect": "Allow",
      "Action": [
        "logs:GetLogEvents"
      ],
      "Resource": [
        "arn:aws:logs:us-east-2:803964124311:log-group:/aws/lambda/tcss562-sync-init:log-stream:*"
      ],
      "Condition": {
        "StringEquals": {
          "aws:RequestedRegion": "us-east-2"
        }
      }
    },
    {
      "Sid": "ScheduleOnlyApplicationSecretDeletion",
      "Effect": "Allow",
      "Action": [
        "secretsmanager:DeleteSecret"
      ],
      "Resource": [
        "arn:aws:secretsmanager:us-east-2:803964124311:secret:tcss562-sync/load-uAT5Wu",
        "arn:aws:secretsmanager:us-east-2:803964124311:secret:tcss562-sync/query-j7vk3K"
      ],
      "Condition": {
        "BoolIfExists": {
          "secretsmanager:ForceDeleteWithoutRecovery": "false"
        },
        "NumericGreaterThanEquals": {
          "secretsmanager:RecoveryWindowInDays": "7"
        },
        "NumericLessThanEquals": {
          "secretsmanager:RecoveryWindowInDays": "30"
        },
        "StringEquals": {
          "aws:RequestedRegion": "us-east-2"
        }
      }
    }
  ]
}
```

### runtime-load.review.json

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "logs:CreateLogStream",
        "logs:PutLogEvents"
      ],
      "Resource": "arn:aws:logs:us-east-2:803964124311:log-group:/aws/lambda/tcss562-sync-load:*",
      "Condition": {
        "StringEquals": {
          "aws:RequestedRegion": "us-east-2"
        }
      }
    },
    {
      "Effect": "Allow",
      "Action": [
        "ec2:CreateNetworkInterface",
        "ec2:DescribeNetworkInterfaces",
        "ec2:DescribeSubnets",
        "ec2:DeleteNetworkInterface",
        "ec2:AssignPrivateIpAddresses",
        "ec2:UnassignPrivateIpAddresses"
      ],
      "Resource": "*",
      "Condition": {
        "StringEquals": {
          "aws:RequestedRegion": "us-east-2"
        }
      }
    },
    {
      "Effect": "Deny",
      "Action": [
        "ec2:CreateNetworkInterface",
        "ec2:DescribeNetworkInterfaces",
        "ec2:DescribeSubnets",
        "ec2:DeleteNetworkInterface",
        "ec2:AssignPrivateIpAddresses",
        "ec2:UnassignPrivateIpAddresses"
      ],
      "Resource": "*",
      "Condition": {
        "ArnEquals": {
          "lambda:SourceFunctionArn": "arn:aws:lambda:us-east-2:803964124311:function:tcss562-sync-load"
        }
      }
    },
    {
      "Effect": "Allow",
      "Action": [
        "secretsmanager:GetSecretValue"
      ],
      "Resource": [
        "arn:aws:secretsmanager:us-east-2:803964124311:secret:tcss562-sync/load-uAT5Wu"
      ],
      "Condition": {
        "StringEquals": {
          "aws:RequestedRegion": "us-east-2"
        }
      }
    }
  ]
}
```

### runtime-query.review.json

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "logs:CreateLogStream",
        "logs:PutLogEvents"
      ],
      "Resource": "arn:aws:logs:us-east-2:803964124311:log-group:/aws/lambda/tcss562-sync-query:*",
      "Condition": {
        "StringEquals": {
          "aws:RequestedRegion": "us-east-2"
        }
      }
    },
    {
      "Effect": "Allow",
      "Action": [
        "ec2:CreateNetworkInterface",
        "ec2:DescribeNetworkInterfaces",
        "ec2:DescribeSubnets",
        "ec2:DeleteNetworkInterface",
        "ec2:AssignPrivateIpAddresses",
        "ec2:UnassignPrivateIpAddresses"
      ],
      "Resource": "*",
      "Condition": {
        "StringEquals": {
          "aws:RequestedRegion": "us-east-2"
        }
      }
    },
    {
      "Effect": "Deny",
      "Action": [
        "ec2:CreateNetworkInterface",
        "ec2:DescribeNetworkInterfaces",
        "ec2:DescribeSubnets",
        "ec2:DeleteNetworkInterface",
        "ec2:AssignPrivateIpAddresses",
        "ec2:UnassignPrivateIpAddresses"
      ],
      "Resource": "*",
      "Condition": {
        "ArnEquals": {
          "lambda:SourceFunctionArn": "arn:aws:lambda:us-east-2:803964124311:function:tcss562-sync-query"
        }
      }
    },
    {
      "Effect": "Allow",
      "Action": [
        "secretsmanager:GetSecretValue"
      ],
      "Resource": [
        "arn:aws:secretsmanager:us-east-2:803964124311:secret:tcss562-sync/query-j7vk3K"
      ],
      "Condition": {
        "StringEquals": {
          "aws:RequestedRegion": "us-east-2"
        }
      }
    }
  ]
}
```

### runtime-init.review.json

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "logs:CreateLogStream",
        "logs:PutLogEvents"
      ],
      "Resource": "arn:aws:logs:us-east-2:803964124311:log-group:/aws/lambda/tcss562-sync-init:*",
      "Condition": {
        "StringEquals": {
          "aws:RequestedRegion": "us-east-2"
        }
      }
    },
    {
      "Effect": "Allow",
      "Action": [
        "ec2:CreateNetworkInterface",
        "ec2:DescribeNetworkInterfaces",
        "ec2:DescribeSubnets",
        "ec2:DeleteNetworkInterface",
        "ec2:AssignPrivateIpAddresses",
        "ec2:UnassignPrivateIpAddresses"
      ],
      "Resource": "*",
      "Condition": {
        "StringEquals": {
          "aws:RequestedRegion": "us-east-2"
        }
      }
    },
    {
      "Effect": "Deny",
      "Action": [
        "ec2:CreateNetworkInterface",
        "ec2:DescribeNetworkInterfaces",
        "ec2:DescribeSubnets",
        "ec2:DeleteNetworkInterface",
        "ec2:AssignPrivateIpAddresses",
        "ec2:UnassignPrivateIpAddresses"
      ],
      "Resource": "*",
      "Condition": {
        "ArnEquals": {
          "lambda:SourceFunctionArn": "arn:aws:lambda:us-east-2:803964124311:function:tcss562-sync-init"
        }
      }
    },
    {
      "Effect": "Allow",
      "Action": [
        "secretsmanager:GetSecretValue"
      ],
      "Resource": [
        "arn:aws:secretsmanager:us-east-2:803964124311:secret:tcss562-sync/load-uAT5Wu",
        "arn:aws:secretsmanager:us-east-2:803964124311:secret:tcss562-sync/query-j7vk3K"
      ],
      "Condition": {
        "StringEquals": {
          "aws:RequestedRegion": "us-east-2"
        }
      }
    }
  ]
}
```

### Existing execution-role trust (same for the three roles)

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": {
        "Service": "lambda.amazonaws.com"
      },
      "Action": "sts:AssumeRole"
    }
  ]
}
```

Existing foundation trust only; no new permission to change role trust.
