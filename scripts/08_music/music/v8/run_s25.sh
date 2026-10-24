#!/bin/zsh
# One run from the score to the film mix: score v13 (compose, render, hall mix, checks, 3D headphone version) + sound design v11
# (thunder / rain / wind / voices in 3D) -> mix s25 (stereo + bin). It writes new output folders only (score_v13, pre_v11, out/s25).
cd ~/Movies/NAIWA_BEYOND
PY=~/venvs/audio/bin/python; L=music/v8/run_s25.log; W=$PWD
export SCORE_OUT=$W/music/v8/score_v13 SCORE_DIR=$W/music/v8/score_v13
echo "$(date +%H:%M:%S) start" > $L
python3 music/v8/compose_v13.py > music/v8/compose_v13.log 2>&1 && echo "$(date +%H:%M:%S) composed" >> $L || { echo "$(date +%H:%M:%S) COMPOSE FAILED" >> $L; exit 1; }
nice -n 15 $PY music/v8/render_score.py >> $L 2>&1 && echo "$(date +%H:%M:%S) score rendered" >> $L || { echo "$(date +%H:%M:%S) RENDER_SCORE FAILED" >> $L; exit 1; }
nice -n 15 $PY music/v8/lay_song.py "$(cat music/v8/score_v12/dry/song_take.txt)" >> $L 2>&1 && echo "$(date +%H:%M:%S) song laid" >> $L || { echo "$(date +%H:%M:%S) LAY_SONG FAILED" >> $L; exit 1; }
nice -n 15 $PY music/v8/mix_score.py >> $L 2>&1 && echo "$(date +%H:%M:%S) hall mix done" >> $L || { echo "$(date +%H:%M:%S) MIX_SCORE FAILED" >> $L; exit 1; }
$PY src/qc/music_seams.py music/v8/score_v13 > music/v8/seams_s25.txt 2>&1
$PY -c "exec(open('music/v8/clash.py').read().replace('music/v8/score/notes.json', 'music/v8/score_v13/notes.json'))" > music/v8/clash_s25.txt 2>&1
nice -n 15 $PY music/v8/mix_score_bin.py >> $L 2>&1 && echo "$(date +%H:%M:%S) 3D score done" >> $L || { echo "$(date +%H:%M:%S) MIX_SCORE_BIN FAILED" >> $L; exit 1; }
PRE_OUT=$W/audio/v8/pre_v11 nice -n 12 $PY audio/v8/design_v11.py bin > audio/v8/design_v11b.log 2>&1 && echo "$(date +%H:%M:%S) design v11 (voices fixed) done" >> $L || { echo "$(date +%H:%M:%S) DESIGN FAILED" >> $L; exit 1; }
LAYS=stereo,bin PRE_DIR=$W/audio/v8/pre_v9t PRE_BIN=$W/audio/v8/pre_v11 nice -n 12 $PY audio/v8/mix_v8.py music/v8/score_v13 s25 > audio/v8/mix_s25.log 2>&1 && echo "$(date +%H:%M:%S) S25 DONE" >> $L || { echo "$(date +%H:%M:%S) MIX FAILED" >> $L; exit 1; }
echo "$(date +%H:%M:%S) ALL DONE" >> $L
