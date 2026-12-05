# Lambda permission investigation closed: administrator review packet

## Option A applied by user; live verification unavailable - 2026-11-26

User reports option A applied. Application is USER_REPORTED, not independently verified: the agent attempted only `aws sts get-caller-identity --profile tcss562-dev --region us-east-2 --output json`; local CLI failed with `The config profile (tcss562-dev) could not be found` before identity verification. No default/administrator/root fallback, credential-file inspection, IAM read, permission probe or cloud write followed. Do not claim current policy bytes or successful deployment authorization verified. Ask the user to read back the saved inline policy in Console and compare with option A. Original denial history remains preserved.

The next user-guided task is new RDS creation preparation in the existing administrator Console. Do not deploy Lambda, call Prepare or run data tests. Creation submission must await review of concrete settings and unresolved business-semantic choices; never substitute engine/class/storage or copy Aurora identifiers. Keep 8.4.11/db.m7g.xlarge/Single-AZ/20 GiB gp3/3000 IOPS/125 MiB/s, private TLS, independently managed credentials, old-resource preservation and paused data workflow. No AWS resource was created or modified by the agent in this turn.

## Preferred delegation option A - 2026-11-26

User prefers option A. `lambda-rds-permission-option-A.REVIEW.json` contains only missing Transform/Prepare code updates, Prepare metadata reads and exact new-RDS instance reads. Existing administrator personally performs future Prepare/Load/Query database environment updates under separately authorized rollout. Option B is the original incremental policy including configuration writes and is saved separately as `lambda-rds-permission-option-B.REVIEW.json`. The original `lambda-rds-permission-delta.REVIEW.json` is preserved unchanged and is equivalent to B; do not apply it when selecting A.

A is incremental, not a replacement for existing grants. It does not revoke existing VPC-conditioned Load/Query configuration authority or existing broader lifecycle rights. No new configuration Allow or Deny is added; administrator ownership of this rollout's configuration changes is an operational boundary. Neither option grants IAM administration or infrastructure creation. All files remain review-only; no application, AWS call, deployment, creation or test occurred.

Future administrator steps for A only: confirm administrator account 803964124311 and target user tlq-dev, review exact A JSON, IAM > Users > tlq-dev > Add permissions > Create inline policy > JSON, paste A only, review/Next, name tlq-ohio-rds-code-read-delta, and save only after authorization. Confirm the saved JSON matches A and retain a safe change receipt. The save is an IAM write, not currently executed. Do not replace existing policies, apply B as well, click Lambda Test, upload code to probe permission, or start resource creation. Console navigation labels may vary; no console-only convenience permissions are added.

## Evidence and conclusion

2026-11-26. User supplied the seven directly attached/inline policy documents listed below, reported no groups, no permissions boundary, and reported that Organizations displays Create an organization and this account is not an organization member. On that reported account status, no organization SCP applies. These are user-provided Console observations, not fresh agent AWS queries; historical policy versions at the failed request are not available.

Policies reviewed: PrepareUrlInvoke; tlq-aurora-preflight-readonly-ohio; tlq-local-login; tlq-ohio-project-functions; tlq-ohio-project-read; tlq-transform-deploy; tlq-transform-ohio-deploy. All supplied statements are Allow; no explicit Deny is present in these documents. No group/boundary/SCP remains identified by this review. Browser login's us-west-2 resource is unrelated to the Ohio function resource and should not be changed.

**Current identity-policy cause established:** no supplied policy grants lambda:UpdateFunctionCode for arn:aws:lambda:us-east-2:803964124311:function:tcss562-sync-transform. The west-region policy allows only its west-region ARN; the Ohio Transform policy omits the action; the project-functions policy grants code updates only for Load and Query. This missing identity Allow explains a current authorization failure for that operation. The original historical AWS message/request ID/policy layer is still lost; this is not a reconstructed AWS error or proof of all future service/request contexts. The read-only policy investigation is closed; permission remediation has NOT been applied or validated by a deployment request.

## Minimum incremental administrator review

`lambda-rds-permission-delta.REVIEW.json` is a pending, unapplied increment against the supplied current policies, not a standalone complete replacement and not the older full operator-policy template. Proposed account 803964124311, region us-east-2 only:

