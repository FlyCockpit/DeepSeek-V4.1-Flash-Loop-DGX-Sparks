#!/bin/bash
# lcb_grade.sh <kit bench_data dir> <results dir> <ids file name>: regrade stored answers in a sealed container.
# The tests are unpickled and model-written code runs here, so: no network, read-only root, no capabilities.
set -e; K=$(realpath $1); R=$(realpath $2)
docker run --rm --network none --read-only --tmpfs /tmp:rw,exec,size=1g --cap-drop ALL --security-opt no-new-privileges \
  --pids-limit 512 --memory 6g --cpus 4 --user $(id -u):$(id -g) -e HOME=/tmp -e PYTHONDONTWRITEBYTECODE=1 \
  -v $K:/kit:ro -v $R:/results:rw --entrypoint python3 spark-ds41f:1126 \
  /kit/lcb_eval.py --regrade --problems /kit/problems_lcb60_plus.jsonl --ids /kit/$3 --out /results
