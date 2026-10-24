# Render wrapper used for the final frames (originally a temporary script).
cd ~/Movies/NAIWA_BEYOND
SP=${TMPDIR:-/tmp}
# static cockpit sky with the band
MODE=equi W=16384 H=8192 SS=1 LC=9 AZ=180 ELEV=3 FAR_GAIN=10.0 SKY_NEAR=tex/sky_home_mw.npy SKY_FAR=tex/sky_far_bh.npy OUT=$SP/wh_equi16.npy python3 src/wh_trace.py
python3 -c "
import numpy as np
a=np.load('$SP/wh_equi16.npy').astype(np.float16); np.save('tex/sky_cockpit_wh.npy', a)"
rm -f $SP/wh_equi16.npy
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup -P src/npy2exr.py -- tex/sky_cockpit_wh.npy tex/sky_cockpit_wh.exr
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup -P src/npy2exr.py -- tex/sky_home_mw.npy tex/sky_home_mw.exr
# far side and the living window
rm -f tex/far_seq/*.npy tex/wh_patch/*
python3 src/far_seq.py
F0=1189 F1=1254 python3 src/wh_patch_seq.py > /tmp/patch_a.log 2>&1 &
F0=1255 F1=1320 python3 src/wh_patch_seq.py > /tmp/patch_b.log 2>&1 &
F0=1321 F1=1386 python3 src/wh_patch_seq.py > /tmp/patch_c.log 2>&1 &
F0=1387 F1=1452 python3 src/wh_patch_seq.py > /tmp/patch_d.log 2>&1 &
wait
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup -P src/npy2exr_batch.py -- tex/wh_patch
rm -f tex/wh_patch/*.npy
echo done > /tmp/sky_chain_done.txt
