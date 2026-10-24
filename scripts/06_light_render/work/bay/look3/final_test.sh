#!/bin/zsh
# final-quality test of the chosen look before the long queue: 100 %, 64 spp, threshold 0.01, particles ON, the queue's settings.
# For each "id:frame": seed 0 (-> work/bay/look3/ft/main), seed 7 (-> ft/seed7), particles off (-> ft/nopart); then act3_qc.py.
cd ~/Movies/NAIWA_BEYOND
B=/Applications/Blender.app/Contents/MacOS/Blender; O=work/bay/look3/ft; L=work/bay/look3/ft.log; mkdir -p $O
( while [ -f $O/.running ]; do touch .claude_active; date +%s > .heartbeat; sleep 120; done ) &
touch $O/.running
COMMON=(PCT=100 SPP=64 ADAPT=0.01 PERSIST=1 WIND=auto STEP=1)
for item in "$@"; do
  id=${item%%:*}; frs=${item#*:}
  echo "$(date +%H:%M:%S) $id $frs main" >> $L
  env ${COMMON[@]} ONLY=$id PICKF=$id:$frs OUTD=$O/main $B -b blend/a3_bay.blend --python src/bay/b40_animatic.py > $O/log_${id}_main.txt 2>&1
  echo "$(date +%H:%M:%S) $id seed7" >> $L
  env ${COMMON[@]} ONLY=$id PICKF=$id:$frs SEED=7 OUTD=$O/seed7 $B -b blend/a3_bay.blend --python src/bay/b40_animatic.py > $O/log_${id}_seed7.txt 2>&1
  f1=${frs%%/*}
  echo "$(date +%H:%M:%S) $id nopart $f1" >> $L
  env ${COMMON[@]} ONLY=$id PICKF=$id:$f1 HIDE_EXTRA=BAY_WindDust,BAY_Spores OUTD=$O/nopart $B -b blend/a3_bay.blend --python src/bay/b40_animatic.py > $O/log_${id}_nopart.txt 2>&1
  for f in ${(s:/:)frs}; do
    ff=$(printf "f%04d.png" $f)
    { echo "== $id $ff"; python3 src/qc/act3_qc.py seed $O/main/$id/$ff $O/seed7/$id/$ff; } >> $L 2>&1
  done
  ff=$(printf "f%04d.png" $f1); python3 src/qc/act3_qc.py pair $O/main/$id/$ff $O/nopart/$id/$ff >> $L 2>&1
done
echo "$(date +%H:%M:%S) FT END" >> $L
rm -f $O/.running
