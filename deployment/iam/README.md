# tlq-dev IAM Initialization Review and Historical Record

Historical status: user-approved IAM initialization completed and read-only verified, before Lambda deployment.
Account 803964124311; approved region us-west-2 (regional ARN changes require review).
User tlq-dev; function tcss562-sync-transform; execution role tcss562-transform-exec; log group /aws/lambda/tcss562-sync-transform.

## Read-only observations before initialization

- The then-current caller was root. This is a historical record, not permission to use root now.
- tlq-dev and tcss562-transform-exec did not exist.
- Four custom AWSLambdaBasicExecutionRole-* managed policies existed; none was changed/reused.
- Existing service-role/tcss562-tlq-transform-role-thhapzeh and two TLQ Load roles were preserved.
- AWS CLI 2.39.5 supports aws login; no long-term access key was needed.

## Approved and completed changes

1. CreateUser tlq-dev at /, without LoginProfile or Access Key.
2. CreateRole tcss562-transform-exec using transform-execution-trust.json.
3. PutRolePolicy tlq-transform-logs only on the new role, using transform-execution-logs.json.
4. CreatePolicy tlq-transform-deploy using tlq-dev-transform-deploy.json.
5. Attach it only to the new tlq-dev user.
6. PutUserPolicy tlq-local-login only on that user using tlq-dev-local-login.json.

Recheck targets before writes. Stop on same-name resources/policies; never overwrite.
Only the specified managed deployment policy was created; no AdministratorAccess or changes to other users/roles/policies.
No Lambda, URL, log group, S3, database, or long-term key was created by initialization.
The developer cannot create roles, edit role policies/trust, or grant user permissions.
Deployment scope is the specified function/log group/role. No Lambda AddPermission, hence no public resource-policy grants.
URL create/update requires AWS_IAM; same-account invocation uses the developer's identity permissions, not public policies.
No function/log deletion, global inventory, or IAM Console browsing. CLI operations target known names rather than full Console administration.
The developer creates the log group/retention before future function deployment; the execution role needs no CreateLogGroup.
local-login permits only this account/us-west-2 localhost CLI login, not --remote.
SCP/other explicit Deny/boundaries still apply; verify before deployment.

## Historical post-initialization verification

- User ARN arn:aws:iam::803964124311:user/tlq-dev.
- Only tlq-transform-deploy attached; tlq-local-login inline; zero groups at that time.
- Role had only tlq-transform-logs inline, no attached managed policies.
- Deployment/login/trust/log documents matched the approved files.
- Zero Access Keys and no LoginProfile; Console password not yet enabled then.
- No existing roles changed or Lambda created. User browser login/CLI identity verification remained to be completed.

## User-managed Console and CLI login

After approved initialization:
1. Open tlq-dev → Security credentials in IAM; enable Console access and set the password yourself. Never provide it to the assistant. Self-service password change is not granted here; mandatory first-login changes require separately approved permissions.
2. Open https://803964124311.signin.aws.amazon.com/console in an independent browser session as IAM user tlq-dev.
3. Run aws login --profile tcss562-dev --region us-west-2 in your Bash terminal.
4. Select tlq-dev explicitly in the browser, never root.
5. Verify aws sts get-caller-identity --profile tcss562-dev --region us-west-2; expected ARN arn:aws:iam::803964124311:user/tlq-dev. Check aws configure get region --profile tcss562-dev.
6. Always specify --profile tcss562-dev in later deployment commands. This login procedure does not deploy.

If account policy/endpoints prevent IAM-user browser login, stop/report and assess Identity Center. Never automatically create a long-term Access Key.

References:
- https://docs.aws.amazon.com/cli/latest/userguide/cli-configure-sign-in.html
- https://docs.aws.amazon.com/aws-managed-policy/latest/reference/SignInLocalDevelopmentAccess.html
- https://docs.aws.amazon.com/lambda/latest/dg/urls-auth.html
- https://docs.aws.amazon.com/IAM/latest/UserGuide/id_roles_use_passrole.html
