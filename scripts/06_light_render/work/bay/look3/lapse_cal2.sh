#!/bin/zsh
# dense exposure calibration of the time-lapses (no ramp, biases 0); saves at -2 .. +6 EV per render (no re-render)
cd ~/Movies/NAIWA_BEYOND
( while [ -f work/bay/look3/.running_cal2 ]; do touch .claude_active; date +%s > .heartbeat; sleep 120; done ) &
touch work/bay/look3/.running_cal2
ONLY=C3,E1,G1 PICKF="$(cat work/bay/look3/cal2_pick.txt)" LAPSE_CURVE=0 \
  LOOK3_PATCH="{'G1': {'ev_day': 0.0, 'ev_night': 0.0}, 'E1': {'ev_day': 0.0, 'ev_night': 0.0}, 'C3': {'ev_day': 0.0, 'ev_night': 0.0}}" \
  LOOKVAR="AgX - Punchy:-2,AgX - Punchy:-1,AgX - Punchy:1,AgX - Punchy:2,AgX - Punchy:3,AgX - Punchy:4,AgX - Punchy:5,AgX - Punchy:6" \
  OUTD=work/bay/look3/cal2 PCT=25 SPP=8 ADAPT=0.01 STEP=1 PERSIST=0 WIND=auto \
  /Applications/Blender.app/Contents/MacOS/Blender -b blend/a3_bay.blend --python src/bay/b40_animatic.py > work/bay/look3/cal2.log 2>&1
python3 work/bay/look3/lapse_cal2.py > work/bay/look3/lapse_cal2.txt 2>&1
echo "$(date +%H:%M:%S) CAL2 END" >> work/bay/look3/runs.log
rm -f work/bay/look3/.running_cal2
