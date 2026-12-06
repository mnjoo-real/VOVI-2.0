#!/bin/zsh
# Keep `python -m vovi_recog.aihub_dump fetch` going until every file is done (it skips finished ones).
# Stops on: all 23 done, .fetch.stopped (disk full / a dump that did not convert), or 40 restarts.
# Needs AIHUB_APIKEY in the environment. Keeps the Mac awake (caffeinate) while it runs.
cd "$(dirname "$0")/.." || exit 1
FULL=data/ksl_recog/full
rm -f $FULL/.fetch.stopped
for i in $(seq 1 40); do
  n=$(ls -a $FULL | grep -c '^\..*\.done$')
  [ "$n" -ge 23 ] && { echo "[watchdog] all 23 done $(date)"; exit 0; }
  [ -f $FULL/.fetch.stopped ] && { echo "[watchdog] stopped: $(cat $FULL/.fetch.stopped) $(date)"; exit 1; }
  echo "[watchdog] run $i ($n/23 done) $(date)"
  caffeinate -i -s .venv/bin/python -m vovi_recog.aihub_dump fetch --workers 3
  echo "[watchdog] fetch exit $? $(date)"
  sleep 60
done
echo "[watchdog] gave up after 40 runs $(date)"
exit 1
