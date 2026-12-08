import json, glob, sys
for f in sorted(glob.glob(sys.argv[1])):
    d = json.load(open(f)); s = d["solved"]
    lv = {}
    for v in s.values(): lv[v["level"]] = lv.get(v["level"], 0) + 1
    print(f.split("/")[-1][:-5].ljust(22), f"{len(s):2d}/{len(d['posed'])}", "lv", dict(sorted(lv.items())), "cpu", round(d["cpu"]),
          "false", sum(1 for v in s.values() if not v["final_exact"]), "lat", len(d["latents"]), "ids", sorted(int(i) for i in s))
