#!/usr/bin/env python3
"""A whole model with the functions of lamp/, put together here in Python, beside llama.cpp with the same file: after each word the numbers for all
248,320 next words are compared. With --exact a third calculation takes part, with the same weights and no rounding on the way (only for the small
model, it needs 4 GB): neither of the two may be much further away from it than the other.

lamp_model.py CANARY MODEL.gguf [--exact]     needs numpy, gcc and llama-cpp-python"""
import ctypes, os, subprocess, sys, tempfile, time, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import gguf_
f16 = lambda b: np.frombuffer(b.tobytes(), '<f2').astype(np.float64)
def nibbles(q, size=32): return np.stack([q & 15, q >> 4], 1).reshape(-1, size)
def scales(s):
    lo = np.concatenate([s[0:4] & 63, (s[8:12] & 15) | (s[0:4] >> 6) << 4]); m = np.concatenate([s[4:8] & 63, (s[8:12] >> 4) | (s[4:8] >> 6) << 4]); return lo.astype(float), m.astype(float)
def plain(t, row):
    out = []
    if t == 8:
        for b in row.reshape(-1, 34): out.append(f16(b[:2])[0] * b[2:].view(np.int8))
    for b in row.reshape(-1, {12: 144, 13: 176, 14: 210, 8: 272}[t]) if t != 8 else ():
        if t in (12, 13):
            d, dm = f16(b[:4]); s, m = scales(b[4:16]); q = b[16 if t == 12 else 48:].reshape(4, 32); v = np.stack([q & 15, q >> 4], 1).reshape(8, 32).astype(int)
            if t == 13: v += np.stack([(b[16:48] >> i) & 1 for i in range(8)]).astype(int) << 4
            out.append((d * s[:, None] * v - dm * m[:, None]).ravel())
        else:
            l, h, s, d = b[:128].reshape(2, 2, 32), b[128:192].reshape(2, 32), b[192:208].view(np.int8).astype(float), f16(b[208:210])[0]; v = []
            for g in range(2):
                for i in range(4): x = l[g, i & 1]; v.append(((x >> 4 if i > 1 else x & 15) | ((h[g] >> 2 * i) & 3) << 4).astype(int) - 32)
            out.append((d * np.repeat(s, 16) * np.concatenate(v)))
    return np.concatenate(out)

D=tempfile.mkdtemp(); subprocess.run([sys.argv[1],'make',HERE+'/../lamp/loops.txt',HERE+'/../lamp/rows.txt','-o',D+'/m.canary'],check=True); subprocess.run([sys.argv[1],'object',D+'/m.canary','-o',D+'/m.o'],check=True); subprocess.run(['gcc','-shared','-o',D+'/m.so',D+'/m.o'],check=True); lib=ctypes.CDLL(D+'/m.so')
kv,T,base=gguf_.rd(sys.argv[2]); F=np.memmap(sys.argv[2],np.uint8,'r'); u=ctypes.c_uint64; B={12:144,13:176,14:210,8:272}
W={n:(d,t,base+o) for n,d,t,o in T}; g=lambda k: kv['qwen35.'+k]; E=g('embedding_length'); L=g('block_count'); NH=g('attention.head_count'); KV=g('attention.head_count_kv'); I=g('ssm.inner_size') if 'qwen35.ssm.inner_size' in kv else E; H=g('ssm.time_step_rank'); G=g('ssm.group_count')
def call(f,*a):
    x=[]
    for b in a: x+= [b.ctypes.data_as(ctypes.c_void_p),u(b.size)] if isinstance(b,np.ndarray) else [u(b)]
    r=getattr(lib,f)(*x); assert r==1,(f,[getattr(b,'size',b) for b in a])
def f32(n): d,t,o=W[n]; assert t==0; return np.frombuffer(F[o:o+4*int(np.prod(d))].tobytes(),'<f4').copy()
def mat(n,x):
    d,t,o=W[n]; k=d[0]//256; assert len(x)==d[0]; q=np.zeros(k*292,np.uint8); call('lamp_blocks',x,q); y=np.zeros(d[1],np.float32); call('lamp_rows',F[o:o+k*B[t]*d[1]],q,y); return y
def embed(i): d,t,o=W['token_embd.weight']; s=d[0]//256*B[t]; return plain(t,np.array(F[o+i*s:o+(i+1)*s])).astype(np.float32)
P={n:f32(n) for n,(d,t,o) in W.items() if t==0}
class S: pass
def fresh():
    s=S(); s.c=[np.zeros(3*(2*128*G+128*H),np.float32) for _ in range(L)]; s.m=[np.zeros((H,16384),np.float32) if (i+1)%4 else None for i in range(L)]; s.k=[np.zeros((KV,512,256),np.float32) if not (i+1)%4 else None for i in range(L)]; s.v=[np.zeros((KV,512,256),np.float32) if not (i+1)%4 else None for i in range(L)]; s.at=0; return s
