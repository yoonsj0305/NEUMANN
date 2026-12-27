import collections, math
def sig(w):
    n=len(w); c=collections.Counter(w)
    return (sum(max(1,v.bit_length()) for v in c)+n*math.log2(len(c)) if len(c)>1 else max(1,w[0].bit_length()))/n
