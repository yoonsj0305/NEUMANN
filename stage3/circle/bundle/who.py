from plan import *; json.dump({f"{r['world']} {n}":t for r in R for n,t in plan(r)["T"].items()},open(HB+"/who.json","w"))