def step(s,tok):
    x=embed(tok); cs=np.zeros(64,np.float32); call('lamp_angles',cs,s.at)
    for i in range(L):
        b=f'blk.{i}.'; r=x.copy(); call('lamp_norm',x,P[b+'attn_norm.weight'])
        if (i+1)%4:
            a=mat(b+'attn_qkv.weight',x); z=mat(b+'attn_gate.weight',x); be=mat(b+'ssm_beta.weight',x); al=mat(b+'ssm_alpha.weight',x); call('lamp_sigmoid',be); call('lamp_stays',al,P[b+'ssm_dt.bias'],P[b+'ssm_a']); call('lamp_short',s.c[i],P[b+'ssm_conv1d.weight'],a); call('lamp_silu',a); n=128*G; call('lamp_unit',a[:2*n]); o=np.zeros(128*H,np.float32)
            for h in range(H):
                j=h%G; p=np.concatenate([a[n+j*128:n+j*128+128],a[j*128:j*128+128],a[2*n+h*128:2*n+h*128+128],al[h:h+1],be[h:h+1]]).astype(np.float32); call('lamp_head',s.m[i][h],p); o[h*128:h*128+128]=p[256:384]
            call('lamp_norm',o,P[b+'ssm_norm.weight']); call('lamp_silu',z); call('lamp_times',o,z); x=mat(b+'ssm_out.weight',o)
        else:
            q=mat(b+'attn_q.weight',x).reshape(NH,2,256); k=mat(b+'attn_k.weight',x); v=mat(b+'attn_v.weight',x); ga=q[:,1].copy().ravel(); q=q[:,0].copy().ravel(); call('lamp_norm',q,P[b+'attn_q_norm.weight']); call('lamp_norm',k,P[b+'attn_k_norm.weight']); call('lamp_turn',q,cs); call('lamp_turn',k,cs); s.k[i][:,s.at]=k.reshape(KV,256); s.v[i][:,s.at]=v.reshape(KV,256); o=np.zeros(NH*256,np.float32); t=s.at+1
            for h in range(NH): p=np.zeros(512+t,np.float32); p[:256]=q[h*256:h*256+256]; e=h*KV//NH; call('lamp_look',p,s.k[i][e,:t].copy().ravel(),s.v[i][e,:t].copy().ravel()); o[h*256:h*256+256]=p[256:512]
            call('lamp_sigmoid',ga); call('lamp_times',o,ga); x=mat(b+'attn_output.weight',o)
        call('lamp_add',x,r); r=x.copy(); call('lamp_norm',x,P[b+'post_attention_norm.weight']); a=mat(b+'ffn_gate.weight',x); c=mat(b+'ffn_up.weight',x); call('lamp_silu',a); call('lamp_times',a,c); x=mat(b+'ffn_down.weight',a); call('lamp_add',x,r)
    s.at+=1; call('lamp_norm',x,P['output_norm.weight']); return x
def logits(x): return mat('output.weight' if 'output.weight' in W else 'token_embd.weight',x)
from llama_cpp import Llama
exact = '--exact' in sys.argv; bad = 0; C = {}
def dense(n):
    d, t, o = W[n]; k = d[0] // 256 * B[t]; out = np.empty((d[1], d[0]), np.float32)
    for i in range(d[1]): out[i] = plain(t, np.array(F[o + i * k:o + i * k + k]))
    return out
m = Llama(sys.argv[2], n_ctx=512, verbose=False, logits_all=True, n_threads=2); tk = m.tokenize(b'The capital of Yukon is Whitehorse. A canary in a coal mine', add_bos=False); m.eval(tk)
s = fresh(); A = [logits(step(s, t)) for t in tk]
if exact:
    def mat(n, x):
        if n not in C: C[n] = dense(n)
        return (C[n] @ x).astype(np.float32)
    s = fresh(); X = [logits(step(s, t)) for t in tk]
rms = lambda a: float(np.sqrt(np.mean(a.astype(np.float64) ** 2)))
for i in range(len(tk)):
    l = A[i]; r = np.array(m.scores[i])[:len(l)]; c = np.corrcoef(l, r)[0, 1]; near = r.max() - r[l.argmax()]; w = c < .994 or near > 1; t = ''
    if exact: a, b = rms(l - X[i]), rms(r - X[i]); w |= a > 1.5 * b; t = f', away from the exact ones by {a:.3f}, llama.cpp by {b:.3f}'
    bad += w; print('WRONG' if w else 'good ', i, 'next word', l.argmax(), r.argmax(), f'alike {c:.5f}{t}', flush=True)
print(f'{bad} wrong'); sys.exit(bool(bad))
