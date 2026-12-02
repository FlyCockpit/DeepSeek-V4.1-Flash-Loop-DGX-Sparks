#!/bin/bash
# Run on every node. Downloads the R5-A@300 adapter and its math code (MIT) and checks them.
set -euo pipefail
dir=${1:-$HOME/models/dsv41-loop}
url=https://huggingface.co/sliderforthewin/Looped-DeepSeek-V4.1-Flash/resolve/fd4a69459657a8198257ce1c171ab2e52b606562
files="LICENSE checkpoints/r5a-000300/coda/adapter.safetensors checkpoints/r5a-000300/coda/adapter_config.json
checkpoints/r5a-000300/core/adapter.safetensors checkpoints/r5a-000300/core/adapter_config.json
checkpoints/r5a-000300/entry.safetensors checkpoints/r5a-000300/loop.json
vllm_loop/dsv41_loop/__init__.py vllm_loop/dsv41_loop/math_ops.py"
for f in $files; do
  mkdir -p "$dir/$(dirname "$f")"
  curl -fsSL --retry 3 -o "$dir/$f" "$url/$f"
done
cd "$dir"
sha256sum -c - <<'SUMS'
7515059ce1c5923f16a37031cbb6488cbe87f327d5e52e0aa511cdb697db539c  checkpoints/r5a-000300/coda/adapter.safetensors
8824d61d2540e226195e9f2a00a6524b59c44779cb0160253ed1761fc3fccc75  checkpoints/r5a-000300/coda/adapter_config.json
5118b7375c766ea66c1459e105b52d486d4a52c4a925fbeded68e8373ebd2c45  checkpoints/r5a-000300/core/adapter.safetensors
a59c4749fc79b329659cf6fe781e850b30225273d1166eced045e4c9406e6e80  checkpoints/r5a-000300/core/adapter_config.json
70ff56c95a45de6434b079bccc87eb3eee0c307b599d73e5568a344af8b8a4fe  checkpoints/r5a-000300/entry.safetensors
3761fc24dcb36dc24c1b8a59a5d0e081831c9e455690212575bd78d74b99abd7  checkpoints/r5a-000300/loop.json
c150e3febf6c358555304e36a061651bb9f98ecc0e44f3d485d9a4623df2e948  vllm_loop/dsv41_loop/__init__.py
e45cf33cd0ed554049eaa2d79fb4770b8463dfa3776480b0c695c48035e43866  vllm_loop/dsv41_loop/math_ops.py
SUMS
