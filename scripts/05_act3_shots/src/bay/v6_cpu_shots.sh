#!/bin/zsh
# The non-valley Act 3 shots at 1920x804 on the CPU next to the GPU pass: A1, F3 (space), C2 (underwater) into
# work/bay/full100/<id>; A2 (the real re-entry, already 1920x804) copied in. F1/F4 are made by full_cut (inserts.py).
cd ~/Movies/NAIWA_BEYOND
B=/Applications/Blender.app/Contents/MacOS/Blender
RENDER=1 STEP=1 PCT=100 SPP=32 THREADS=4 SHOT_OUT=work/bay/full100/A1 nice -n 10 $B -b --factory-startup --python src/bay/b41_space_a1.py > work/space/log_A1_100.txt 2>&1
echo "$(date +%H:%M:%S) A1 100 $(ls work/bay/full100/A1 | wc -l) frames" >> work/space/chain_full.log
RENDER=1 STEP=1 PCT=100 SPP=32 THREADS=4 SHOT_OUT=work/bay/full100/F3 nice -n 10 $B -b --factory-startup --python src/bay/b42_space_f3.py > work/space/log_F3_100.txt 2>&1
echo "$(date +%H:%M:%S) F3 100 $(ls work/bay/full100/F3 | wc -l) frames" >> work/space/chain_full.log
RENDER=1 STEP=1 PCT=100 SPP=48 THREADS=4 SHOT_OUT=work/bay/full100/C2 nice -n 10 $B -b --factory-startup --python src/bay/b43_seeds_c2.py > work/space/log_C2_100.txt 2>&1
echo "$(date +%H:%M:%S) C2 100 $(ls work/bay/full100/C2 | wc -l) frames" >> work/space/chain_full.log
mkdir -p work/bay/full100/A2 && cp -p work/bay/full/A2/f*.png work/bay/full100/A2/ && touch work/bay/full100/A2/.real
echo "$(date +%H:%M:%S) A2 copied $(ls work/bay/full100/A2 | grep -c png) frames; CPU100 DONE" >> work/space/chain_full.log
