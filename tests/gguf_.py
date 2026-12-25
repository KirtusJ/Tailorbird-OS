import struct,sys,collections
def rd(p):
    f=open(p,'rb'); g=lambda s:struct.unpack('<'+s,f.read(struct.calcsize('<'+s)))
    m,v,nt,nk=g('4sIQQ'); S=lambda:f.read(g('Q')[0])
    F={0:'B',1:'b',2:'H',3:'h',4:'I',5:'i',6:'f',7:'?',10:'Q',11:'q',12:'d'}
    def val(t):
        if t==8:return S().decode('utf8','replace')
        if t==9:
            t2,n=g('IQ'); return [val(t2) for _ in range(n)]
        return g(F[t])[0]
    kv={}
    for _ in range(nk): k=S().decode(); t,=g('I'); kv[k]=val(t)
    T=[]
    for _ in range(nt):
        n=S().decode(); d,=g('I'); dims=g('Q'*d); ty,off=g('IQ'); T.append((n,dims,ty,off))
    al=kv.get('general.alignment',32); base=(f.tell()+al-1)//al*al
    return kv,T,base
if __name__=='__main__':
    kv,T,base=rd(sys.argv[1])
    for k,v in kv.items(): print(k, (str(v)[:90]) if not isinstance(v,list) else f'[{len(v)}] '+str(v[:6])[:80])
    N={0:'F32',1:'F16',2:'Q4_0',3:'Q4_1',8:'Q8_0',12:'Q4_K',13:'Q5_K',14:'Q6_K',30:'BF16'}
    print(collections.Counter(N.get(t[2],t[2]) for t in T), base)
    for t in T:
        if 'blk.' not in t[0] or t[0].startswith('blk.0.') or t[0].startswith('blk.3.'): print(t[0],t[1],N.get(t[2],t[2]))
