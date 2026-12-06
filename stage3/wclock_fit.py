"""Fit the work-clock weights: real CPU of each solve call ~ sum_k w_k * count_k (non-negative least squares).
usage: python wclock_fit.py run.json [run.json ...]  -> wclock_weights.json, and the fit quality"""
import sys, json, glob
import numpy as np
from scipy.optimize import nnls

rows = []
for f in sys.argv[1:]:
    rows += json.load(open(f))["calib"]
kinds = sorted({k for r in rows for k in r["counts"]})
X = np.array([[r["counts"].get(k, 0) for k in kinds] for r in rows], float)
y = np.array([r["real"] for r in rows])
sc = X.max(0); sc[sc == 0] = 1
w, _ = nnls(X / sc, y)
w = w / sc
pred = X @ w
ss = ((y - pred) ** 2).sum(); st = ((y - y.mean()) ** 2).sum()
big = y > 1.0
rel = np.abs(pred[big] - y[big]) / y[big]
out = {k: float(v) for k, v in zip(kinds, w)}
out["now"] = max(out.get("now", 0.0), 1e-6)
json.dump(out, open("wclock_weights.json", "w"), indent=1)
print(json.dumps({"calls": len(rows), "total_real": round(y.sum(), 1), "total_pred": round(pred.sum(), 1),
                  "R2": round(1 - ss / st, 4), "median_rel_err_calls_over_1s": round(float(np.median(rel)), 3) if big.any() else None,
                  "p90_rel_err": round(float(np.quantile(rel, 0.9)), 3) if big.any() else None, "weights": out}, indent=1))
