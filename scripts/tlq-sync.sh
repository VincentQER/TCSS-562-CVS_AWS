#!/usr/bin/env bash
# Windows Git Bash / Bash client. Credentials never enter the shell.
set +x
set -Eeuo pipefail

script_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
project_dir=$(cd -- "$script_dir/.." && pwd)
python_cmd=${TLQ_PYTHON:-python}
java_cmd=${TLQ_JAVA:-java}
csv_file= query_file= transform_url= load_url= query_url=
profile= region= transform_region= load_region= query_region=
round_mode=false
local_db_user=
prepare_url= prepare_region=
database_profile=aurora-v2
rds_target_file= rds_settings_file=
auth=aws-iam
batch_size=200
timeout=60
output_root="$project_dir/test-output/runs"
jar_file="$project_dir/target/client-sync-tlq.jar"

usage() {
  cat <<'HELP'
Usage: bash scripts/tlq-sync.sh --csv FILE --transform-url URL --load-url URL --query-url URL
  [--query-file JSON_FILE] [--batch-size 200] [--output-root DIR] [--jar FILE]
  [--auth aws-iam|none] [--profile NAME] [--region REGION]
  [--transform-region REGION] [--load-region REGION] [--query-region REGION]
  [--timeout-seconds 60]
  [--database-profile aurora-v2|rds-mysql-v1 --rds-target-file FILE --rds-settings-file FILE]
aws-iam requires an explicit profile and a signing region for every endpoint.
none is only for local loopback HTTP testing. No automatic request retries.
Environment: TLQ_PYTHON and TLQ_JAVA choose executables; never provide credentials here.
HELP
}
while (($#)); do
  case "$1" in
    --help|-h) usage; exit 0 ;;
    --round-mode) round_mode=true; shift ;;
    --csv|--query-file|--transform-url|--load-url|--query-url|--profile|--region|--transform-region|--load-region|--query-region|--auth|--batch-size|--timeout-seconds|--output-root|--jar|--local-db-user|--prepare-url|--prepare-region|--database-profile|--rds-target-file|--rds-settings-file)
      if (($# < 2)); then usage >&2; exit 2; fi
      case "$1" in
        --csv) csv_file=$2 ;; --query-file) query_file=$2 ;;
        --transform-url) transform_url=$2 ;; --load-url) load_url=$2 ;; --query-url) query_url=$2 ;;
        --database-profile) database_profile=$2 ;; --rds-target-file) rds_target_file=$2 ;; --rds-settings-file) rds_settings_file=$2 ;;
        --prepare-url) prepare_url=$2 ;; --prepare-region) prepare_region=$2 ;;
        --profile) profile=$2 ;; --region) region=$2 ;;
        --transform-region) transform_region=$2 ;; --load-region) load_region=$2 ;; --query-region) query_region=$2 ;;
        --auth) auth=$2 ;; --batch-size) batch_size=$2 ;; --timeout-seconds) timeout=$2 ;;
        --output-root) output_root=$2 ;; --jar) jar_file=$2 ;; --local-db-user) local_db_user=$2 ;;
      esac
      shift 2 ;;
    *) printf 'Unknown option: %s\n' "$1" >&2; usage >&2; exit 2 ;;
  esac
done

if [[ "$database_profile" != "aurora-v2" ]] && ! $round_mode; then
  printf '%s\n' 'RDS profile requires the locked round entry.' >&2
  exit 2
fi
if $round_mode; then
  [[ "${TLQ_ROUND_ENTRY:-}" == "1" ]] || { printf 'Use scripts/tlq-round.sh.\n' >&2; exit 2; }
  if [[ -n "$prepare_url" ]]; then
    [[ -z "$local_db_user" ]] || { printf 'HTTP preparation obtains credentials server-side; omit --local-db-user.\n' >&2; exit 2; }
  else
    [[ -n "$local_db_user" ]] || { printf 'Local preparation requires --local-db-user.\n' >&2; exit 2; }
  fi
