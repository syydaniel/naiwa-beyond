# Render wrapper used for the final frames (originally a temporary script).
cd ~/Movies/NAIWA_BEYOND
while [ ! -f /tmp/rtun2_done.txt ]; do sleep 20; done
B=/Applications/Blender.app/Contents/MacOS/Blender
SET='import bpy; s=bpy.context.scene; s.render.resolution_percentage=100; s.eevee.taa_render_samples=64; s.render.image_settings.file_format="PNG"; s.render.image_settings.color_depth="8"; s.render.image_settings.compression=15; s.render.use_overwrite=False; s.render.use_placeholder=True'
for k in 0 1 2 3; do
  ORD=$(python3 -c "print(','.join(str((j+$k)%6) for j in range(6)))")
  EXTRA=frames/v4/A2/passage_s9.json SHOTS=$ORD $B -b blend/naiwa_beyond.blend -S Cockpit --python src/render_hooks.py --python-expr "$SET" --python src/render_shots_cockpit.py > /tmp/r9c_w$k.log 2>&1 &
  sleep 8
done
wait
find frames/v4/A2 -name "f_*.png" -size 0 -print -delete
echo done > /tmp/r9cde_done.txt
