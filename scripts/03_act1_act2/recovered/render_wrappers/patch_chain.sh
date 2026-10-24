# Render wrapper used for the final frames (originally a temporary script).
cd ~/Movies/NAIWA_BEYOND
while pgrep -f "src/far_seq.py" >/dev/null; do sleep 10; done
F0=1189 F1=1254 python3 src/wh_patch_seq.py > /tmp/patch_a.log 2>&1 &
F0=1255 F1=1320 python3 src/wh_patch_seq.py > /tmp/patch_b.log 2>&1 &
F0=1321 F1=1386 python3 src/wh_patch_seq.py > /tmp/patch_c.log 2>&1 &
F0=1387 F1=1452 python3 src/wh_patch_seq.py > /tmp/patch_d.log 2>&1 &
wait
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup -P src/npy2exr_batch.py -- tex/wh_patch > /tmp/patch_exr.log 2>&1
ls tex/wh_patch/*.exr | wc -l > /tmp/patch_done.txt