fi

# Normalize only filesystem arguments for native Python/Java on Windows.
native_path() {
  if command -v cygpath >/dev/null 2>&1; then cygpath -am -- "$1"; else printf '%s\n' "$1"; fi
}
helper=$(native_path "$script_dir/tlq_client.py")
output_root=$(native_path "$output_root")
jar_file=$(native_path "$jar_file")
if [[ -n "$csv_file" ]]; then csv_file=$(native_path "$csv_file"); fi
if [[ -n "$query_file" ]]; then query_file=$(native_path "$query_file"); fi
if [[ -n "$rds_target_file" ]]; then rds_target_file=$(native_path "$rds_target_file"); fi
if [[ -n "$rds_settings_file" ]]; then rds_settings_file=$(native_path "$rds_settings_file"); fi

run_dir=$("$python_cmd" "$helper" init --output-root "$output_root")
run_dir=${run_dir%$'\r'}
finish() {
  local exit_code=$?
  trap - EXIT
  "$python_cmd" "$helper" finalize --run-dir "$run_dir" --exit-code "$exit_code" || exit_code=1
  printf 'Run artifacts: %s\n' "$run_dir"
  exit "$exit_code"
}
trap finish EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

round_options=()
if $round_mode; then round_options+=(--database-profile "$database_profile" --rds-target-file "$rds_target_file" --rds-settings-file "$rds_settings_file" --round-mode --prepare-url "$prepare_url" --prepare-region "${prepare_region:-$region}"); fi
"$python_cmd" "$helper" prepare "${round_options[@]}" --run-dir "$run_dir" --csv "$csv_file" --jar "$jar_file" \
  --java "$java_cmd" --query-file "$query_file" --batch-size "$batch_size" --timeout "$timeout" \
  --auth "$auth" --profile "$profile" \
  --transform-url "$transform_url" --load-url "$load_url" --query-url "$query_url" \
  --transform-region "${transform_region:-$region}" --load-region "${load_region:-$region}" --query-region "${query_region:-$region}"
"$python_cmd" "$helper" batch --run-dir "$run_dir"

if $round_mode; then
  "$python_cmd" "$helper" round-clock --run-dir "$run_dir" --boundary preparation-start
  if [[ -n "$prepare_url" ]]; then
    "$python_cmd" "$helper" request --run-dir "$run_dir" --stage prepare-round --input "$run_dir/prepare-round-request.json"
  else
    "$java_cmd" -cp "$jar_file" edu.uw.tcss562.tlq.LocalRoundPrepareMain "$run_dir/preparation.json" "$local_db_user"
  fi
  "$python_cmd" "$helper" round-clock --run-dir "$run_dir" --boundary tlq-start
fi

while IFS=$'\t' read -r index count csv_name expected_name; do
  [[ -n "$index" ]] || continue
  "$python_cmd" "$helper" request --run-dir "$run_dir" --stage transform --batch-index "$index" --expected-count "$count" \
    --input "$run_dir/batches/$csv_name" --expected "$run_dir/batches/$expected_name"
  "$python_cmd" "$helper" request --run-dir "$run_dir" --stage load --batch-index "$index" --expected-count "$count" \
    --input "$run_dir/responses/batch-$(printf '%06d' "$index")-transform.json"
done < "$run_dir/batches.tsv"

# The helper also independently verifies all manifest batches have matching Load acknowledgements.
if $round_mode; then
  for query in overall state hospital; do
    "$python_cmd" "$helper" request --run-dir "$run_dir" --stage query --query-name "$query" --input "$run_dir/query-$query-request.json"
  done
  "$python_cmd" "$helper" round-clock --run-dir "$run_dir" --boundary tlq-end
else
  "$python_cmd" "$helper" request --run-dir "$run_dir" --stage query --input "$run_dir/query-request.json"
fi
