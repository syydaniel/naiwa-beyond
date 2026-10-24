# Render wrapper used for the final frames (originally a temporary script).
cd ~/Movies/NAIWA_BEYOND
B=/Applications/Blender.app/Contents/MacOS/Blender
SET='import bpy; s=bpy.context.scene; s.render.resolution_percentage=100; s.eevee.taa_render_samples=64; s.render.image_settings.file_format="PNG"; s.render.image_settings.color_depth="8"; s.render.image_settings.compression=15; s.render.use_overwrite=False; s.render.use_placeholder=True'
RANGE=1201-1440 SHOTS=2,3 HANDLE=12 $B -b blend/naiwa_beyond.blend -S Cockpit --python src/render_hooks.py --python-expr "$SET" --python src/render_shots_cockpit.py > /tmp/cr_0.log 2>&1 &
sleep 8
RANGE=1201-1440 SHOTS=3,2 HANDLE=12 $B -b blend/naiwa_beyond.blend -S Cockpit --python src/render_hooks.py --python-expr "$SET" --python src/render_shots_cockpit.py > /tmp/cr_1.log 2>&1 &
for k in 0 1 2 3; do
  ORD=$(python3 -c "print(','.join(str((j+$k)%5) for j in range(5)))")
  sleep 8
  EXTRA=frames/v4/A2/broll_s7.json SHOTS=$ORD $B -b blend/naiwa_beyond.blend -S Cockpit --python src/render_hooks.py --python-expr "$SET" --python src/render_shots_cockpit.py > /tmp/cr_x$k.log 2>&1 &
done
wait
find frames/v4/A2 -name "f_*.png" -size 0 -print -delete
echo done > /tmp/cp_re_done.txt
