#!/usr/bin/env python3
"""LiveCodeBench answers without executing anything: the author's lcb_eval.py with grading stubbed out.
lcb_gen.py <lcb_eval dir> <server> <problems> <ids> <out> [concurrency] [seed]
Grade afterwards with lcb_grade.sh (no network, read-only, unprivileged)."""
import sys
sys.path.insert(0, sys.argv[1])
import lcb_eval as L
L.grade_livecodebench = lambda *a, **k: False
L.lenient_pass = lambda *a, **k: (False, None)
_chat = L.chat
def chat(server, model, prompt, a):
    r = _chat(server, model, prompt, a)
    for c in r.get("choices", []):  # vLLM calls the field `reasoning`
        m = c.get("message") or {}
        if m.get("reasoning") and not m.get("reasoning_content"):
            m["reasoning_content"] = m["reasoning"]
    return r
L.chat = chat
_, srv, prob, ids, out, conc, seed = [sys.argv[0], *sys.argv[2:6], (sys.argv[6] if len(sys.argv) > 6 else "8"), (sys.argv[7] if len(sys.argv) > 7 else "42")]
L.main(["--server", srv, "--problems", prob, "--ids", ids, "--out", out, "--arm", out.rstrip("/").split("/")[-1],
        "--concurrency", conc, "--seed", seed, "--effort", "high", "--request-timeout", "14400"])
