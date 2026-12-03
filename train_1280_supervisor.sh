#!/bin/bash
# Supervisor: train yolo26s-military-6c-1280 on GPU 0,2 (imgsz 1280, batch 32).
# 1280 = 4x the pixels of 640, so batch is far smaller than the 640 run (128).
# Auto-fallback to GPU 0 (batch 24) if GPU 2 is taken by a foreign process
# or the training crashes (OOM / killed). Never touches GPU 1 (busy, other user).
# Logs: weights/train-6c-logs/
set -u
cd "/home/htsc/dev/sondnc/Heretic Version C" || exit 1
PY=.venv/bin/python
DATA=dataset/heretic-6c/heretic-6c.yaml
LOGDIR=weights/train-6c-logs
SUP="$LOGDIR/supervisor-1280.log"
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

train_one() {
  local mode="0,2" batch=32 attempt=0 rc=0
  while [ "$attempt" -lt 2 ]; do
    attempt=$((attempt+1))
    log "START 1280 device=$mode batch=$batch attempt=$attempt"
    $PY train_military_yolo.py --base yolo26s.pt --data "$DATA" --epochs 100 \
      --batch "$batch" --workers 8 --device "$mode" --imgsz 1280 \
      --name yolo26s-military-6c-1280 \
      > "$LOGDIR/yolo26s-6c-1280-attempt$attempt.log" 2>&1 &
    OUR_PID=$!
    while kill -0 "$OUR_PID" 2>/dev/null; do
      sleep 30
      if [ "$mode" = "0,2" ] && gpu2_foreign; then
        log "GPU2 foreign on 1280 (our pid $OUR_PID) -> kill + fallback GPU 0"
        kill "$OUR_PID" 2>/dev/null
        break
      fi
    done
    wait "$OUR_PID" 2>/dev/null
    rc=$?
    OUR_PID=""
    if [ "$rc" -eq 0 ]; then
      log "DONE 1280 device=$mode (rc=0)"
      return 0
    fi
    if [ "$mode" = "0,2" ]; then
      log "1280 rc=$rc on 0,2 -> fallback GPU 0 (batch 24)"
      mode="0"; batch=24
    else
      log "FAILED 1280 on GPU 0 (rc=$rc) — see $LOGDIR/yolo26s-6c-1280-attempt$attempt.log"
      return 1
    fi
  done
  return 1
}

log "=== SUPERVISOR-1280 START (26s-6c @1280, GPU 0,2) ==="
train_one
log "=== SUPERVISOR-1280 DONE ==="
