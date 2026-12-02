# Looped DeepSeek-V4.1-Flash on 2x and 3x DGX Spark

Runs [DeepSeek-V4.1-Flash-1017](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1017) (native
weights, no requantization) with Jason Titus's R5-A@300 loop adapter
([weights, MIT](https://huggingface.co/sliderforthewin/Looped-DeepSeek-V4.1-Flash)) on two or three DGX Sparks.

The engine is [spark-ds41f](https://github.com/christopherowen/spark-ds41f) (Apache-2.0), release
`spark-ds41f-1126`, unmodified. This repo adds a vLLM plugin and deployment profiles.
It is not an official NVIDIA, DeepSeek, vLLM or spark-ds41f product. Problems with the loop belong here, not there.

## What the loop does

Layers 24 to 35 (12 layers) run a second time. The second pass uses its own LoRA, and layers 36 to 39 have a small
LoRA too. The first pass is stock. With the adapter's gates and LoRA zeroed, output matches the engine without the
plugin: same tokens, log-probabilities equal to 4 decimals, on 2x and 3x.

## Speed: expect it to be slower

Measured with `scripts/bench.py` here, **not** spark-ds41f's Sonar suite. Single boots, 2 to 4 samples
per number, so treat differences of a few percent as noise.

| | 2x stock | 2x looped | 3x stock | 3x looped |
|---|---:|---:|---:|---:|
| Shape | `tp2-direct` | `tp2-direct` | `tp3-triangle-4k` | `tp3-triangle-4k` |
| Decode, code (tok/s) | 38.2 | 30.4 | 91.3 | 63.7 |
| Decode, prose (tok/s) | 32.5 | 26.0 | 71.7 | 51.2 |
| 8 streams, total (tok/s) | 77.8 | 70.5 | 204 | 166 |
| Prefill (tok/s) | ~2,900 | ~2,900 | ~7,000 | ~7,000 |

2x: 8 sequences and a 5.5 GiB KV pool. A 6 GiB pool missed the 5 GiB startup memory guard by 484 KiB, so the profiles
stop at 5.5; the guard is not loosened. 2x stock used adaptive verification row cost 0.10, the looped column 0.05.

**2x runs on the stock 4 KiB kernel**, which upstream does not qualify for `tp2-direct` (it requires a 64 KiB kernel and
the memory saver). It works here, with less memory headroom. `tp3-triangle-4k` is an upstream-qualified 4 KiB shape.

## Is it smarter?

Measured on 3 Sparks: 33 LiveCodeBench problems, one run per arm, temperature 1.0, seed 42, high effort,
32,768-token cap, 8 at a time. The looped arm ran plugin v1; this repo ships v2 (same greedy tokens as v1 on 8 of 8
short test prompts, log-probabilities within 0.015).

| | Looped | Stock |
|---|---:|---:|
| Solved | 28/33 | 27/33 |
| Mean tokens per answer | 13,709 | 17,242 |
| Answers that hit the token cap | 2 | 5 |
| Wall time | ~53 min | ~51 min |

**No detectable accuracy difference:** 26 solved by both, 2 by looped only, 1 by stock only (exact paired test p = 1.0).
Both looped-only wins are problems where stock ran out of tokens. Looped used 20.5% fewer tokens in total, and fewer on
23 of 33 problems. It is one run of 33 problems, so it cannot show a small accuracy gain or rule one out.
The wall times are close because looped is slower per token.

The adapter's author reports 25/33 to 28/33 (hard problems 8/13 to 11/13) and 16,979 to 12,436 mean tokens. Our stock
score is higher than theirs.

## Requirements

- 2 Sparks with a direct cable, or 3 in a triangle, working with spark-ds41f's own setup. Follow its
  [setup guide](https://github.com/christopherowen/spark-ds41f/blob/spark-ds41f-1126/docs/setup.md) first: host,
  fabric, node map, model download (476 GiB per node), image. Confirm the stock shape starts before adding the loop.
- Kernel `7.0.0-1019-nvidia` for the 2x profile (edit `profiles/tp2-stock.json` if yours differs).
- `curl` on every node.

## Install

`cluster sync` only deploys commits published on `origin`, so the plugin lives on a branch of a fork.
**Ours:** [FlyCockpit/spark-ds41f](https://github.com/FlyCockpit/spark-ds41f), branch `loop`: the
`spark-ds41f-1126` release plus one `loop/` folder, no engine file changed.

1. On the head node:
   `git clone -b loop https://github.com/FlyCockpit/spark-ds41f.git ~/projects/spark-ds41f-loop`
   Keep that path: the profiles name it. Clone it at the same path on the other nodes too.
2. Copy in your node maps (git-ignored): `config/nodes.json` for three nodes, `config/nodes-direct2.local.json` for two.
   See upstream's setup guide.
3. On every node, `./fetch-adapter.sh` from this repo downloads the adapter and its math code at a pinned revision into
   `~/models/dsv41-loop` and checks their SHA-256 sums.

   *If your site needs changes committed (another interface name, another path), use your own fork of spark-ds41f:*
   clone it, `git fetch https://github.com/christopherowen/spark-ds41f.git tag spark-ds41f-1126`, then run
   `./install.sh <checkout>`. It writes the same `loop/` folder for your fork and prints the commit and push to run.
4. From the head's checkout, look at the plan before applying:

```bash
bin/spark --cluster-config loop/config/tp3-loop.json cluster sync           # plan
bin/spark --cluster-config loop/config/tp3-loop.json cluster sync --apply
bin/spark --cluster-config loop/config/tp3-loop.json cluster start          # plan, full preflight
bin/spark --cluster-config loop/config/tp3-loop.json cluster start --apply
```

**The first start is slow:** it compiles kernels. On 3x it took 21 minutes from empty caches; later starts took about 2.
**On 2x, the first start may be stopped by spark-ds41f's startup memory guard.** In our test the first start from empty
caches fell 34 MiB below the guard's 5 GiB limit after about 33 minutes. Compiled kernels are kept, so run the same
start again (with `--replace`): the second start worked and took about 2 minutes. We did not loosen the guard. A smaller
`--kv-cache-memory-bytes` in `tp2-stock.json` should leave more room for the first start (not tested from empty caches).
The 2x engine also builds an expert cache on each node's disk: 131 GB after these runs.

Use `tp2-loop.json` for two Sparks. `tp2-stock.json` and `tp3-stock.json` are the same setup without the loop.
If a `spark-ds41f` container already exists (running or stopped), the start is refused until you add `--replace`; stop
a running engine with *its own* profile first.
If your current engine has a different shape, the launcher refuses; read its message before overriding.
Check it is looping: `docker logs spark-ds41f 2>&1 | grep 'ds41_loop: bound'` on each node should print one line.

## Settings

`DS41_LOOP_DEPTH` (passes; 1 = off), `DS41_LOOP_ZERO=1` (identity test), `DS41_LOOP_OMEGA` (leave 0). See
[plugin.py](loop/ds41_loop/plugin.py).

## Not included / credits

Nothing from `jasontitus/dsv41-loop-eval` is included; that repo has no license.
Adapter and `math_ops` (MIT): Jason Titus, fetched from Hugging Face, not vendored. Engine: christopherowen/spark-ds41f.
This repo's own files: MIT.
