# Transform Deployment and Validation Record

Identity: `arn:aws:iam::803964124311:user/tlq-dev`; every CLI request explicitly used `--profile tcss562-dev --region us-west-2`, without root/default fallback.

| Item | Observed configuration |
| --- | --- |
| Function | tcss562-sync-transform |
| Runtime/architecture | Java 21, x86_64 |
| Memory/timeout | 512 MiB, 30 seconds |
| Handler | edu.uw.tcss562.tlq.TransformUrlHandler::handleRequest |
| Execution role | tcss562-transform-exec, designated log group only |
| Log group | /aws/lambda/tcss562-sync-transform, 7-day retention |
| URL authentication/response | AWS_IAM, BUFFERED |
| JAR bytes | 3,247,731 |
| JAR/cloud CodeSha256 | SDNwgLqTmvE6ZFikj1ot59w7tLo0Rb6NshnwPc0/BLY= |

Function URL: https://bmspraci2ildwvjxpqq4rku42y0xraqo.lambda-url.us-west-2.on.aws/

At this deployment milestone, `mvn clean package` passed all 15 tests and the cloud hash matched the JAR.
The first real 200 records of the complete 1K input produced a 103,734-byte CSV request and signed POST 200.
Response: 619,834 JSON bytes, 200 objects with 75 string fields each; all fields/order matched the local JAR and source.
An unsigned POST to the same URL returned 403.
Signing used the developer profile's temporary credentials only in process memory, never output or files.

Request ID: f238a556-c44c-4da8-a08b-2bcb89426259.
CloudWatch REPORT: Duration 829.23 ms; Init Duration 847.84 ms; Billed Duration 1678 ms; Max Memory Used 117 MB.
Client end-to-end: 2221.99 ms. This single cold observation is not an average or steady-state performance claim.
Ignored `test-output/` holds deployment metadata, summary, and returned JSON, without credentials or signed authorization headers.

No IAM expansion, Load/Query/database deployment, commit, or push occurred in this milestone.
