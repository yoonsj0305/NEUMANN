"""a formula as python writes it -> the way it is written here"""
import ast,re
def post(s):
    s=re.sub(r"(\d)\.?e",lambda m:m[0],s.replace("^","**")); T=ast.parse(s,mode="eval").body
    F=dict(sin="sin",cos="cos",exp="exp",log="log",sqrt="sqrt",tanh="tanh",Abs="abs",abs="abs")
    def num(n):
        try: return float(eval(compile(ast.Expression(n),"","eval"),{"__builtins__":{}}))
        except Exception: return None
    def go(n):
        v=num(n)
        if v is not None: return repr(v)
        if isinstance(n,ast.Name): return "x"+n.id.lstrip("x_")
        if isinstance(n,ast.UnaryOp): return go(n.operand)+(" -1.0 *" if isinstance(n.op,ast.USub) else "")
        if isinstance(n,ast.Call):
            f=n.func.id; a=go(n.args[0]); return f"{a} cos {a} sin inv *" if f=="cot" else f"{a} sin {a} cos inv *" if f=="tan" else f"{a} {F[f]}"
        a,b=go(n.left),go(n.right); o=n.op
        if isinstance(o,ast.Add): return f"{a} {b} +"
        if isinstance(o,ast.Sub): return f"{a} {b} -1.0 * +"
        if isinstance(o,ast.Mult): return f"{a} {b} *"
        if isinstance(o,ast.Div): return f"{a} {b} inv *"
        if isinstance(o,ast.Pow):
            p=float(b); return {1.:a,2.:f"{a} sq",3.:f"{a} cube",-1.:f"{a} inv",-2.:f"{a} sq inv",.5:f"{a} sqrt",5.:f"{a} sq sq {a} *",4.:f"{a} sq sq",-5.:f"{a} sq sq {a} * inv",6.:f"{a} cube sq"}.get(p,f"{a} {p!r} ^")
    return go(T)
