#!/usr/bin/env bash
set -euo pipefail

shard_index="${JOB_COMPLETION_INDEX:-0}"
shard_count="${ORX_SHARD_COUNT:-16}"
shared_run_dir="${ORX_SHARED_RUN_DIR:-/tmp/fega-orx-run}"
status_dir="${shared_run_dir}/status"
summary_dir="${shared_run_dir}/summaries"
log_dir="${shared_run_dir}/logs"

# Terminal evidence from earlier nodes is retained by orx logs. Their persistent
# FEGA tensors are much larger than the summaries and exhaust the shared PVC, so
# reclaim only those explicit, completed/cancelled experiment roots once.
cleanup_marker="/shared/.matryoshka-full-cleanup-v1"
if [[ "${shard_index}" == "0" ]]; then
  rm -rf \
    /shared/ravel-replicates \
    /shared/ravel-screen \
    /shared/ravel-topk-full
  touch "${cleanup_marker}"
else
  while [[ ! -f "${cleanup_marker}" ]]; do
    sleep 2
  done
fi

mkdir -p "${status_dir}" "${summary_dir}" "${log_dir}"

variant="matryoshka"
sae_location="gemma-2-2b_matryoshka_batch_top_k_width-2pow16_date-0107/resid_post_layer_12/trainer_2"

replicate_root="${ORX_RAVEL_ROOT:-/shared/ravel-matryoshka-full}/${variant}/seed-${shard_index}"
result_root="${replicate_root}/results"
data_root="${replicate_root}/data"
download_saes_dir="${replicate_root}/downloaded_saes"
shard_log="${log_dir}/shard-${shard_index}.log"
shard_summary="${summary_dir}/shard-${shard_index}.json"

export UV_CACHE_DIR="${ORX_CACHE_ROOT:-/tmp/fega-cache}/uv"
export HF_HOME="${ORX_CACHE_ROOT:-/tmp/fega-cache}/huggingface"
export HF_HUB_CACHE="${HF_HOME}/hub"
export MPLCONFIGDIR="${replicate_root}/matplotlib"
export XDG_CACHE_HOME="${replicate_root}/xdg"
export TOKENIZERS_PARALLELISM=false
mkdir -p \
  "${UV_CACHE_DIR}" \
  "${HF_HUB_CACHE}" \
  "${MPLCONFIGDIR}" \
  "${XDG_CACHE_HOME}" \
  "${result_root}" \
  "${data_root}" \
  "${download_saes_dir}"

echo "FEGA_ORX_SHARD_START index=${shard_index} seed=${shard_index} count=${shard_count}"
echo "FEGA_ORX_CONFIG task=ravel entity=city attribute=Country variant=${variant} entities=100 templates=30 pairs_per_attribute=1000 geometry_profile=paper_full"
nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv,noheader || true

set +e
bash -c '
  set -euo pipefail
  uv sync --frozen --python 3.10.19
  uv run --frozen python scripts/bootstrap/install_vmf_spherecluster_patch.py
  uv run --frozen python scripts/bootstrap/install_vmf_spherecluster_patch.py --check
  uv run --frozen python -m sae_bench.evals.icl_features.ravel_value_geometry \
    --model-name gemma-2-2b \
    --device cuda:0 \
    --result-root "'"${result_root}"'" \
    --data-root "'"${data_root}"'" \
    --source custom_repo \
    --repo-id canrager/saebench_gemma-2-2b_width-2pow16_date-0107 \
    --sae-location "'"${sae_location}"'" \
    --stages ravel fega summarize \
    --entity city \
    --attribute Country \
    --ravel-attributes Country Continent Language \
    --kept-threshold 8 \
    --kept-op ge \
    --top-n-entities 100 \
    --top-n-templates 30 \
    --num-pairs-per-attribute 1000 \
    --train-test-split 0.7 \
    --llm-batch-size 32 \
    --random-seed "'"${shard_index}"'" \
    --download-saes-dir "'"${download_saes_dir}"'" \
    --cache-dir "${HF_HOME}"
  uv run --frozen python scripts/summarize_orx_ravel.py \
    --seed "'"${shard_index}"'" \
    --variant "'"${variant}"'" \
    --result-root "'"${result_root}"'" \
    --output "'"${shard_summary}"'"
' > >(tee "${shard_log}") 2>&1
shard_rc=$?
set -e

if [[ "${shard_rc}" -ne 0 ]]; then
  python3 - "${shard_index}" "${variant}" "${shard_rc}" "${shard_summary}" <<'PY'
import json
import pathlib
import sys

index, variant, return_code, output = sys.argv[1:]
pathlib.Path(output).write_text(
    json.dumps(
        {
            "seed": int(index),
            "variant": variant,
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
      tail -n 100 "${log_dir}/shard-${index}.log"
    fi
  done
fi
exit "${aggregate_rc}"
