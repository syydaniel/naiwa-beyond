# Render wrapper used for the final frames (originally a temporary script).
cd ~/Movies/NAIWA_BEYOND
while [ ! -f /tmp/r9cde_done.txt ]; do sleep 20; done
B=/Applications/Blender.app/Contents/MacOS/Blender
SETA='import bpy; s=bpy.context.scene; s.render.resolution_percentage=100; s.eevee.taa_render_samples=64; s.render.image_settings.file_format="PNG"; s.render.image_settings.color_mode="RGB"; s.render.image_settings.color_depth="8"; s.render.image_settings.compression=15; s.render.use_overwrite=False; s.render.use_placeholder=True; s.render.filepath="$HOME/Movies/NAIWA_BEYOND/frames/v4/A2/1721_CAM_9f/f_"'
mkdir -p frames/v4/A2/1721_CAM_9f
$B -b blend/naiwa_beyond.blend -S Arrival --python-expr "$SETA" -a > /tmp/r9f_w0.log 2>&1 & sleep 8
SET='import bpy; s=bpy.context.scene; s.render.resolution_percentage=100; s.eevee.taa_render_samples=64; s.render.image_settings.file_format="PNG"; s.render.image_settings.color_depth="8"; s.render.image_settings.compression=15; s.render.use_overwrite=False; s.render.use_placeholder=True'
for k in 0 1 2; do
  ORD=$(python3 -c "print(','.join(str((j+$k*2)%5) for j in range(5)))")
  EXTRA=frames/v4/A2/crash_s9.json SHOTS=$ORD $B -b blend/naiwa_beyond.blend -S Cockpit --python src/render_hooks.py --python-expr "$SET" --python src/render_shots_cockpit.py > /tmp/r9gh_w$k.log 2>&1 &
  sleep 8
done
wait
find frames/v4/A2 -name "f_*.png" -size 0 -print -delete
echo done > /tmp/r9gh_done.txt
