# Short Course Experiment: Prepare, Run Together, Clean Up

Planning only: no new resources, policy application, repeated build/tests, business changes, or deployment framework. Preserve the completed foundation stack. Complete readiness before starting the paid writer and interface endpoint.

## Operating window

1. Administrator reviews/applies the separately approved 10-action read-only supplement; retry blocked reads as tcss562-dev after exact STS verification. Successful inventories alone are not proof of JDBC/TLS or endpoint connectivity.
2. Finish existing network/schema/engine review decisions and prepare the latest tested package before resource creation. Approve experiment start/end time and cleanup owner first. The read policy does not grant function deployment permissions.
3. Administrator creates the existing infrastructure template once, initializes once with temporary exact-master-ARN Init access, verifies application credentials, then revokes/removes Init. Developer separately manages only Load/Query under its reviewed project function permissions.
4. Run functional validation and agreed experiments consecutively. Record DB billable time, endpoint lifetime in each AZ, datasets/run IDs, instance/engine/AZ, cache/cold starts and actual usage. Include initialization, idle time, failures and cleanup delay, not only measured HTTP requests.
5. Stop new requests and preserve evidence. Under separate cleanup approval, remove functions after master-grant revocation, wait for managed ENIs with roles intact, remove infrastructure, then handle foundation/retained app Secrets. No automatic new deletion authority.

## Hour-based estimate

Ohio rates from official public lists retrieved 2026-11-09:
- Writer: $0.146/billable hour. Aurora meters partial hours in seconds with a 10-minute minimum after billable state changes.
- Interface endpoint: $0.01/AZ-hour; partial AZ-hours round up. Two AZs cost $0.02 per whole hour, even without traffic.
- Standard storage: $0.10/GB-month of consumed storage; I/O $0.20/million requests.
- Secrets: $0.40/secret-month prorated by lifetime; API $0.05/10,000 requests.
- Endpoint first-tier data: $0.01/GB. Surplus T4g CPU: $0.09/billed surplus vCPU-hour if applicable. Add actual Lambda/logs/excess backups/snapshots/transfer/taxes.

Use independently measured lifetimes; they may differ:

    writer = 0.146 * DB_billable_hours
    endpoint = 0.01 * sum(ceil(each_AZ_endpoint_hours))
    storage_estimate = 0.10 * storage_GB_hours / 720
    secrets_estimate = 0.40 * sum(each_secret_billable_hours) / 720
    IO = 0.20 * IO_requests / 1_000_000
    Secrets_API = 0.05 * Secrets_API_requests / 10_000

720 hours is a 30-day planning approximation for monthly proration, not an exact invoice rule. Account for endpoint rounding and DB minimums; reconcile with actual AWS metered usage.

| Illustrative window | Writer + two-AZ endpoint | Total including 10 GB storage + three Secrets during that window | Total with 1 million I/O |
| --- | ---: | ---: | ---: |
| 6 hours | $1.00 | $1.01 | $1.21 |
| 12 hours | $1.99 | $2.03 | $2.23 |
| 24 hours | $3.98 | $4.06 | $4.26 |

Examples assume coextensive lifetimes and exclude all other usage, retained resources, CPU surplus, taxes and credits. Existing app Secrets were created earlier: add their prior/later billable lifetime separately. These figures are not maximum costs.

## Actual retained-resource accounting

- Failed/partial provisioning and pre/post-experiment idle time can bill. Stopping Aurora alone does not end storage/Secret/endpoint charges.
- Final snapshot is retained by the current template. Record its actual billable GB and retention period separately. Deleted-cluster snapshots do not retain the same live-cluster backup allowance; deletion requires separately reviewed administrator authority, absent from this read policy.
- Foundation application Secrets have Retain. Administrator reviews exact ARNs/consumers and schedules removal with a recovery window; count actual billable lifetime, not assumed stack deletion. Verify managed-master-secret lifecycle/orphans too.
- Verify endpoint, ENIs, all three log groups, manual/automated backup residuals and remaining roles/policies. Log retention does not remove a log group. Report retained-resource end dates and continuing costs separately.
- Preserve shared/default VPC/subnets/SGs, west-region Transform and teammate resources. No new automatic residual deletion or expanded cleanup permissions.

## Sources

- [Ohio RDS list](https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/AmazonRDS/current/us-east-2/index.json)
- [Ohio VPC list](https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/AmazonVPC/current/us-east-2/index.json)
- [Ohio Secrets list](https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/AWSSecretsManager/current/us-east-2/index.json)
- [Aurora minimums, CPU and backups](https://aws.amazon.com/rds/aurora/pricing/)
- [PrivateLink AZ-hour rounding](https://aws.amazon.com/privatelink/pricing/)
- [Secrets hourly proration example](https://aws.amazon.com/secrets-manager/pricing/)
