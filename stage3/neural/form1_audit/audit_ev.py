def ev(t,e):
    if isinstance(t,int): return t
    if isinstance(t,str): return e[t]
    a=[ev(c,e) for c in t[1:]]
    if None in a: return None
    x,y=a[0],a[-1]; o=t[0]
    if o in('div','mod') and y==0: return None
    return {'inc':x+1,'dec':max(x-1,0),'dbl':2*x,'half':x//2,'sq':x*x,'add':x+y,'sub':max(x-y,0),'mul':x*y,'max':max(x,y),'min':min(x,y)}.get(o,(x//y if o=='div' else x%y if o=='mod' else None))
