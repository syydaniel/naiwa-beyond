#!/bin/zsh
# lookdev pass: one frame (several for time-lapses) of every Act 3 shot in the cut with look_v3, 50 %, 16 spp, particles ON
cd ~/Movies/NAIWA_BEYOND
TAG=${1:-ld1}; PK=$(cat work/bay/look3/${PICKFILE:-ld1_pick.txt}); ONLYS=$(echo $PK | tr ',' '\n' | cut -d: -f1 | tr '\n' ',' | sed 's/,$//')
( while [ -f work/bay/look3/.running_$TAG ]; do touch .claude_active; date +%s > .heartbeat; sleep 120; done ) &
touch work/bay/look3/.running_$TAG
echo "$(date +%H:%M:%S) START $TAG" >> work/bay/look3/runs.log
ONLY=$ONLYS PICKF=$PK OUTD=work/bay/look3/$TAG PCT=${PCT:-50} SPP=${SPP:-16} ADAPT=0.01 STEP=1 PERSIST=1 WIND=auto LOOKVAR="None:0" \
  /Applications/Blender.app/Contents/MacOS/Blender -b blend/a3_bay.blend --python src/bay/b40_animatic.py > work/bay/look3/$TAG.log 2>&1
echo "$(date +%H:%M:%S) END $TAG: $(ls work/bay/look3/$TAG/*/*.png 2>/dev/null | wc -l | tr -d ' ') frames" >> work/bay/look3/runs.log
rm -f work/bay/look3/.running_$TAG
