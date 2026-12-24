# render passes in order; touch test/stop to pause between shots, remove it to go on
cd "$(dirname "$0")/.."; mkdir -p test cache frames
for k in "$@"; do
  rm -f test/pass_$k.log; tries=0
  until grep -aq "PASS DONE" test/pass_$k.log 2>/dev/null || [ $tries -ge 4 ]; do
    while [ -f test/stop ]; do sleep 3; done
    "${BLENDER:-blender}" -b --factory-startup --python src/worker.py -- $k > test/pass_$k.log 2>&1 < /dev/null
    grep -aq "PAUSED" test/pass_$k.log || tries=$((tries+1))
  done
done
echo done > test/run_done
