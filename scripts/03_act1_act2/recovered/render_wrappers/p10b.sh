# Render wrapper used for the final frames (originally a temporary script).
cd ~/Movies/NAIWA_BEYOND
OUTDIR=frames/v4/A2/10b_bh_v2 STARS=tex/sky_far_mw.npy JOBS=6 python3 src/bh_seq.py 10b_bh 1833 1984
for f in frames/v4/A2/10b_bh_v2/p_*.npy; do :; done
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup -P src/npy2exr_batch.py -- frames/v4/A2/10b_bh_v2
echo done > /tmp/p10b_done.txt
