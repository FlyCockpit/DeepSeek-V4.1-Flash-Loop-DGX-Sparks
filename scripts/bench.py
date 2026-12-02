#!/usr/bin/env python3
"""Decode, prefill and concurrency numbers for one OpenAI-compatible endpoint (stdlib only).

decode   single stream, greedy and sampled, tokens/s after the first token
prefill  cold unique prompts of a given size, max_tokens=1: prompt tokens / TTFT
conc     N simultaneous streams: aggregate and per-stream decode tok/s, TTFT p50/max
"""
import argparse, concurrent.futures as cf, json, random, statistics, time, urllib.request

A = argparse.ArgumentParser()
A.add_argument("--base", default="http://127.0.0.1:8000/v1")
A.add_argument("--model", default="deepseek-v4.1-flash")
A.add_argument("--tokens", type=int, default=512)
A.add_argument("--prefill", default="4096,32768")
A.add_argument("--conc", default="1,2,4")
A.add_argument("--repeat", type=int, default=2)
A.add_argument("--only", default="decode,prefill,conc")
A.add_argument("--out")
a = A.parse_args()
rng = random.Random(time.time_ns())

PROMPTS = {
    "code": "Write a Python LRU cache class with O(1) get and put, then unit tests for it. Explain each step.",
    "prose": "Explain how a transformer language model generates text, for a curious engineer. Be thorough.",
}

def filler(tokens):
    vocab = "alpha river stone lamp cloud engine garden maple copper signal harbor violet orbit fabric meadow anchor".split()
    return " ".join(f"{rng.choice(vocab)}{rng.randrange(10**4)}" for _ in range(int(tokens / 2.6)))

def stream(prompt, max_tokens, temperature=0.0):
    body = json.dumps({"model": a.model, "messages": [{"role": "user", "content": prompt}], "max_tokens": max_tokens,
                       "temperature": temperature, "top_p": 0.95, "stream": True, "ignore_eos": True,
                       "stream_options": {"include_usage": True}, "chat_template_kwargs": {"thinking": False}}).encode()
    req = urllib.request.Request(a.base + "/chat/completions", body, {"Content-Type": "application/json"})
    t0 = time.time(); first = last = None; usage = {}
    with urllib.request.urlopen(req, timeout=3600) as r:
        for line in r:
            if not line.startswith(b"data:") or b"[DONE]" in line: continue
            d = json.loads(line[5:])
            if d.get("usage"): usage = d["usage"]
            if d.get("choices"):
                if d["choices"][0].get("delta", {}).get("content") is not None:
                    last = time.time()
                    if first is None: first = last
    return {"ttft": (first or time.time()) - t0, "gen_s": (last or 0) - (first or 0), "end": time.time() - t0,
            "out": usage.get("completion_tokens", 0), "in": usage.get("prompt_tokens", 0)}

res = {}
if "decode" in a.only:
    for kind, p in PROMPTS.items():
        for temp in (0.0, 1.0):
            r = [stream(p, a.tokens, temp) for _ in range(a.repeat)]
            tps = [(x["out"] - 1) / x["gen_s"] for x in r if x["gen_s"] > 0]
            res[f"decode_{kind}_t{temp}"] = {"tok_s": round(statistics.median(tps), 2), "ttft": round(statistics.median(x["ttft"] for x in r), 3)}
            print(f"decode {kind} t={temp}:", res[f"decode_{kind}_t{temp}"], flush=True)
if "prefill" in a.only:
    for n in map(int, a.prefill.split(",")):
        r = [stream(filler(n), 1) for _ in range(a.repeat)]
        best = [x["in"] / x["ttft"] for x in r]
        res[f"prefill_{n}"] = {"prompt_tokens": r[0]["in"], "tok_s": round(statistics.median(best), 1), "ttft": round(statistics.median(x["ttft"] for x in r), 2)}
        print(f"prefill {n}:", res[f"prefill_{n}"], flush=True)
if "conc" in a.only:
    for n in map(int, a.conc.split(",")):
        with cf.ThreadPoolExecutor(n) as ex:
            t = time.time(); r = list(ex.map(lambda i: stream(PROMPTS["code"] + f" (variant {i}-{rng.random()})", a.tokens, 1.0), range(n)))
            wall = time.time() - t
        out = sum(x["out"] for x in r)
        res[f"conc_{n}"] = {"agg_tok_s": round(out / wall, 2), "per_stream": round(statistics.mean(x["out"] / x["end"] for x in r), 2),
                            "ttft_p50": round(statistics.median(x["ttft"] for x in r), 2), "ttft_max": round(max(x["ttft"] for x in r), 2)}
        print(f"conc {n}:", res[f"conc_{n}"], flush=True)
print(json.dumps(res))
if a.out: open(a.out, "w").write(json.dumps(res, indent=1))
