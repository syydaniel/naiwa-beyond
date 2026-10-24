#!/bin/zsh
# Act 3 final render: look_v3, 64 spp at the scene's own threshold 0.01 (= 64 everywhere), volume step 1.0,
# wind dust + spores ON (dust can only add light), no downwash on the flora. Reads work/bay/r64/queue_v3.txt line by line
# (lines can be appended while it runs; "END" stops it): id|frames|outd|step|spec_patch.
# After each shot: QC renders of its middle frame (seed 7; particles off) and src/qc/act3_qc.py -> work/bay/r64/qc.log
cd ~/Movies/NAIWA_BEYOND
B=/Applications/Blender.app/Contents/MacOS/Blender; Q=work/bay/r64/queue_v3.txt; L=work/bay/r64/queue_v3.log; QC=work/bay/r64/qc.log; n=${QSTART:-0}                      # QSTART: resume after line N
( while [ -f work/bay/r64/.running_v3 ]; do touch .claude_active; date +%s > .heartbeat; sleep 120; done ) &
touch work/bay/r64/.running_v3
COMMON=(PCT=100 SPP=64 ADAPT=0.01 PERSIST=1 WIND=auto STEP=1 EXPO3=work/bay/r64/expo_final.json EXPO_LOCK=1)
while true; do
  [ -f work/bay/r64/.pause ] && { sleep 30; continue; }
  n=$((n+1)); line=$(sed -n "${n}p" $Q)
  if [ -z "$line" ]; then n=$((n-1)); sleep 20; continue; fi
  [ "$line" = "END" ] && break
  if [ "$line" = "PAUSE" ]; then touch work/bay/r64/.pause; echo "$(date +%H:%M:%S) PAUSED (queue line $n)" >> $L; continue; fi
  if [[ "$line" == RUN\|* ]]; then cmd=${line#RUN|}; echo "$(date +%H:%M:%S) RUN START $cmd" >> $L; eval "$cmd"; echo "$(date +%H:%M:%S) RUN DONE $cmd" >> $L; continue; fi
  id=$(echo "$line" | cut -d'|' -f1); fr=$(echo "$line" | cut -d'|' -f2); od=$(echo "$line" | cut -d'|' -f3); sp=$(echo "$line" | cut -d'|' -f5)
  [ -z "$od" ] && od=work/bay/full64
  echo "$(date +%H:%M:%S) START $id frames='$fr' outd=$od" >> $L
  for attempt in 1 2 3; do
    P=1; [ $attempt -eq 3 ] && P=0
    if [ -n "$sp" ]; then export SPEC_PATCH="$sp"; else unset SPEC_PATCH; fi
    env ${COMMON[@]} PERSIST=$P ONLY=$id FRAMES=$fr OUTD=$od $B -b blend/a3_bay.blend --python src/bay/b40_animatic.py > work/bay/r64/log_${id}_v3_$attempt.txt 2>&1
    a=${fr%-*}; b=${fr#*-}; have=0; for k in $(seq $a $b); do [ -f $od/$id/$(printf "f%04d.png" $k) ] && have=$((have+1)); done
    if [ $have -eq $((b-a+1)) ]; then echo "$(date +%H:%M:%S) DONE $id (attempt $attempt): $have frames" >> $L; break; fi
    echo "$(date +%H:%M:%S) INCOMPLETE $id attempt $attempt: $have of $((b-a+1)) frames" >> $L
  done
  # QC: middle frame with another seed, and without particles
  a=${fr%-*}; b=${fr#*-}; m=$(( (a+b)/2 )); mf=$(printf "f%04d.png" $m)
  env ${COMMON[@]} ONLY=$id PICKF=$id:$m SEED=7 OUTD=work/bay/r64qc/seed7 $B -b blend/a3_bay.blend --python src/bay/b40_animatic.py > work/bay/r64qc/log_${id}_seed7.txt 2>&1
  env ${COMMON[@]} ONLY=$id PICKF=$id:$m HIDE_EXTRA=BAY_WindDust,BAY_Spores OUTD=work/bay/r64qc/nopart $B -b blend/a3_bay.blend --python src/bay/b40_animatic.py > work/bay/r64qc/log_${id}_nopart.txt 2>&1
  { echo "== $id $(date +%H:%M:%S) frames $fr mid $m"
    python3 src/qc/act3_qc.py seed $od/$id/$mf work/bay/r64qc/seed7/$id/$mf
    python3 src/qc/act3_qc.py pair $od/$id/$mf work/bay/r64qc/nopart/$id/$mf
    python3 src/qc/act3_qc.py frames $od/$id | tail -1; } >> $QC 2>&1
  echo "$(date +%H:%M:%S) QC $id written" >> $L
done
rm -f work/bay/r64/.running_v3
echo "$(date +%H:%M:%S) QUEUE END" >> $L
