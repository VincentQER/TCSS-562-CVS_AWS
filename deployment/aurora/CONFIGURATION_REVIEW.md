> Workflow update: administrator-owned initialization is now authoritative. Use [the current deployment runbook](README.md). Earlier developer infrastructure/Init permissions and Secret-tag prerequisites below are historical and must not be applied.

# Final Deployment Configuration Review

Based on README.md, config.example.json, current SQL/Java, and prior read-only evidence. Prepared 2026-11-09 (America/Los_Angeles), using local files/public prices, no account API, configuration/IAM changes, deployment, or test rerun at that milestone.
The example EngineVersion/SubnetIds remain empty. The user selected 8.4.mysql_aurora.8.4.10; prior exact-class Standard verification passed and config.local.json contains it. Teammate matching is pending, gates false. Other recommendations are not approved.

## Configuration and decision ownership

Technical defaults preserve tested implementation without new features; actual deployment still requires authorization. User decisions cover shared version/business/experiment/retention/budget choices.

| Setting | Confirmed/current | Recommendation and reason | Cost/fairness | Decision |
| --- | --- | --- | --- | --- |
| Region/topology | Aurora MySQL/db.t4g.large/us-east-2/independent clusters; one writer/no reader/Standard planned | Preserve, no reader/Serverless/Proxy | $0.146/writer-hour; same compute/storage baseline, no shared-cluster interference | Confirmed |
| Engine | Selected 8.4.mysql_aurora.8.4.10, exact Standard/class check passed, local config set | Same 8.4 series as tested local 8.4.9; teammate matching pending | Same basic price across these minor releases; align SQL/optimizer behavior | User selected; teammate alignment pending |
| VPC | vpc-064db30f86f55ef36 available | Reuse, no new VPC/NAT | No fixed VPC/SG rent; comparable network | Technical default |
| Subnets/AZ | Three available; routes/ACL/DNS not fully checked | 2a subnet-0e2f2a32aa80c0f5f + 2b subnet-0bc4a5d74fc15d7c9; satisfy subnet-group coverage at lower endpoint cost | Two-AZ $14.60/month versus three-AZ $21.90. Record actual writer AZ, not pinned to 2a; disclose Lambda/DB cross-AZ latency | User network approval |
| JDBC | Private DB, Lambda SG only on 3306 | Same-VPC writer, shared Init SG, VERIFY_IDENTITY, merged JDK/RDS CA trust | No public DB/bastion/NAT; separate network from business effects | Technical, network pending |
| Secret networking | Default chain/read code exists, cloud untested | One two-AZ Interface Endpoint, Private DNS, AppGroup→EndpointGroup:443 | $0.01/AZ-hour + $0.01/GB first PB, no duplicate cross-AZ interface-access charge | User accepts standing cost |
| Schema | Tested 75-field text design; Aurora candidate exists | tcss562_sync.payments_raw, 75 LONGTEXT NOT NULL, run_id VARCHAR(128), generated row_id, only run_id index, InnoDB | No new DECIMAL/state/year indexes; bill actual VolumeBytesUsed, assume 10 GB for budget | Shared DDL approval |
| Charset/collation | Local utf8mb4/utf8mb4_0900_bin | Preserve without new trim/date/amount cleaning | No separate fee; affects equality/grouping/results | Shared approval |
| Duplicates/isolation | Retain duplicates, nonunique Record_ID, mandatory run_id, transactions/no retry | No ledger/hash/dedup restoration | Same count/SUM/AVG input; record table growth/run order | Confirmed |
| Aggregate rules | Tested provisional-v1, not final shared approval | Validated CASE CAST DECIMAL(20,2), missing excluded, invalid fails; SUM 2/AVG 4 HALF_UP | No new code; same SQL/rules required to compare outputs/I/O | Shared approval |
| Secrets/cache | Local implementation, no cloud resources | Admin/Load/Query secrets, 300-second app cache, remove admin grant afterward | $1.20/month plus APIs; disclose cold/warm cache; no new automatic rotation | Technical default |
| Backups | Template suggests 7 days, unapproved | Keep short-term recovery | Not seven full copies automatically billed; only actual excess GB-month. Align retention/windows | User |
| Protection/final snapshot | DeletionProtection=true, DeletionPolicy=Snapshot | Keep protection, explicitly disable at cleanup; propose snapshot retention 7 days then reviewed deletion | Flag free; retained DB/snapshot bills. No automatic expiry deletion implemented | User retention/cleanup responsibility |
| Load/Query Lambda | Example 512 MiB/30 seconds/ReservedConcurrency=2 | Java 21/x86_64, no provisioned concurrency/SnapStart/extra monitoring | Match tested Transform baseline; reserved cap is not paid prewarming. Disclose concurrency differences rather than attributing all gains to orchestration | Technical baseline/shared experiment approval |
| Init | Local tested temporary tool | 512 MiB/120 seconds/cap 1/no URL, remove grant/function | Brief usage only, outside formal experiment timing | Technical |
| Logs/HTTP | Transform uses 7 days/AWS_IAM/BUFFERED | Match, no payload/secret logging/API Gateway | Logs usage-based; no API Gateway fee; align logging/cold-start accounting | Technical |
| Batches | Existing 200 with byte checks | Preserve, stop on oversize and adjust next run | Same source/explicit granularity; no universal byte guarantee | Technical |
| Transform region | Existing us-west-2, others Ohio | Keep for functional checks; formal comparison preferably same region, but Ohio migration is outside current commands | Client forwards through local machine, no direct cross-region function link; disclose path latency | Shared formal-experiment decision |
| Duration/budget | Undecided | Set deployment/end date, execute together then approved cleanup | Writer/two-AZ endpoint ~$3.984/day before other charges; idle cost dominates small Lambda usage | User |

