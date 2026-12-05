# Canvas source submission acceptance

This is Vince's synchronous contribution, ready for team merging. Acceptance was performed from the standalone submission directory, not the original project build directory. The final ZIP contains that same source after removing build/test caches.

| Status | Item |
|---|---|
| Passed | Java 21 offline Maven package; 145 tests, 0 failures/errors/skips |
| Passed | Portable Python suite; 44 tests, 0 failures/errors |
| Passed | Deployment static suite; 25 tests, mocked AWS calls |
| Passed | Python/JSON/Bash syntax checks; no production code/SQL changes |
| Passed | English README, HANDOFF, PROGRESS, installation, deployment, test, reproduction, configuration and paper drafts |
| Passed | Five retained Unicode test strings individually listed in LANGUAGE_SCAN.json; no Chinese prose |
| Passed | Client, all Lambda sources, Maven build, SQL, deployment/test scripts and noncredential examples included |
| Passed | Raw payment data, full logs, credentials, .env, target and caches excluded |
| Passed | 36/38 frozen provenance entries match; all business Java/SQL/build/client sources match |
| Needs attention | Two review metadata files differ from frozen application provenance; see SOURCE_VERSION_CHECK.json |
| Needs attention | Full discovery has six missing-input errors: three historical tests and three CSV-dependent class setups; portable runner explicitly excludes them |
| Needs attention | Archived binaries/truststore/raw evidence are omitted; source rebuild does not promise identical binary hashes |
| Needs attention | Historical recovery/deployment scripts require excluded checkpoints and separate review/authorization; they are not a generic installer |
| Needs attention | GitHub main c3052ec differs from local HEAD 2c0dd62 and uncommitted updates; exact file differences are supplied |
| Pending Joe | Merge Joe's implementation and confirm the complete team source scope |
| Pending Joe | Confirm exact cross-implementation input hashes, deployment configuration, concurrency and timing boundaries before comparison claims |
| Pending Joe | Finalize paper drafts and resolve Pending comparison entries |

## Package structure

```text
client-sync-tlq/
  README.md, CONFIGURATION.md, ACCEPTANCE.md
  AUDIT.md, VALIDATION.md, LANGUAGE_SCAN.json, FILE_MANIFEST.json
  pom.xml, AGENTS.md, .gitignore, .gitattributes
  src/main/java/          Client/converter, Lambda and admin handler sources
  src/main/resources/    Current and historical SQL
  src/test/java/         Unit tests, loopback adapters and integration tools
  scripts/               Synchronous entry, signing, deployment/evidence tools and tests
  deployment/            HANDOFF, PROGRESS, local/Aurora/RDS/IAM docs and templates
  report/                English method, results and experiment drafts
  evidence/              Safe 100K report, frozen provenance and GitHub/source differences
```

## README reproduction review

The README identifies prerequisites, Maven artifact, portable tests, CSV contract, current round entry, exact 100K configuration, handler names and SQL. CONFIGURATION.md describes role-specific environment variables, Secret references, public CA truststore preparation and local Lambda ZIP packaging. Real local MySQL commands and hidden password prompts are in deployment/ROUND_PIPELINE.md. Pending templates intentionally cannot run without reviewed deployment metadata. Original account/schema guards are preserved.

## Manual confirmation before team submission

1. Joe has supplied the other implementations and the team package contains all required source.
2. The team accepts excluding private payment CSVs, complete runtime logs and credentials; obtain any required dataset through its approved source.
3. Resolve paper Pending entries and confirm the comparison does not claim identical configurations or timing boundaries without evidence.
4. Review public deployment identifiers retained for reproduction; no live credential values are included.
5. Merge this directory with Joe's, create the final team ZIP/TAR.GZ, and upload that team archive to Canvas manually.

No Git commit, push, AWS call or Canvas upload was performed. GitHub was inspected read-only. Existing historical evidence was not edited.
