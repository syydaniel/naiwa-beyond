#!/bin/zsh
# Act 1 with the moving storm wall (src/a12/s_storm_flow.py animates the still backdrop plates). Every shot that shows
# the wall is rendered (cut frames only) into frames/v6/A1 with its own PRE scripts + the storm flow; the departure
# goes through render_depart.py. Skipped: 12 seed macro, 18 eye, 21 sky (other plate), 00/01 (not in the cut).
# Resume-safe (RESUME=1). Then the frame set (act1_v9_frames.py) and the Act 1 preview. Log work/a12/act1_storm.log.
cd ~/Movies/NAIWA_BEYOND
B=/Applications/Blender.app/Contents/MacOS/Blender
LOG=work/a12/act1_storm.log
echo "$(date +%H:%M:%S) start" >> $LOG
PRE=src/a12/s_storm_flow.py SHOTS=2,3,5,6,7,9,10,11,13,14,15,17,19,20 HANDLE=0 ACT1_OUT=frames/v6/A1 RESUME=1 nice -n 5 $B -b blend/a12_work.blend --python src/render_hooks.py --python src/a12/render_a1.py > work/a12/act1_storm_main.log 2>&1
echo "$(date +%H:%M:%S) main shots done" >> $LOG
PRE="src/a12/s_lastpuddle.py;src/a12/s_storm_flow.py" SHOTS=4 HANDLE=0 ACT1_OUT=frames/v6/A1 RESUME=1 nice -n 5 $B -b blend/a12_work.blend --python src/render_hooks.py --python src/a12/render_a1.py > work/a12/act1_storm_04.log 2>&1
PRE="src/a12/s_lastseed.py;src/a12/s_storm_flow.py" SHOTS=8 HANDLE=0 ACT1_OUT=frames/v6/A1 RESUME=1 nice -n 5 $B -b blend/a12_work.blend --python src/render_hooks.py --python src/a12/render_a1.py > work/a12/act1_storm_08.log 2>&1
echo "$(date +%H:%M:%S) 04 / 08 done" >> $LOG
STORMFLOW=1 DEP_F0=677 DEP_STOP=724 DEP_BACK=22 DEP_FRAMES="665-760" PCT=100 RESUME=1 OUTD=~/Movies/NAIWA_BEYOND/frames/v6/A1/16b_CAM_S05a_depart nice -n 5 $B -b blend/a12_work.blend --python src/render_hooks.py --python src/a12/render_depart.py > work/a12/act1_storm_depart.log 2>&1
echo "$(date +%H:%M:%S) departure done" >> $LOG
python3 src/a12/act1_v9_frames.py >> $LOG 2>&1
ACT1_FRAMES=~/Movies/NAIWA_BEYOND/frames/v5/A1_edit ACT1_EDIT_DIR=~/Movies/NAIWA_BEYOND/work/a12/act1_seq_v9e OUT=~/Movies/NAIWA_BEYOND/previews/奶蛙彼岸_第一幕_预览v9e.mp4 python3 src/assemble_act1_v4.py >> $LOG 2>&1
echo "$(date +%H:%M:%S) ACT1 STORM DONE (previews/奶蛙彼岸_第一幕_预览v9e.mp4)" >> $LOG
