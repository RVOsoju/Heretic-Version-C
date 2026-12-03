#!/bin/bash
# Supervisor: train yolo26s-6c then yolo11s-6c on GPU 0,2 (batch 128, ~90% util).
# Runs each model SEQUENTIALLY on both GPUs (faster than 1-GPU-per-model).
# Auto-fallback to GPU 0 (batch 64) if GPU 2 is taken by a foreign process
# or the training crashes (OOM / killed). Never touches GPU 1 (busy, other user).
# Logs: weights/train-6c-logs/
set -u
cd "/home/htsc/dev/sondnc/Heretic Version C" || exit 1
PY=.venv/bin/python
DATA=dataset/heretic-6c/heretic-6c.yaml
EP=100
LOGDIR=weights/train-6c-logs
mkdir -p "$LOGDIR"
SUP="$LOGDIR/supervisor.log"
OUR_PID=""

log() { echo "[$(date '+%m-%d %H:%M:%S')] $*" | tee -a "$SUP"; }

# True if a compute app on GPU 2 uses >500MB and is NOT our own training PID.
gpu2_foreign() {
  local pid mem
  while IFS=',' read -r pid mem _; do
    pid="$(echo "$pid" | tr -d ' ')"
    mem="$(echo "$mem" | tr -d ' MB')"
    [ -z "$pid" ] && continue
    if [ "$pid" != "$OUR_PID" ] && [ "${mem:-0}" -gt 500 ] 2>/dev/null; then
      return 0
    fi
  done < <(nvidia-smi --query-compute-apps=pid,used_memory --format=csv,noheader -i 2 2>/dev/null)
  return 1
}

# Train one model: try GPU 0,2 (batch 128); on foreign-GPU2 / crash -> GPU 0 (batch 64).
train_one() {
  local base="$1" name="$2"
  local mode="0,2" batch=128 attempt=0 rc=0
  while [ "$attempt" -lt 2 ]; do
    attempt=$((attempt+1))
    log "START $name device=$mode batch=$batch attempt=$attempt"
    $PY train_military_yolo.py --base "$base" --data "$DATA" --epochs "$EP" \
      --batch "$batch" --workers 8 --device "$mode" --name "$name" \
      > "$LOGDIR/$name-attempt$attempt.log" 2>&1 &
    OUR_PID=$!
    while kill -0 "$OUR_PID" 2>/dev/null; do
      sleep 30
      if [ "$mode" = "0,2" ] && gpu2_foreign; then
        log "GPU2 foreign detected on $name (our pid $OUR_PID) -> kill + fallback GPU 0"
        kill "$OUR_PID" 2>/dev/null
        break
      fi
    done
    wait "$OUR_PID" 2>/dev/null
    rc=$?
    OUR_PID=""
    if [ "$rc" -eq 0 ]; then
      log "DONE $name device=$mode (rc=0)"
      return 0
    fi
    if [ "$mode" = "0,2" ]; then
      log "$name rc=$rc on 0,2 -> fallback GPU 0 (batch 64)"
      mode="0"; batch=64
    else
      log "FAILED $name on GPU 0 (rc=$rc) — see $LOGDIR/$name-attempt$attempt.log"
      return 1
    fi
  done
  return 1
}

log "=== SUPERVISOR START (6c: yolo26s + yolo11s, GPU 0,2, EP=$EP) ==="
train_one "yolo26s.pt" "yolo26s-military-6c"
train_one "yolo11s.pt" "yolo11s-military-6c"
log "=== SUPERVISOR DONE ==="
