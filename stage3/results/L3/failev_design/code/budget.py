"""FAILEV: everything spent so far against the ceiling of section 10. Exit code 1 = stop.   python3 budget.py <O>"""
import sys,json,glob
n=c=0
for f in sorted(glob.glob(sys.argv[1]+'/*_*.json')):
    x=json.load(open(f)); n+=x.get('work',x.get('work run',0))*1.9994661710079816e-07; c+=x.get('cpu',0)
print(f'nominal {n:,.0f} of 3,000,000 s; cpu {c/3600:.2f} of 6 h'); sys.exit(n>3e6 or c>6*3600)
