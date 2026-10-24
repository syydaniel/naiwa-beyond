#!/bin/zsh
# N parallel EEVEE workers over the Cockpit shots in RANGE (placeholders: each frame claimed once, no overwrite).
cd ~/Movies/NAIWA_BEYOND
B=/Applications/Blender.app/Contents/MacOS/Blender
N=${N:-6}; RANGE=${RANGE:-1201-1440}
SET='import bpy; s=bpy.context.scene; s.render.resolution_percentage=100; s.eevee.taa_render_samples=64; s.render.image_settings.file_format="PNG"; s.render.image_settings.color_depth="8"; s.render.image_settings.compression=15; s.render.use_overwrite=False; s.render.use_placeholder=True'
NS=${NS:-5}
for k in $(seq 0 $((N-1))); do
  ORDER=(); for j in $(seq 0 $((NS-1))); do ORDER+=($(( (j + k) % NS ))); done
  EXTRA=$EXTRA RANGE=$RANGE SHOTS=${(j:,:)ORDER} HANDLE=12 $B -b blend/naiwa_beyond.blend -S Cockpit --python src/render_hooks.py --python-expr "$SET" --python src/render_shots_cockpit.py > /tmp/cp_w$k.log 2>&1 &
  sleep 10
done
while pgrep -f "render_shots_cockpit.py" >/dev/null; do date +%s > .heartbeat; sleep 30; done
find frames/v4/A2 -name "f_*.png" -size 0 -print -delete
grep -h "crash.txt\|Error" /tmp/cp_w*.log | head
echo "cockpit renders done"