| Increment | Why needed |
| --- | --- |
| UpdateFunctionCode on Transform and Prepare only | Both lack Ohio code-update Allow; Load/Query already have it |
| GetFunctionConfiguration and GetFunctionUrlConfig on Prepare only | Missing for the all-four-function readiness gate; existing grants cover the other three |
| UpdateFunctionConfiguration on Prepare, Load and Query only | Prepare lacks it; current Load/Query Allow is tied to VPC/subnet request conditions, so it is not a reliable grant for the planned environment-only request with no VpcConfig. Do not inject a VPC change merely to satisfy that condition |
| DescribeDBInstances on only new tcss562-sync-rds-mysql | Current read policy covers only the old Aurora writer; the RDS client gate needs the new exact instance |

The new configuration Allow has region/resource scoping without VPC/subnet request conditions. It is NOT an IAM field-level restriction: UpdateFunctionConfiguration can authorize more than environment values. Administrator must explicitly approve this capability or perform those three configuration updates personally under existing authority, omitting that statement from developer delegation. Preserve VPC/role/URL/runtime/memory/timeout and all unrelated environment keys; use the reviewed lambda-config diff and fresh RevisionIds. Do not rewrite the existing shared project policy or weaken its VPC conditions wholesale.

No grant for Transform configuration changes, CreateFunction, URL changes, InvokeFunction/InvokeFunctionUrl, concurrency, deletion, IAM writes, PassRole, code-download GetFunction, wildcard Lambda/RDS or S3 is added. Existing invocation rights remain unchanged; no invocation is authorized now. Existing administrator performing the later rollout is an alternative with no new developer IAM grant. The prepared ZIP is direct-upload sized.

## Runtime and provisioning responsibilities: separate from operator delta

- New resource creation remains an existing-administrator task under separately authorized exact creation choices. Do not attach RDS/EC2/Secrets creation or IAM administration to tlq-dev as part of this Lambda repair. Reuse the CREATION_CHECKLIST resource/dependent-permission review; no provisioning occurred.
- After new Secret suffix ARNs exist, each of the three DB function execution roles needs GetSecretValue only for its own new application Secret. Retain old Aurora rollback access. Review the existing Secrets endpoint policy for those exact role/Secret pairs. Do not grant runtime access to the master Secret or operator access to Secret contents.
- If the actual selected customer-managed KMS key requires it, separately scope key policy/decrypt access to the exact key and intended Secrets use; no wildcard KMS fix or unnecessary decrypt grant is proposed. Actual Secret/key metadata is not available yet, so do not fabricate executable ARNs or apply a broad substitute.
- Database table grants remain the separately reviewed minimum SQL account grants, not IAM deployment permissions. No business table/DDL changes are part of this repair.

## Administrator steps after separate approval only

1. Confirm current attached policy default versions and user/account still match the reviewed evidence. Retain a safe before-change record; do not collect passwords, Secret values or authorization URLs.
2. Choose administrator-performed rollout (no developer grant) or approve only missing delegated statements from the incremental JSON. Prefer a new user-specific inline policy named tlq-ohio-rds-deployment-delta; do not alter shared managed policy versions blindly.
3. For delegation, IAM > Users > tlq-dev > Add permissions > Create inline policy > JSON; review exact actions/resources/Ohio condition and explicitly approve the three-function configuration capability before saving. This is an IAM WRITE and is NOT authorized or executed by the current packet.
4. Record policy name/statements and before/after diff; review effective permissions read-only. Never upload code or call Prepare as a permission probe. Applied policy is not itself evidence of successful runtime/deployment.
5. Defer Secret-role/key/endpoint changes until exact resources and separate approval exist. Only later authorized rollout may use preserved artifacts, preflight state/hash/RevisionId checks, serial guarded updates and safe reconciliation. No RDS creation, SQL, deployment or test is authorized here.

## Preserved pause

Joe UUID generation/index equivalence and actual engine/charset/collation/global/JDBC SQL mode remain unresolved. Verified schema/code/package and historical evidence are untouched. No AWS call, IAM write, resource creation, SQL/Prepare, deployment, test, retry or lock deletion occurred in preparing this packet. Custom handler timing remains NOT SAAF. Investigation closed; rollout paused pending approvals and prerequisites.
