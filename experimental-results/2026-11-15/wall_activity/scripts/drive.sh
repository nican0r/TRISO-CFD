# usage: drive.sh LABEL  -> processes the whole clip after skip_start in 20 s chunks (resumable)
read L C T0 BS B A PX < <(grep "^$1 " runs_S.txt)
D=$(ffprobe -v error -show_entries format=duration -of csv=p=0 $HOME/mnt/Downloads/$C)
XC=$(python3 -c "print($A*($BS+60)+$B)")
END=$(python3 -c "print(min($D-0.3, $T0+64))")
t=$(python3 -c "
import numpy as np,os
f=os.path.expanduser('~/wact/S_$1.npz'); print(f'{np.load(f)[\"t6\"][-1]+0.025:.4f}' if os.path.exists(f) else $T0)")
start=$SECONDS
while python3 -c "import sys; sys.exit(0 if $t < $END-0.2 else 1)"; do
  [ $((SECONDS-start)) -gt 120 ] && { echo "$1: paused at $t"; exit 0; }
  dur=$(python3 -c "print(min(20, $END-$t))")
  python3 s_wall.py $1 $HOME/mnt/Downloads/$C $t $dur $BS $XC $PX | tail -1
  t=$(python3 -c "print(round($t+$dur,4))")
done; echo "$1: done to $END"
