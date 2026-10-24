#!/bin/bash
# Render wrapper used for the final frames (originally a temporary script).
# Act 1 + Prologue render (raw, no film look): Prologue 3 shots, then Dust 22 shots; 2 workers share frames
cd ~/Movies/NAIWA_BEYOND
B=/Applications/Blender.app/Contents/MacOS/Blender
SPP=${SPP:-32}
SET="import bpy
for s in (bpy.data.scenes['Dust'], bpy.data.scenes['Prologue']):
    s.render.resolution_percentage=100; s.eevee.taa_render_samples=$SPP; s.eevee.shadow_resolution_scale=0.5
    s.render.image_settings.file_format='PNG'; s.render.image_settings.color_mode='RGB'; s.render.image_settings.color_depth='8'
    s.render.image_settings.compression=15; s.render.use_overwrite=False; s.render.use_placeholder=True"
for k in 0 1; do
  ORD=$([ $k = 0 ] && echo 0,1,2 || echo 2,1,0)
  SHOTS=$ORD HANDLE=12 $B -b blend/naiwa_beyond.blend --python-expr "$SET" --python src/render_prologue.py > /tmp/ra1_pro_w$k.log 2>&1 &
  sleep 15
done
wait
for k in 0 1; do
  ORD=$(python3 -c "r=list(range(22)); print(','.join(map(str, r if $k == 0 else r[::-1])))")
  SHOTS=$ORD HANDLE=12 $B -b blend/naiwa_beyond.blend -S Dust --python src/render_hooks.py --python-expr "$SET" --python src/render_shots_act1.py > /tmp/ra1_dust_w$k.log 2>&1 &
  sleep 15
done
wait
find frames/v4/A1 frames/v4/PRO -name "f_*.png" -size 0 -print -delete
echo done > /tmp/ra1_done.txt