## Complete illustrative cost scenario

Your independent cluster/synchronous flow only, not teammate S3 or whole-account bill. USD pretax on-demand, no free-tier/credits/discount deduction. Assumptions are not measurements or guaranteed caps.
730 resource hours, average 10 GB billed storage; 100 runs each of 1K/10K, 11/101 calls per run = 11,200 calls, fresh run IDs retaining 1,099,600 rows. All three functions budgeted at 512 MiB/2 billed seconds including initialization, not measured average. Add two temporary Init/verify calls at 10 seconds.
Assume 10,000 Secrets calls, 10,000 KMS-request reserve, 1 GB endpoint traffic, 10 million database I/Os, 1 GB log ingestion, 0.25 compressed GB-month logs, 1 GB log scans, 10 extra backup GB-month, 5 GB summed billable-side cross-AZ transfer, 4 GB internet egress. Row count cannot precisely determine actual storage/I/O.

| Item | Rate/assumption | Monthly USD |
| --- | --- | ---: |
| Writer | 730 × $0.146 | 106.58 |
| Standard storage | 10 GB-month × $0.10 | 1.00 |
| Standard I/O | 10 million × $0.20/million | 2.00 |
| Two-AZ endpoint | 730 × 2 × $0.01 | 14.60 |
| Endpoint processing | 1 GB × $0.01 | 0.01 |
| Three secrets | 3 × $0.40/month | 1.20 |
| Secrets API | 10,000 × $0.05/10,000 | 0.05 |
| Lambda | 11,210 GB-seconds × $0.0000166667 + 11,202 × $0.20/million | 0.1891 |
| Log ingestion | 1 GB × $0.50 | 0.50 |
| Log storage | 0.25 GB-month × $0.03 | 0.0075 |
| Log queries | 1 GB × $0.005 | 0.0050 |
| Extra backups/snapshot reserve | 10 GB-month × $0.021 | 0.21 |
| Cross-AZ reserve | 5 billable-side GB × $0.01, not one-sided application bytes | 0.05 |
| Internet egress | 4 GB × $0.09, no shared-free-allowance deduction | 0.36 |
| KMS reserve | If billed, 10,000 × $0.03/10,000; AWS-managed key storage has no monthly rent, actual requests follow service billing | 0.03 |
| Surplus CPU | Assumed zero; add $0.09 per surplus vCPU-hour | 0.00 |
| IAM/SG/VPC/native CloudFormation/URL fixed fees | No new custom key/NAT/Proxy/S3/EC2/reader/provisioned concurrency/paid alarms/advanced monitoring | 0.00 |
| Scenario total | Sum before per-row rounding | **126.79** |

Suggested illustrative pretax budget **$130**, not a bill cap. Third AZ adds ~$7.30/month; each extra 10 GB-month adds $1; each extra 10 million I/Os adds $2.
T4g earns 36 credits/hour, ~30% baseline over two vCPUs. Sustained 100% on both with no offset credits gives roughly 1.4 surplus vCPU-hours/hour, adding ~$91.98/month, total ~$218.77. Record utilization/credits/cold-warm state/run order without creating new monitoring resources here.
Extra-backup $0.21 is a reserve above applicable allowance, not an inevitable seven-day backup fee. Deleted-cluster snapshots need separate retention budgeting.
PrivateLink interface access does not add inter-AZ transfer charges; the reserve covers other billable paths such as DB clients, without double billing the same traffic. Internet ingress is normally free. Bash downloads Transform JSON and uploads to Load, not direct function-to-function transfer.
No new public IPv4/NAT/third-party CloudFormation/human-operations resources, so no associated fees here. Local client costs are not AWS charges; other account resources/teammate workflow/overages/taxes are separate.

## Official price sources and dates

Ohio public lists read 2026-11-09:
- [AmazonRDS](https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/AmazonRDS/current/us-east-2/index.json), publicationDate 2026-10-29: writer/storage/I/O/backup.
- [AmazonVPC](https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/AmazonVPC/current/us-east-2/index.json), 2026-11-05: USE2-VpcEndpoint-Hours/Bytes.
- [AWSSecretsManager](https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/AWSSecretsManager/current/us-east-2/index.json), 2026-09-11: storage/API.
- [AWSLambda](https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/AWSLambda/current/us-east-2/index.json), 2026-10-30: standard x86 on-demand, not other Lambda products.
- [AmazonCloudWatch](https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/AmazonCloudWatch/current/us-east-2/index.json), 2026-11-04: logs ingestion/storage/scan.
- [Aurora backup/CPU](https://aws.amazon.com/rds/aurora/pricing/), [Lambda](https://aws.amazon.com/lambda/pricing/), [EC2 transfer](https://aws.amazon.com/ec2/pricing/on-demand/), [KMS](https://aws.amazon.com/kms/pricing/).
- [PrivateLink cross-AZ reduction](https://aws.amazon.com/about-aws/whats-new/2022/04/aws-data-transfer-price-reduction-privatelink-transit-gateway-client-vpn-services/).

No config.example/code/IAM changes or deployment. Local config contains only the selected engine; subnet/review gates remain blocked. Complete remaining decisions before proceeding.
