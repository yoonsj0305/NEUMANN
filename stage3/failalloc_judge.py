"""FAILALLOC verdict against FAILALLOC_PREREG.md. usage: python failalloc_judge.py out.json"""
import sys
import json
from compare_runs import compare

A = compare("LL_acc", "FA_A_new")
B = compare("FA_B_old", "FA_B_new")
crit = {
    "1_five_x": A["process_new"]["proc_cpu_s"] <= 0.2 * A["process_old"]["proc_cpu_s"],
    "2_no_loss": not A["lost"],
    "3_deletang_10": len(A["deletang_new"]) >= 10,
    "4_unseen_kept": B["solved_new"] >= B["solved_old"],
    "5_no_false_accept": not (A["false_accept_new"] or B["false_accept_old"] or B["false_accept_new"]),
    "6_memory": all(p["peak_rss_mb"] <= 2147 for p in (A["process_new"], B["process_old"], B["process_new"])),
}
out = {"criteria": crit, "answer": "예" if all(crit.values()) else "아니오", "A_same_tasks": A, "B_new_tasks": B}
json.dump(out, open(sys.argv[1], "w"), indent=1)
print(json.dumps({"criteria": crit, "answer": out["answer"]}, indent=1))
for k, d in (("A", A), ("B", B)):
    print(k, {x: d[x] for x in ("solved_old", "solved_new", "lost", "gained", "task_cpu_old", "task_cpu_new",
                                "process_old", "process_new", "process_ratio", "task_ratio", "learned_stops",
                                "struct_skips", "deletang_new")})
