# Render wrapper used for the final frames (originally a temporary script).
cd ~/Movies/NAIWA_BEYOND
B=/Applications/Blender.app/Contents/MacOS/Blender
SET='import bpy; s=bpy.context.scene; s.render.resolution_percentage=100; s.eevee.taa_render_samples=64; s.render.image_settings.file_format="PNG"; s.render.image_settings.color_mode="RGB"; s.render.image_settings.color_depth="8"; s.render.image_settings.compression=15; s.render.use_overwrite=False; s.render.use_placeholder=True'
for k in 0 1 2 3; do
  ORD=$(python3 -c "print(','.join(str((j+$k)%4) for j in range(4)))")
  EXTRA=frames/v4/A2/tunnel2/shots.json OUTD=tunnel2 SHOTS=$ORD $B -b blend/naiwa_beyond.blend -S Tunnel --python-expr "$SET" --python src/render_extra.py > /tmp/rt2_w$k.log 2>&1 &
  sleep 10
done
wait
find frames/v4/A2/tunnel2 -name "f_*.png" -size 0 -print -delete
echo done > /tmp/rtun2_done.txt
