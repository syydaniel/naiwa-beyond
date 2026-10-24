#!/bin/zsh
# lookdev of ONE look variant: run_ld_var.sh <tag> <id:frame> "<python dict merged into LOOK3[id]>"
# own exposure file (expo_<tag>.json) so the verified entries in expo.json are not overwritten
cd ~/Movies/NAIWA_BEYOND
TAG=$1; PK=$2; PATCH=$3; id=${PK%%:*}
echo "$PK" > work/bay/look3/_var_$TAG.txt
EXPO3=work/bay/look3/expo_$TAG.json LOOK3_PATCH="{'$id': $PATCH}" PICKFILE=_var_$TAG.txt work/bay/look3/run_ld.sh $TAG
echo "$(date +%H:%M:%S) VAR $TAG $PK $PATCH" >> work/bay/look3/runs.log
