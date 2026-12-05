# gp3 storage alignment review

## Latest target and pause status

2026-11-26: Joe confirmed RDS MySQL Community 8.4.11, db.m7g.xlarge, Single-AZ, us-east-2, 20 GiB gp3, included 3000 IOPS / 125 MiB/s, and no extra performance purchase. This is a CLOSED teammate-confirmation item; do not request it again. Actual local instance metadata will be checked only after separately authorized creation.

Read-only verification and local preparation only: no resource creation/modification/start, capacity increase, deployment, IAM change, SQL, Prepare/data test, rollback or lock deletion. The rollout remains paused, old resources/evidence remain preserved, and the Lambda code-update permission problem remains unresolved.

## Exact configuration availability

Evidence directory: `test-output/rds-gp3-readonly-20261126T192512Z-a0a08eef`. Exact `tcss562-dev` identity, account `803964124311`, ARN `arn:aws:iam::803964124311:user/tlq-dev` and region `us-east-2` were verified before the read.

`DescribeOrderableDBInstanceOptions` for `mysql` / `8.4.11` / `db.m7g.xlarge` returned a gp3 option with:

- Minimum allocated storage **20 GiB**, maximum 65536 GiB. The requested **20 GiB is supported; no increase is needed or authorized**.
- AZs `us-east-2a`, `us-east-2b`, `us-east-2c`; `MultiAZCapable=true` is optional Multi-AZ support, not a requirement. Future configuration must explicitly select Single-AZ.
- Overall option metadata lists IOPS 3000–64000 and throughput 125–4000 MiB/s. These are aggregate option bounds across storage tiers, **not permission to provision the maxima at 20 GiB**.

The [AWS RDS storage documentation](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/CHAP_Storage.html) specifies the applicable MySQL gp3 tiers:

| Allocated capacity | Included baseline | Additional IOPS/throughput provisioning |
| --- | --- | --- |
| **20–399 GiB** | **3000 IOPS / 125 MiB/s** | Not applicable |
| 400–65536 GiB | 12000 IOPS / 500 MiB/s | Eligible subject to the documented constraints |

Therefore the local proposal is **20 GiB gp3 with the included 3000 IOPS and 125 MiB/s**, with no extra provisioned-performance charge. Do not use generic EBS gp3 rules for this RDS MySQL request, and do not grow storage to 400 GiB to obtain another baseline. Future request construction should use the supported included baseline rather than assume arbitrary explicit `Iops`/`StorageThroughput` overrides are accepted at 20 GiB. Actual application throughput remains workload/instance dependent; this is not a benchmark result.

## Price basis and revised estimate

Official [Ohio AmazonRDS public catalog](https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/AmazonRDS/current/us-east-2/index.json), publication `2026-11-26T15:30:47Z`, catalog version `20261126153047`, rate effective date `2026-11-01`. Extracted records are in `price-evidence.json` in the evidence directory; the preserved full same-day catalog is referenced there, with SHA-256 `eb4dc63e4c13621f6517ba1751eb37a1820a9db0b65b19606dece3e6017434b2`.

| Charge, MySQL Single-AZ Ohio | Public USD rate | This 20 GiB proposal |
| --- | --- | --- |
| db.m7g.xlarge compute | $0.337/hour | Unchanged |
| gp3 allocated capacity | $0.115/GB-month | Approximately $2.30/month |
| Additional provisioned gp3 IOPS at eligible tiers | $0.02/additional IOPS-month | None; included baseline only |
| Additional provisioned gp3 throughput at eligible tiers | $0.08/additional MiB/s-month | None; included baseline only |
| Illustrative 730-hour month | $246.01 compute + $2.30 storage | **$248.31/month** |

Storage SKU: `STH8UQ6E4YZETGRC`; additional IOPS SKU: `4YNZCSFUVYHJGYQV`; additional throughput SKU: `D36EVWQP228XVCRG`; compute SKU: `U6NDX53KM7UDDVJ8`. The additional-performance prices apply only to eligible extra provisioning, not to all 3000 included IOPS or all 125 included MiB/s. This is the same basic compute+storage estimate as the earlier gp2 proposal because the catalog lists the same capacity price in this region, **not** because gp2 and gp3 have the same storage behavior.

The estimate excludes old Aurora, excess backup/snapshots, Secrets, endpoints/network transfer, Lambda, logs/monitoring, taxes, discounts and credits. Storage and compute billing follow actual allocation/retention and billable time; 730 hours is an example, not a planned runtime or commitment. [RDS MySQL pricing](https://aws.amazon.com/rds/mysql/pricing/).

## Confirmed storage decision and post-creation acceptance

| Item | Confirmed value | Status |
| --- | --- | --- |
| Storage | gp3 | Confirmed by Joe |
| Allocated capacity | 20 GiB | Confirmed by Joe |
| IOPS | Included 3000 | Confirmed by Joe |
| Throughput | Included 125 MiB/s | Confirmed by Joe |
| Additional performance purchase | None | Confirmed by Joe |

No further Joe storage confirmation is required. Do not raise capacity, buy extra performance or automatically grow beyond 20 GiB. The new local instance has not been created; after separately authorized creation, read its actual storage fields and pending modifications to verify deployment against the confirmed target. That acceptance check is not an unresolved teammate parameter. Material later drift must be reported without changing the target automatically.

Other configuration is classified in [CREATION_CHECKLIST.md](CREATION_CHECKLIST.md): business semantics must be clear, allowed defaults are recorded, and each side independently manages secure credentials/certificates/networking.

## Local changes and remaining gates

Updated `target.review.json`, `validation-plan.review.json` and the main preparation README. The target profile records Joe confirmation and separates future local-instance acceptance from teammate decisions. Prior gp2 versions of the changed preparation files were copied to `prior-preparation-gp2/` in the evidence directory; historical HANDOFF/PROGRESS entries and original API/price records are not overwritten.

Canonical business SQL, runtime account/privilege/TLS/network proposals, serial batches of 200, duplicate retention, fail-stop/no-retry behavior, custom handler timing and matched code/configuration rollback remain unchanged. No runtime code or deployment package was altered. Old Aurora timings remain historical Aurora observations and cannot be used as RDS MySQL/gp3 performance results. No resources or tests may proceed while paused; all existing unknown-setting, implementation, permission and explicit-authorization gates remain.

Search record: OpenCLI registry preflight remained unavailable. Only direct AWS official storage/pricing pages, the public Ohio catalog and the exact-identity RDS orderability read were used; no third-party/AI search source was used.
