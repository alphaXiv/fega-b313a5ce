#!/usr/bin/env bash
set -euo pipefail

exec bash scripts/orx_ravel_reproduce.sh

shard_index="${JOB_COMPLETION_INDEX:-0}"
shard_count="${ORX_SHARD_COUNT:-16}"
shared_run_dir="${ORX_SHARED_RUN_DIR:-/tmp/fega-orx-run}"
shard_dir="${shared_run_dir}/shard-${shard_index}"
status_dir="${shared_run_dir}/status"
summary_dir="${shared_run_dir}/summaries"
log_dir="${shared_run_dir}/logs"

mkdir -p "${shard_dir}" "${status_dir}" "${summary_dir}" "${log_dir}"

export UV_CACHE_DIR="${ORX_CACHE_ROOT:-/tmp/fega-cache}/uv"
export HF_HOME="${ORX_CACHE_ROOT:-/tmp/fega-cache}/huggingface"
export HF_HUB_CACHE="${HF_HOME}/hub"
export NLTK_DATA="${shard_dir}/nltk"
export MPLCONFIGDIR="${shard_dir}/matplotlib"
export XDG_CACHE_HOME="${shard_dir}/xdg"
export TOKENIZERS_PARALLELISM=false
mkdir -p \
  "${UV_CACHE_DIR}" \
  "${HF_HUB_CACHE}" \
  "${NLTK_DATA}" \
  "${MPLCONFIGDIR}" \
  "${XDG_CACHE_HOME}"

data_root="${shard_dir}/data"
result_root="${shard_dir}/results"
discovery_root="${shard_dir}/discovery"
download_saes_dir="${shard_dir}/downloaded_saes"
shard_log="${log_dir}/shard-${shard_index}.log"
shard_summary="${summary_dir}/shard-${shard_index}.json"

echo "FEGA_ORX_SHARD_START index=${shard_index} seed=${shard_index} count=${shard_count}"
echo "FEGA_ORX_CONFIG examples=512 families=64 queries_per_family=8 tasks=lsc saes=relu,topk,matryoshka_topk geometry_profile=paper random_trials=10"
nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv,noheader || true

set +e
bash -c '
  set -euo pipefail
  uv sync --frozen --python 3.10.19
  uv run --frozen python -m nltk.downloader -d "${NLTK_DATA}" brown
  uv run --frozen python scripts/bootstrap/install_vmf_spherecluster_patch.py
  uv run --frozen python scripts/bootstrap/install_vmf_spherecluster_patch.py --check
  SMOKE_SEED="${JOB_COMPLETION_INDEX:-0}" \
  SMOKE_EXAMPLES=512 \
  SMOKE_FAMILIES=64 \
  SMOKE_GEOMETRY_FEATURES=16 \
  SMOKE_RANDOM_TRIALS=10 \
  SMOKE_DISCOVERY_BATCH_SIZE=32 \
  SMOKE_ABLATION_BATCH_SIZE=32 \
  TASKS=lsc \
  SMOKE_DATA_ROOT="'"${data_root}"'" \
  RESULT_ROOT="'"${result_root}"'" \
  DISCOVERY_ROOT="'"${discovery_root}"'" \
  DOWNLOAD_SAES_DIR="'"${download_saes_dir}"'" \
  DEVICE=cuda:0 \
    uv run --frozen bash external/sae_bench/evals/icl_features/scripts/run_saebench_gemma2b_width2pow16_smoke_test.sh
  uv run --frozen python scripts/summarize_orx_smoke.py \
    --seed "${JOB_COMPLETION_INDEX:-0}" \
    --result-root "'"${result_root}"'" \
    --discovery-root "'"${discovery_root}"'" \
    --output "'"${shard_summary}"'"
' > >(tee "${shard_log}") 2>&1
shard_rc=$?
set -e

if [[ "${shard_rc}" -ne 0 ]]; then
  python - "${shard_index}" "${shard_rc}" "${shard_summary}" <<'PY'
import json
import pathlib
import sys

index, return_code, output = sys.argv[1:]
pathlib.Path(output).write_text(
    json.dumps(
        {
            "seed": int(index),
            "status": "failed",
            "return_code": int(return_code),
        },
        sort_keys=True,
    )
    + "\n",
    encoding="utf-8",
)
PY
fi

status_tmp="${status_dir}/.${shard_index}.$$"
printf '%s\n' "${shard_rc}" > "${status_tmp}"
mv "${status_tmp}" "${status_dir}/${shard_index}"
echo "FEGA_ORX_SHARD_END index=${shard_index} rc=${shard_rc}"

# Non-leader shards report through the RWX volume. Keeping them successful lets
# the leader print a complete diagnostic even if a scientific shard failed.
if [[ "${shard_index}" != "0" ]]; then
  exit 0
fi

wait_seconds=64800
start_seconds="${SECONDS}"
while true; do
  completed="$(find "${status_dir}" -maxdepth 1 -type f | wc -l | tr -d " ")"
  if [[ "${completed}" -ge "${shard_count}" ]]; then
    break
  fi
  if (( SECONDS - start_seconds >= wait_seconds )); then
    echo "Timed out waiting for shard statuses: ${completed}/${shard_count}" >&2
    exit 1
  fi
  echo "FEGA_ORX_WAIT completed=${completed}/${shard_count}"
  sleep 20
done

aggregate_rc=0
echo "FEGA_ORX_AGGREGATE_BEGIN"
for ((index = 0; index < shard_count; index++)); do
  rc="$(cat "${status_dir}/${index}")"
  if [[ "${rc}" != "0" ]]; then
    aggregate_rc=1
  fi
  cat "${summary_dir}/shard-${index}.json"
done
passed="$(awk '$1 == 0 {count++} END {print count+0}' "${status_dir}"/*)"
echo "FEGA_ORX_AGGREGATE passed=${passed} total=${shard_count} status=$([[ "${aggregate_rc}" == "0" ]] && echo passed || echo failed)"
echo "FEGA_ORX_AGGREGATE_END"

if [[ "${aggregate_rc}" -ne 0 ]]; then
  echo "Failure tails follow."
  for ((index = 0; index < shard_count; index++)); do
    if [[ "$(cat "${status_dir}/${index}")" != "0" ]]; then
      echo "FEGA_ORX_FAILURE_TAIL shard=${index}"
      tail -n 80 "${log_dir}/shard-${index}.log"
    fi
  done
fi
exit "${aggregate_rc}"
