"""One record in time of a system that nobody explains: python3 test/records.py <dev|later|last|final> <out.json> [store folder]
What drives each quantity is found from the record, and put to work again from its first moment. dev: used while 0.6.1 was made; later: written down before 0.6.1 was tried on any of them, last: before 0.6.2 was, final: before 0.6.3 was."""
import sys,os,json,time,signal,warnings; warnings.filterwarnings("ignore"); T_=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[T_+"/..",T_]
import numpy as np; from scipy.integrate import solve_ivp; sin,cos,sqrt,exp=np.sin,np.cos,np.sqrt,np.exp
DEV={"pendulum":(lambda t,u:[u[1],-.3*u[1]-9.81*sin(u[0])],[2.5,0.],12),
"electric oscillator (van der Pol)":(lambda t,u:[u[1],1.5*(1-u[0]**2)*u[1]-u[0]],[.5,0.],20),
"rolls of air (Lorenz)":(lambda t,u:[10*(u[1]-u[0]),u[0]*(28-u[2])-u[1],u[0]*u[1]-8/3*u[2]],[1.,1.,20.],8),
"hunters that get full":(lambda t,u:[u[0]*(1-u[0]/8)-1.2*u[0]*u[1]/(1+.6*u[0]),.9*u[0]*u[1]/(1+.6*u[0])-.6*u[1]],[2.,1.],60),
"enzyme at work":(lambda t,u:[-1.3*u[0]/(.7+u[0]),1.3*u[0]/(.7+u[0])-.4*u[1]],[5.,.1],9),
"epidemic":(lambda t,u:[-.6*u[0]*u[1],.6*u[0]*u[1]-.2*u[1]],[.99,.01],45),
"two tanks":(lambda t,u:[1.2-.8*sqrt(u[0]),.8*sqrt(u[0])-.5*sqrt(u[1])],[.4,.3],30),
"growth to a limit":(lambda t,u:[.7*u[0]*(1-u[0]/12)],[.3],14),
"nerve (FitzHugh)":(lambda t,u:[u[0]-u[0]**3/3-u[1]+.5,.08*(u[0]+.7-.8*u[1])],[-1.,1.],90),
"hunters and prey":(lambda t,u:[1.1*u[0]-.4*u[0]*u[1],.1*u[0]*u[1]-.4*u[1]],[10.,5.],30)}
LATER={"chemical clock (Brusselator)":(lambda t,u:[1+u[0]**2*u[1]-4*u[0],3*u[0]-u[0]**2*u[1]],[1.2,2.],30),
"folded band (Roessler)":(lambda t,u:[-u[1]-u[2],u[0]+.2*u[1],.2+u[2]*(u[0]-5.7)],[1.,1.,.5],40),
"bead between two hollows (Duffing)":(lambda t,u:[u[1],u[0]-u[0]**3-.25*u[1]],[.1,1.4],25),
"culture that is fed":(lambda t,u:[.3*(8-u[0])-1/.5*.9*u[0]*u[1]/(1.5+u[0]),.9*u[0]*u[1]/(1.5+u[0])-.3*u[1]],[6.,.3],40),
"two kinds in one place":(lambda t,u:[.9*u[0]*(1-(u[0]+.6*u[1])/10),.5*u[1]*(1-(u[1]+.7*u[0])/8)],[.4,.9],30),
"sugar in yeast (Selkov)":(lambda t,u:[-u[0]+.08*u[1]+u[0]**2*u[1],.6-.08*u[1]-u[0]**2*u[1]],[.4,1.],40),
"parachute":(lambda t,u:[9.81-.09*u[0]**2],[1.],4),
"hot plate in a cold room":(lambda t,u:[-.02*(u[0]-300)-4e-11*(u[0]**4-300**4)],[900.],90),
"switch of two genes":(lambda t,u:[4/(1+u[1]**2)-u[0],4/(1+u[0]**2)-u[1]],[1.1,.4],12),
"swing on a turning hoop":(lambda t,u:[u[1],sin(u[0])*(3*cos(u[0])-1)-.1*u[1]],[.3,.9],25),
"reactor that heats itself":(lambda t,u:[1-u[0]-.4*u[0]*exp(u[1]),-u[1]+1.2*u[0]*exp(u[1])*.4*2-.5*u[1]],[.9,.1],15),
"three in a ring":(lambda t,u:[u[0]*(1-u[0]-1.3*u[1]-.8*u[2]),u[1]*(1-.8*u[0]-u[1]-1.3*u[2]),u[2]*(1-1.3*u[0]-.8*u[1]-u[2])],[.6,.2,.1],60)}
LAST={"weather in small (Lorenz 84)":(lambda t,u:[-u[1]**2-u[2]**2-.25*u[0]+2,u[0]*u[1]-4*u[0]*u[2]-u[1]+1,4*u[0]*u[1]+u[0]*u[2]-u[2]],[1.,1.1,.2],20),
"culture that chokes on its food (Haldane)":(lambda t,u:[.2*(6-u[0])-2*.8*u[0]*u[1]/(.5+u[0]+u[0]**2/4),.8*u[0]*u[1]/(.5+u[0]+u[0]**2/4)-.2*u[1]],[5.,.3],60),
"laser":(lambda t,u:[.5-.1*u[0]-u[0]*u[1],u[0]*u[1]-.4*u[1]],[.1,.02],50),
"labyrinth (Thomas)":(lambda t,u:[sin(u[1])-.19*u[0],sin(u[2])-.19*u[1],sin(u[0])-.19*u[2]],[1.1,.3,-.4],60),
"epidemic with a hidden stage":(lambda t,u:[-.9*u[0]*u[2],.9*u[0]*u[2]-.3*u[1],.3*u[1]-.2*u[2]],[.98,.01,.01],60),
"ball thrown up":(lambda t,u:[u[1],-9.81-.06*u[1]*np.abs(u[1])],[0.,25.],4),
"two swings on a rope":(lambda t,u:[u[1],-9.*sin(u[0])-1.5*(u[0]-u[2]),u[3],-9.*sin(u[2])+1.5*(u[0]-u[2])],[1.2,0.,-.3,.4],20),
"hares, lynx and a hunter":(lambda t,u:[u[0]*(1.2-.1*u[0])-.5*u[0]*u[1]-.1*u[0],.2*u[0]*u[1]-.5*u[1]],[3.,1.],40),
"food made in two steps":(lambda t,u:[-1.1*u[0]/(.6+u[0]),1.1*u[0]/(.6+u[0])-.7*u[1]/(.2+u[1])],[4.,.05],8),
"two clocks on a wall (Kuramoto)":(lambda t,u:[1.3+.4*sin(u[1]-u[0]),1.+.4*sin(u[0]-u[1])],[0.,2.],12)}
FINAL={"hunters that look for the many (Holling III)":(lambda t,u:[u[0]*(1-u[0]/9)-1.4*u[0]**2*u[1]/(1+.5*u[0]**2),.8*u[0]**2*u[1]/(1+.5*u[0]**2)-.6*u[1]],[2.,1.],50),
"spring with sticky friction":(lambda t,u:[u[1],-4*u[0]-.5*np.tanh(3*u[1])],[2.,0.],14),
"illness that comes back":(lambda t,u:[.02-.7*u[0]*u[1]-.02*u[0]+.05*u[2],.7*u[0]*u[1]-.22*u[1],.2*u[1]-.07*u[2]],[.9,.05,.05],120),
"bowed string (Rayleigh)":(lambda t,u:[u[1],-u[0]+.8*(1-u[1]**2)*u[1]],[.3,.1],25),
"two hot bodies that face each other":(lambda t,u:[-3e-10*(u[0]**4-u[1]**4),1e-10*(u[0]**4-u[1]**4)-.01*(u[1]-300)],[900.,350.],30),
"gene that shuts itself off (Goodwin)":(lambda t,u:[3/(1+u[2]**8)-.5*u[0],u[0]-.5*u[1],u[1]-.5*u[2]],[.2,.3,.4],40),
"hunters that crowd (Bazykin)":(lambda t,u:[u[0]-u[0]*u[1]/(1+.3*u[0])-.05*u[0]**2,-u[1]+u[0]*u[1]/(1+.3*u[0])-.02*u[1]**2],[2.,1.5],50),
"swing on a shaken hook (the time itself matters)":(lambda t,u:[u[1],-(9.8+3*cos(4*t))*sin(u[0])-.1*u[1]],[.8,0.],12),
"circuit with a bent resistor (Chua)":(lambda t,u:[9*(u[1]-u[0]-(-.714*u[0]+.5*(-1.143+.714)*(abs(u[0]+1)-abs(u[0]-1)))),u[0]-u[1]+u[2],-14.286*u[1]],[.2,.1,0.],25),
"enzyme choked by what it makes":(lambda t,u:[-2*u[0]/(.5*(1+u[1]/.8)+u[0]),2*u[0]/(.5*(1+u[1]/.8)+u[0])-.15*u[1]],[5.,.05],15),
"kettle that reacts faster when hot":(lambda t,u:[-9e5*u[0]*exp(-5000/u[1]),6e7*u[0]*exp(-5000/u[1])-.3*(u[1]-330)],[1.,350.],25),
"herd that needs company (Allee)":(lambda t,u:[u[0]*(u[0]-.2)*(1-u[0])-.6*u[0]*u[1],.6*u[0]*u[1]-.32*u[1]],[.8,.1],80)}
class Late(Exception): pass
def late(*a): raise Late()
if __name__=="__main__":
    from neumann import Neumann; n=Neumann(sys.argv[3] if len(sys.argv)>3 else ""); O=[]; signal.signal(signal.SIGALRM,late)
    for k,(f,u0,T) in dict(dev=DEV,later=LATER,last=LAST,final=FINAL)[sys.argv[1]].items():
        t=np.linspace(0,T,900); U=solve_ivp(f,(0,T),u0,t_eval=t,rtol=1e-12,atol=1e-13,method="DOP853").y.T; q=time.process_time(); signal.alarm(300)
        try:
            sc=float(sys.argv[4]) if len(sys.argv)>4 else 0.; U=U+sc*U.std(0)*np.random.default_rng(3).normal(size=U.shape); A,e=n.record(t,U,[f"u{i+1}" for i in range(U.shape[1])],frm=k); signal.alarm(0); v=solve_ivp(f,(0,T),np.array(u0)*1.15,t_eval=t,rtol=1e-11,atol=1e-12).y.T; d=np.array([f(0,u) for u in v]); p=np.stack([a(v) for a in A.values()],1); far=float(np.mean((p-d)**2/np.var(d,0))) if np.all(np.isfinite(p)) else 9e9; o=dict(what=k,retold=e,elsewhere=far,law=all(a.law for a in A.values()),cpu=time.process_time()-q,text={m:a.text for m,a in A.items()})
        except Late: o=dict(what=k,retold=9.,elsewhere=9.,law=False,cpu=time.process_time()-q,text={})
        O.append(o); json.dump(O,open(sys.argv[2],"w"),indent=0); print(f"{k:36s} {'law ' if o['law'] else 'look'} retold to {o['retold']:.0e}, on another run {o['elsewhere']:.0e}  {o['cpu']:5.1f} s",[v[:90] for v in o["text"].values()],flush=True)
