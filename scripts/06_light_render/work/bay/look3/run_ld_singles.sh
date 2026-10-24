#!/bin/zsh
# lookdev, one Blender process per shot (no state carried from shot to shot): run_ld_singles.sh <tag> <id> [id ...]
cd ~/Movies/NAIWA_BEYOND
TAG=$1; shift
for id in "$@"; do
  grep -o "$id:[0-9/]*" work/bay/look3/ld1_pick.txt | grep "^$id:" | head -1 > work/bay/look3/_single_$id.txt
  PICKFILE=_single_$id.txt work/bay/look3/run_ld.sh $TAG
done
echo "$(date +%H:%M:%S) SINGLES $TAG DONE: $*" >> work/bay/look3/runs.log
