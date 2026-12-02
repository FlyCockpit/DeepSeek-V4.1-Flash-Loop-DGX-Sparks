#!/usr/bin/env python3
"""Greedy outputs with per-token logprobs, for comparing two server builds.
capture.py out.json [base_url]; compare: capture.py --compare a.json b.json"""
import json, sys, urllib.request
P = ["What is 17*19? Reply with the integer only.",
     "Write a Python function that returns the n-th Fibonacci number iteratively.",
     "Prove that the square root of 2 is irrational, briefly.",
     "List the planets in order from the Sun, one per line.",
     "Translate to French: The library closes at nine on Sundays.",
     "A train leaves at 3:40 and arrives at 5:15. How many minutes is the trip? Think step by step.",
     "Implement binary search in Rust with a unit test.",
     "Explain in three sentences why the sky is blue."]
import os, random
if os.environ.get("LONG"):  # prompts past the 128-row decoder replay window, deterministic
    r = random.Random(7); w = "alpha river stone lamp cloud engine garden maple copper signal harbor violet orbit fabric meadow anchor".split()
    P = ["Records:\n" + "\n".join(f"{i}: {r.choice(w)} {r.choice(w)} {r.randrange(10**5)}" for i in range(n)) + "\n\nWhat is the third column of record 7? Then explain in one paragraph how you found it." for n in (60, 250, 900)]
if sys.argv[1] == "--compare":
    a, b = (json.load(open(f)) for f in sys.argv[2:4])
    same = 0
    for x, y in zip(a, b):
        n = next((i for i, (p, q) in enumerate(zip(x["tokens"], y["tokens"])) if p != q), min(len(x["tokens"]), len(y["tokens"])))
        d = max((abs(p - q) for p, q in zip(x["lp"][:n], y["lp"][:n])), default=0.0)
        same += x["tokens"] == y["tokens"]
        print(f"{'SAME' if x['tokens']==y['tokens'] else 'DIFF'} first-diff@{n}/{len(x['tokens'])} max|dlogprob| before it {d:.4f} :: {x['prompt'][:40]}")
    print(f"{same}/{len(a)} identical token sequences")
    sys.exit()
base = sys.argv[2] if len(sys.argv) > 2 else "http://127.0.0.1:8000/v1"
out = []
for p in P:
    body = json.dumps({"model": "deepseek-v4.1-flash", "messages": [{"role": "user", "content": p}], "max_tokens": 160, "temperature": 0,
                       "logprobs": True, "top_logprobs": 1, "chat_template_kwargs": {"thinking": False}}).encode()
    r = json.load(urllib.request.urlopen(urllib.request.Request(base + "/chat/completions", body, {"Content-Type": "application/json"}), timeout=900))
    lp = r["choices"][0]["logprobs"]["content"]
    out.append({"prompt": p, "text": r["choices"][0]["message"]["content"], "tokens": [t["token"] for t in lp], "lp": [t["logprob"] for t in lp]})
json.dump(out, open(sys.argv[1], "w"), indent=1)
for o in out: print(len(o["tokens"]), repr(o["text"][:90]))
