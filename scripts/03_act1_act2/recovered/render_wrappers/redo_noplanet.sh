# Render wrapper used for the final frames (originally a temporary script).
cd ~/Movies/NAIWA_BEYOND
B=/Applications/Blender.app/Contents/MacOS/Blender
SET='import bpy; s=bpy.context.scene; s.render.resolution_percentage=100; s.eevee.taa_render_samples=64; s.render.image_settings.file_format="PNG"; s.render.image_settings.color_depth="8"; s.render.image_settings.compression=15; s.render.use_overwrite=False; s.render.use_placeholder=True'
# cockpit: 7c (shot index 2) + empty shots X1 (0) and X5 (4)
for k in 0 1; do RANGE=1201-1440 SHOTS=2 HANDLE=12 $B -b blend/naiwa_beyond.blend -S Cockpit --python src/render_hooks.py --python-expr "$SET" --python src/render_shots_cockpit.py > /tmp/np_c$k.log 2>&1 & sleep 6; done
EXTRA=frames/v4/A2/broll_s7.json SHOTS=0,4 $B -b blend/naiwa_beyond.blend -S Cockpit --python src/render_hooks.py --python-expr "$SET" --python src/render_shots_cockpit.py > /tmp/np_x0.log 2>&1 & sleep 6
EXTRA=frames/v4/A2/broll_s7.json SHOTS=4,0 $B -b blend/naiwa_beyond.blend -S Cockpit --python src/render_hooks.py --python-expr "$SET" --python src/render_shots_cockpit.py > /tmp/np_x1.log 2>&1 &
# 8a: plates without the planet, then the ship layer
python3 src/plates_8a.py
$B -b --factory-startup -P src/npy2exr_batch.py -- frames/v4/A2/8a_plate > /dev/null 2>&1
rm -f frames/v4/A2/8a_plate/p_*.npy
SETA='import bpy; s=bpy.context.scene; s.render.resolution_percentage=100; s.eevee.taa_render_samples=64; s.render.image_settings.file_format="PNG"; s.render.image_settings.color_mode="RGB"; s.render.image_settings.color_depth="8"; s.render.image_settings.compression=15; s.render.use_overwrite=False; s.render.use_placeholder=True; s.render.filepath="$HOME/Movies/NAIWA_BEYOND/frames/v4/A2/1441_AP_Cam/f_"'
for k in 0 1 2; do $B -b blend/naiwa_beyond.blend -S Approach --python-expr "$SETA" -a > /tmp/np_a$k.log 2>&1 & sleep 8; done
wait
find frames/v4/A2 -name "f_*.png" -size 0 -print -delete
echo done > /tmp/redo_noplanet_done.txt
