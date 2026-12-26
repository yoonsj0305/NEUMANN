"""Grade a frontier model's answers on the REPX prompts.
usage: python3 repx_frontier_grade.py repx_frontier_03af6c1_k.json answers_k.json
answers_k.json: {"rind_A0": ["0 1 1", "1 0", ...5 lines], ...}  (the model's output lines, in test order)
A task counts as solved when all 5 test outputs match exactly (tokens separated by spaces)."""
import json, sys
prompts = {p["task"]: p for p in json.load(open(sys.argv[1]))}
answers = json.load(open(sys.argv[2]))
solved = 0
for t, p in prompts.items():
    got = [" ".join(a.split()) for a in answers.get(t, [])]
    ok = len(got) == len(p["answers"]) and all(g == a for g, a in zip(got, p["answers"]))
    solved += ok
    print(f"{t:10s} {'OK' if ok else '--'}")
print(f"solved {solved}/{len(prompts)}")
