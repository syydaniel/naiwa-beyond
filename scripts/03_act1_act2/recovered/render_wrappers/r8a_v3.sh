# Render wrapper used for the final frames (originally a temporary script).
cd ~/Movies/NAIWA_BEYOND
B=/Applications/Blender.app/Contents/MacOS/Blender
SETA='import bpy; s=bpy.context.scene; s.render.resolution_percentage=100; s.eevee.taa_render_samples=64; s.render.image_settings.file_format="PNG"; s.render.image_settings.color_mode="RGB"; s.render.image_settings.color_depth="8"; s.render.image_settings.compression=15; s.render.use_overwrite=False; s.render.use_placeholder=True; s.render.filepath="$HOME/Movies/NAIWA_BEYOND/frames/v4/A2/1441_AP_Cam/f_"'
for k in 0 1 2 3; do $B -b blend/naiwa_beyond.blend -S Approach --python-expr "$SETA" -a > /tmp/r8a3_w$k.log 2>&1 & sleep 8; done
wait
find frames/v4/A2/1441_AP_Cam -name "f_*.png" -size 0 -print -delete
echo done > /tmp/r8a_v3_done.txt
