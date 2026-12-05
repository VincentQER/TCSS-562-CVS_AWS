# Existing AWS profile visibility resolved

2026-11-26. User reports the new RDS creation was submitted in Console and status is Creating. This status is user-reported; no RDS metadata read was performed during this environment diagnosis. Do not repeat CreateDBInstance or claim availability/completed creation.

Sandbox inspection reported no user .aws directory and AWS CLI could not find tcss562-dev. An approved read-only check outside the sandbox found the existing config profile and existing login cache. Only configuration section/key names and region presence were inspected, never login-session values, cache contents, credential values or authentication URLs. Existing profile uses login_session; no credentials file exists and none is needed for this established login method. Profile has no default region.

Read-only STS outside the sandbox, explicitly using --profile tcss562-dev --region us-east-2, returned account 803964124311 and arn:aws:iam::803964124311:user/tlq-dev exactly. The root cause is sandbox filesystem visibility, not a missing host profile or expired authentication. Earlier statements that the profile was absent describe sandbox observations only and are superseded by this result.

For future authorized AWS operations, use the existing host execution environment with explicit tcss562-dev/us-east-2 and verify identity before proceeding. Request sandbox escalation where required. Do not copy login caches/configuration into the repository/sandbox, create access keys, run aws configure/login, persist auth debug, select default, or change HOME/config paths as a workaround. No host configuration edit is necessary or was performed.

This turn performed only environment/configuration-name checks and STS identity read. A policy application is still user-reported and has not been fetched from IAM. No RDS creation/modification/start, Lambda deployment, table initialization, SQL, Prepare or data test occurred. Old resources/artifacts remain preserved. Wait for separately authorized read-only RDS/state/network/config acceptance; no automatic next mutation is implied by identity verification.
