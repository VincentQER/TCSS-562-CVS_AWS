"""Read local saved progress only; never calls AWS or prints business records."""
import json
from execute_rds_100k import OUT

files = list(OUT.glob('first-RDS-100K/runs/run-*/metrics.jsonl'))
rows = []
if files:
    for line in files[0].read_text(encoding='utf-8').splitlines():
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError:
            # Concurrent append may leave a partial final line. This observation
            # is not a correctness check; the completed verifier parses strictly.
            pass
print('Load batches passed:', sum(r.get('stage') == 'load' and r.get('status') == 'PASSED' for r in rows),
      '/ 500; failed steps:', sum(r.get('status') == 'FAILED' for r in rows),
      '; STOP:', (OUT / 'STOP.json').exists(), '; complete:', (OUT / 'execution-summary.json').exists())
