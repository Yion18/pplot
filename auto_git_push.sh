#!/bin/bash
cd /home/yion/Documents/Code/Github/Common
git add .
git commit -m "Auto save $(date '+%Y-%m-%d %H:%M:%S')" || true
git push origin main