#!/bin/zsh
# overnight chain: wait for the main animatic queue -> redo queue -> Act 3 audio -> full rough cut
cd ~/Movies/NAIWA_BEYOND
while ! grep -q "ALL DONE" work/bay/anim/runner.log 2>/dev/null; do sleep 60; date +%s > .heartbeat; done
cp work/bay/anim/runner.log work/bay/anim/runner_main.log
src/bay/anim_runner.sh "$(cat work/bay/anim/_redo.txt)" 6
python3 src/bay/a3_audio.py > work/bay/anim/audio.log 2>&1
python3 src/bay/full_cut.py > work/bay/anim/full_cut.log 2>&1
echo "$(date +%H:%M:%S) PIPELINE DONE" >> work/bay/anim/runner.log
