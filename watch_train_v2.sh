#!/bin/bash
# Theo doi train v2 xong -> tu chay Track B pre-label GPU 0
while pgrep -f "train_military_yolo" > /dev/null; do sleep 60; done
sleep 10
CUDA_VISIBLE_DEVICES=0 .venv/bin/python dataset_prep/extract_and_prelabel_uav.py \
  --video assets/k2-h264/9uy2KpKj0t8.mp4 --tag k2-9uy2KpKj0t8 \
  --video assets/k2-h264/bHQpTzHwHzk.mp4 --tag k2-bHQpTzHwHzk \
  --video assets/k2-h264/H7CYWAvnu1M.mp4 --tag k2-H7CYWAvnu1M \
  --video assets/k2-h264/Q6250iCmp0w.mp4 --tag k2-Q6250iCmp0w \
  --video assets/k2-h264/qV4iMDlwW-c.mp4 --tag k2-qV4iMDlwW-c \
  --video assets/k2-h264/tuuXo2mwowI.mp4 --tag k2-tuuXo2mwowI \
  --video assets/k2-h264/WDHQwzo4EU.mp4 --tag k2-WDHQwzo4EU \
  --video assets/k2-h264/wWPrmE-6mKM.mp4 --tag k2-wWPrmE-6mKM \
  --video assets/k2-h264/yeqnPhg0ovU.mp4 --tag k2-yeqnPhg0ovU \
  --combat-remap-person-to-soldier --zip >> prelabel-track-b.log 2>&1
echo "Track B DONE" >> prelabel-track-b.log
