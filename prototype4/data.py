"""Measured tables in which one phenomenon was observed under several conditions. (x names, y name, condition) -> X, y, condition number, labels. The files themselves are public and are not kept here."""
import csv,os,numpy as np
R=os.environ.get("RDATA","/home/claude/vincentarelbundock/Rdatasets/csv"); SS=os.environ.get("LLMSR","/home/claude/deep-symbolic-mathematics/llm-sr/data")
def rows(f): return list(csv.DictReader(open(f"{R}/{f}.csv")))
def many(f,xs,y,by,sel=lambda r:True,desc=(),fx=None):
    o=[]
    for r in rows(f):
        try:
            if sel(r): o.append(([float(r[x]) for x in xs],float(r[y]),"|".join(r[b] for b in by),[float(r[k]) for k in desc]))
        except ValueError: pass
    lab=sorted({z[2] for z in o},key=lambda s:[(0,float(a),"") if a.replace(".","",1).isdigit() else (1,0,a) for a in s.split("|")]); ix={a:i for i,a in enumerate(lab)}; o.sort(key=lambda z:(ix[z[2]],z[0])); X=np.array([z[0] for z in o]); Y=np.array([z[1] for z in o]); c=np.array([ix[z[2]] for z in o]); U=np.array([next(z[3] for z in o if ix[z[2]]==g) for g in range(len(lab))]) if desc else None
    return dict(X=X,y=Y,c=c,G=len(lab),lab=lab,x=list(xs),yn=y,by="+".join(by),U=U,desc=list(desc))
def stress(part=("train",)):
    o=[]
    for f in part: a=np.genfromtxt(f"{SS}/stressstrain/{f}.csv",delimiter=",",names=True); o.append(np.stack([a[n] for n in a.dtype.names],1))
    a=np.concatenate(o); T=np.unique(a[:,1]); c=np.searchsorted(T,a[:,1]); i=np.lexsort((a[:,0],c)); return dict(X=a[i,:1],y=a[i,2],c=c[i],G=len(T),lab=[f"{t:.3f}" for t in T],x=["strain"],yn="stress",by="temp",U=T[:,None],desc=["temp"])
T={"stress of aluminium":lambda:stress(("train",)),"enzyme rate":lambda:many("datasets/Puromycin",["conc"],"rate",["state"]),"immunoassay":lambda:many("datasets/DNase",["conc"],"density",["Run"]),"orange trees":lambda:many("datasets/Orange",["age"],"circumference",["Tree"]),"pine trees":lambda:many("datasets/Loblolly",["age"],"height",["Seed"]),"soybean leaves":lambda:many("nlme/Soybean",["Time"],"weight",["Plot"]),
"transistor wafers":lambda:many("nlme/Wafer",["voltage"],"current",["Wafer","Site"]),"metal fatigue":lambda:many("nlme/Fatigue",["cycles"],"relLength",["Path"]),"blood dialyzer":lambda:many("nlme/Dialyzer",["pressure"],"rate",["Subject"],desc=["QB"]),"hormone assay":lambda:many("nlme/Relaxin",["conc"],"cAMP",["Run"]),"earthquakes":lambda:many("nlme/Earthquake",["distance"],"accel",["Quake"],desc=["Richter"]),
"herbicide dose":lambda:many("drc/S.alba",["Dose"],"DryMatter",["Herbicide"]),"theophylline":lambda:many("datasets/Theoph",["Time"],"conc",["Subject"],desc=["Wt","Dose"]),"indomethacin":lambda:many("datasets/Indometh",["time"],"conc",["Subject"]),"cefamandole":lambda:many("nlme/Cefamandole",["Time"],"conc",["Subject"]),"tetracycline":lambda:many("nlme/Tetracycline1",["Time"],"conc",["Subject","Formulation"])}
# chosen by their column names alone, before anything was run on them; the program was fixed first (VERSION40.txt)
NEW={"chick weight":lambda:many("datasets/ChickWeight",["Time"],"weight",["Chick"]),"rabbit blood pressure":lambda:many("MASS/Rabbit",["Dose"],"BPchange",["Animal","Treatment"]),"glucose after a meal":lambda:many("nlme/Glucose2",["Time"],"glucose",["Subject","Date"]),"spruce growth":lambda:many("nlme/Spruce",["days"],"logSize",["Tree"]),"height of boys":lambda:many("nlme/Oxboys",["age"],"height",["Subject"]),"spinach and herbicides":lambda:many("drc/spinach",["DOSE"],"SLOPE",["CURVE"]),"cleavers and herbicides":lambda:many("drc/G.aparine",["dose"],"drymatter",["treatment"]),"fungicide assay":lambda:many("drc/vinclozolin",["conc"],"effect",["exper"]),"tetracycline again":lambda:many("nlme/Tetracycline2",["Time"],"conc",["Subject","Formulation"]),"sleepless days":lambda:many("lme4/sleepstudy",["Days"],"Reaction",["Subject"]),"weight of rats":lambda:many("nlme/BodyWeight",["Time"],"weight",["Rat"]),"mercury and algae":lambda:many("drc/mecter",["dose"],"rgr",["pct"])}
if __name__=="__main__":
    for n,f in T.items(): d=f(); print(f"{n:22s} rows {len(d['y']):5d} conditions {d['G']:3d} x {d['x']} range {d['X'].min():.3g}..{d['X'].max():.3g}  y {d['y'].min():.3g}..{d['y'].max():.3g}")
