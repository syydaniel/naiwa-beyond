#!/bin/zsh
# Act 3 animatic runner: one Blender process per shot (a GPU fault only loses that shot's current frame), resumes
# from existing frames, retries twice (second retry without persistent data). Usage: anim_runner.sh "A3,A4,..." STEP
cd ~/Movies/NAIWA_BEYOND
B=/Applications/Blender.app/Contents/MacOS/Blender
for id in ${(s:,:)1}; do
  for attempt in 1 2 3; do
    P=1; [ $attempt -eq 3 ] && P=0
    ONLY=$id PCT=${PCT:-40} SPP=${SPP:-8} STEP=${2:-6} PERSIST=$P $B -b blend/a3_bay.blend --python src/bay/b40_animatic.py > work/bay/anim/log_$id.txt 2>&1
    if grep -q "^ANIM $id" work/bay/anim/log_$id.txt; then echo "$(date +%H:%M:%S) $id done (attempt $attempt)" >> work/bay/anim/runner.log; break; fi
    echo "$(date +%H:%M:%S) $id failed attempt $attempt" >> work/bay/anim/runner.log
  done
done
echo "$(date +%H:%M:%S) ALL DONE" >> work/bay/anim/runner.log
