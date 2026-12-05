# Deployment Readiness Checklist

The administrator/developer split in [README.md](README.md) is authoritative. This is a preparation checklist, not evidence of deployment.

- [ ] Administrator explicitly supplies an approved non-root profile and exact current ARN; admin.py identity succeeds in account 803964124311, us-east-2.
- [ ] Developer deploy.py identity resolves tcss562-dev to exactly tlq-dev; no root/default fallback.
- [ ] Administrator reviews current administrator-* and developer-* policy files; reconcile existing attached grants separately, never attach administrator drafts to developer.
- [ ] Config includes the selected engine, reviewed distinct-AZ subnets and true human review gates; teammate engine alignment remains documented.
- [ ] Administrator preflight route/ACL/DNS/IP inventory is reviewed; network connectivity still awaits real verification.
- [ ] Existing Java tests/build and local public CA package reviewed; no private keys or secrets in artifacts.
- [ ] Administrator creates foundation, then infrastructure with RDS-managed master password; verifies single private writer/Standard.
- [ ] Administrator deploys Init; developer separately creates Load/Query. No developer Init authority.
- [ ] Administrator reviews actual master ARN policy, grants temporarily, initializes once, verifies app credentials/schema/TLS, and revokes even on failure.
- [ ] Administrator removes Init after grant revocation; developer then opens IAM-only URLs with current success evidence.
- [ ] Later updates use explicit update-functions, RevisionId and waits; partial updates stop without rollback/retry.
- [ ] Before cleanup: stop clients, preserve evidence, decide final snapshot/log retention; revoke/remove Init, remove apps, wait for ENIs, remove infra, then foundation.
- [ ] Administrator inventories retained app Secrets/master lifecycle/orphans/snapshots/backups/endpoints/logs/roles; no automatic extra deletion permission.

No live AWS, Aurora, runtime permission, or cloud end-to-end validation is claimed by offline checks.
