# Render wrapper used for the final frames (originally a temporary script).
cd ~/Movies/NAIWA_BEYOND
N=5 RANGE=1201-1440 NS=5 zsh src/render_parallel_cockpit.sh > /tmp/cp_main.log 2>&1
N=4 NS=4 EXTRA=frames/v4/A2/broll_s7.json zsh src/render_parallel_cockpit.sh > /tmp/cp_extra.log 2>&1
echo done > /tmp/cp_all_done.txt
