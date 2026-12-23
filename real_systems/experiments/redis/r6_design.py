"""Design of the ledger controller in simulation, on the R5d traces and the full-length MSR versions only
(docs/PLAN_R6.md). Not a result of the paper. Argument: a folder with long/msr_*.npy (int32 key numbers)."""
import sys,numpy as np,json,collections
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0,'.')
from experiments.redis.ghost import Ghost
S=sys.argv[1];W=20000
def job(a):
    name,path,f,seed,start=a
    ids=np.load(path).astype(np.int32);d=len(np.unique(ids));cap=int(f*d);n=len(ids)//W;nid=ids.max()+1
    win=[ids[i*W:(i+1)*W] for i in range(n)]
    t=lambda i:1000.+i
    st=[]
    for p in(0,1):
        g=Ghost(cap,p,nid,seed);st.append(np.array([g.run(win[i],t(i),W)[0] for i in range(n)]))
    gh={}
    for s in (4,8,16):
        gs=[Ghost(cap//s,p,nid,seed+9) for p in(0,1)]
        gh[s]=np.array([[g.run(win[i],t(i),W,s)[0]*s for i in range(n)] for g in gs])
    res={'lru':st[0][5:].sum(),'lfu':st[1][5:].sum(),'win':np.minimum(*st)[5:].sum(),'n':W*(n-5)}
    for s in gh:
        for al in (.02,.05,.1,.2,.5,1):
            srv=Ghost(cap,start,nid,seed);cur=start;A=0;m=0;sw=0
            for i in range(n):
                x=srv.run(win[i],t(i),W)[0]
                if i>=5:m+=x
                A=max(0,A+gh[s][cur][i]-gh[s][1-cur][i])
                if A>al*cap: cur=1-cur;srv.switch(cur,t(i+1));A=0;sw+=1
            res[s,al]=m;res['sw',s,al]=sw
    return name,f,start,res


if __name__=='__main__':
    T=[x for x in json.load(open('results/r5/trace_selection.json'))['candidates'] if x['selected']]
    J=[(c['trace'],f"experiments/redis/traces/real/{c['trace']}.npy",f,1,s) for c in T for f in(.1,.3) for s in(0,1)]
    J+=[('L'+m,f'{S}/long/{m}.npy',f,1,s) for m in('msr_hm_0','msr_prn_0','msr_proj_0','msr_prxy_0') for f in(.1,.3) for s in(0,1)]
    with ProcessPoolExecutor(7) as ex:R=list(ex.map(job,J))
    for grp,sel in(('1M',lambda n:n[0]!='L'),('long',lambda n:n[0]=='L')):
        print('==',grp)
        for st in(0,1):
            Q=[(n,f,r) for n,f,s,r in R if s==st and sel(n)]
            reg=lambda k:np.mean([100*(r[k]-min(r['lru'],r['lfu']))/r['n'] for _,_,r in Q])
            print('start',st,'lru %.3f lfu %.3f win %.3f'%(reg('lru'),reg('lfu'),reg('win')))
            for s in(4,8,16):print(' s',s,' '.join('%g:%.3f(%.1f)'%(al,reg((s,al)),np.mean([r['sw',s,al] for _,_,r in Q])) for al in(.02,.05,.1,.2,.5,1)))
    for n,f,s,r in R:
        b=min(r['lru'],r['lfu']);z=lambda k:100*(r[k]-b)/r['n']
        print(n,f,s,'lru %.2f lfu %.2f win %.2f | '%(z('lru'),z('lfu'),z('win')),' '.join('%g:%.2f(%d)'%(al,z((8,al)),r['sw',8,al]) for al in(.05,.1,.2,.5)))
