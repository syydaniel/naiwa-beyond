#!/bin/zsh
# full rig pipeline on the current Naiwa_Body in the live Blender
cd ~/naiwa_model_work
python3 bmcp.py exec b_rig.py | grep -E "drift" || exit 1
python3 bmcp.py exec export_mesh.py > /dev/null || exit 1
python3 weights.py mesh_export.npz rig_geo.json weights_cur.npz | grep -E "influences|chest|neck|top line" || exit 1
python3 bmcp.py exec fix_rig.py | grep -E "IK|drift|drivers|stack|skin" || exit 1
python3 bmcp.py exec repole.py || exit 1
python3 bmcp.py exec design_pose.py || exit 1
