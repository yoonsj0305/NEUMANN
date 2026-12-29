"""the law finder of prototype 2 under a name of its own (three prototypes have a file called neumann.py)"""
import importlib.util,os,sys; H=os.path.dirname(os.path.abspath(__file__)); p=H+"/../prototype2"; sys.path.append(p) if p not in sys.path else None
sp=importlib.util.spec_from_file_location("neumann_p2",p+"/neumann.py"); m=importlib.util.module_from_spec(sp); sp.loader.exec_module(m); solve,trim,Judge=m.solve,m.trim,m.Judge
