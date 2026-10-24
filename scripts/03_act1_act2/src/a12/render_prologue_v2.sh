#!/bin/zsh
# Prologue: the detail pass (s_pro_detail.py) + the sand pass on top of it (s_pro_sand2.py: brown dust devils,
# contrasty dust sheets, a drifting sand stream at ground level) + the moving storm wall (s_storm_flow.py), no handles
# (the edit uses 1-560 exactly), restart-safe (up to 3 attempts) -> frames/v5/PRO; then the Act 1 frame set and
# preview with the storm shots of frames/v6/A1 + this Prologue. Log work/a12/pro_v2.log ("PRO V2 DONE").
cd ~/Movies/NAIWA_BEYOND
B=/Applications/Blender.app/Contents/MacOS/Blender
LOG=work/a12/pro_v2.log
echo "$(date +%H:%M:%S) start" >> $LOG
for k in 1 2 3; do
  PRE="src/a12/s_pro_detail.py;src/a12/s_pro_sand2.py;src/a12/s_storm_flow.py" OUTDIR=frames/v5/PRO PCT=100 TAA=64 HANDLE=0 RESUME=1 nice -n 5 $B -b blend/a12_work.blend --python src/a12/render_pro.py > work/a12/pro_v2_render.log 2>&1
  n=$(ls frames/v5/PRO/*/ 2>/dev/null | grep -c png)
  echo "$(date +%H:%M:%S) attempt $k: $n frames" >> $LOG
  [ $n -ge 560 ] && break
done
python3 src/a12/act1_v9_frames.py >> $LOG 2>&1
ACT1_FRAMES=~/Movies/NAIWA_BEYOND/frames/v5/A1_edit ACT1_PRO=~/Movies/NAIWA_BEYOND/frames/v5/PRO ACT1_EDIT_DIR=~/Movies/NAIWA_BEYOND/work/a12/act1_seq_v10 OUT=~/Movies/NAIWA_BEYOND/previews/奶蛙彼岸_第一幕_预览v10.mp4 python3 src/assemble_act1_v4.py >> $LOG 2>&1
echo "$(date +%H:%M:%S) PRO V2 DONE (previews/奶蛙彼岸_第一幕_预览v10.mp4)" >> $LOG
