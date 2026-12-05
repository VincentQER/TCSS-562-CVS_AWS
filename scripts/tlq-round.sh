#!/usr/bin/env bash
# Single synchronous round entry, local or Ohio v2. A retained lock requires manual failure reconciliation.
set +x
set -Eeuo pipefail
script_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
project_dir=$(cd -- "$script_dir/.." && pwd)
if [[ "${1:-}" == "--help" ]]; then
  printf '%s\n' 'Usage: bash scripts/tlq-round.sh --local-db-user USER --csv FILE --auth none --transform-url LOOPBACK_URL --load-url LOOPBACK_URL --query-url LOOPBACK_URL [client options]'
  printf '%s\n' 'Ohio v2: --prepare-url URL --auth aws-iam --profile tcss562-dev --region us-east-2 (omit --local-db-user).'
  printf '%s\n' 'Rebuilds only tcss562_round_it.payments_raw and loaded_destination_objects on 127.0.0.1:3306.'
  printf '%s\n' 'Local mode prompts for a password. Ohio mode uses IAM-signed URLs and a dedicated server-side preparation secret. Keep one entry running until completion.'
  exit 0
fi
lock_dir="$project_dir/.local-round.lock"
if ! mkdir -- "$lock_dir" 2>/dev/null; then
  printf '%s\n' 'Another round is active or a previous round requires reconciliation. Inspect .local-round.lock before proceeding.' >&2
  exit 1
fi
finish() {
  local code=$?
  trap - EXIT
  if ((code == 0)); then
    rmdir -- "$lock_dir"
  else
    printf '%s\n' 'Round stopped. Lock retained; reconcile requests and database state before manually removing .local-round.lock.' >&2
  fi
  exit "$code"
}
trap finish EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
TLQ_ROUND_ENTRY=1 bash "$script_dir/tlq-sync.sh" --round-mode --output-root "$project_dir/test-output/round-runs" "$@"
