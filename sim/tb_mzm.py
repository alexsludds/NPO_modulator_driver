"""Time/frequency testbench with the travelling-wave MZM: electro-optic response, optical eye, junction bias."""
from outstage import *
VPL = np.array([[0, .75], [1, 1.02], [2, 1.26], [3, 1.56], [4, 1.78], [5, 1.88], [6, 1.90]]); _v = np.linspace(-.8, 8, 881); _n = 1/np.interp(_v, VPL[:, 0], VPL[:, 1]*1.50/1.56); _phi = np.concatenate([[0], np.cumsum((_n[1:]+_n[:-1])/2*np.diff(_v))])*np.pi/10
def phase_law(m):
    """phase (rad per mm) of one arm vs reverse bias. Default: slope 1/VpiL(V) after arXiv 2611.35453 (Fig. S5b shape, scaled to the measured 1.50 V cm at -3 V); law = "sqrt": the earlier assumed modulator"""
    if m.get('js'): from junction import phase; f = phase(m['js']); return lambda v: f(np.asarray(v)-m.get('Va', 0.))          # lightly doped junction, anode at Va
    if m.get('law') != "sqrt": return lambda v: np.interp(v, _v, _phi)*1.5/m['VpiL']
    g=lambda v:np.sqrt(np.maximum(1+v/m['Vbi'],0.05)); s=(g(4.8)-g(2.8))/2
    return lambda v:np.pi/(m['VpiL']*10)*g(v)/s          # rad per mm (VpiL in V.cm)
def ac(fmax=100e9,n=100,m=None,**k):
    net,p=core(**k); mz,M=mzm(p,m); N=M['nseg']
    drv=f"Vsp sp 0 dc {p['VBB']} ac 0.5\nVsn sn 0 dc {p['VBB']} ac -0.5\nRsp sp ippad 50\nRsn sn inpad 50\n"
    v=[f"{q}(jp{i})-{q}(jn{i})" for i in range(N) for q in ("vr","vi")]
    d=run(net+"\n"+mz+"\n"+drv,f"ac lin {n} {fmax/n} {fmax}",v+["vr(oppad)-vr(onpad)","vi(oppad)-vi(onpad)","vr(ippad)-vr(inpad)","vi(ippad)-vi(inpad)"])
    f=d[:,0]; V=d[:,1:1+2*N:2]+1j*d[:,2:2+2*N:2]; z=(np.arange(N)+.5)*M['len']/N
    eo=(V*np.exp(-2j*np.pi*f[:,None]*(M['len']-z)*1e-3*M['ng']/2.998e8)).mean(1)
    return f,eo,d[:,2*N+1]+1j*d[:,2*N+2],2*(d[:,2*N+3]+1j*d[:,2*N+4])-1
def bessel4(fbw):
    """two (w0, Q) sections of a 4th-order Bessel low-pass, -3 dB at fbw"""
    from scipy.signal import bessel
    _, p, _ = bessel(4, 2*np.pi*fbw, analog=True, norm="mag", output="zpk"); p = p[p.imag > 0]; return [(abs(q), abs(q)/(-2*q.real)) for q in p]
def prbs(n,order=7,seed=1):
    r=[(seed>>i)&1 for i in range(order)]; taps={7:(6,5),9:(8,4),11:(10,8)}[order]; o=[]
    for _ in range(n): b=r[taps[0]]^r[taps[1]]; o.append(r[-1]); r=[b]+r[:-1]
    return np.array(o)
def wave(levels,T,tr):
    t=[0];y=[levels[0]]
    for i in range(1,len(levels)):
        if levels[i]!=levels[i-1]: t+=[i*T-tr/2,i*T+tr/2]; y+=[levels[i-1],levels[i]]
    t.append(len(levels)*T); y.append(levels[-1]); return np.array(t),np.array(y)
def tran(baud=64e9,nsym=150,pam=2,vppd=1.0,m=None,dt=None,raw=None,extra=(),keep=None,**k):
    net,p=core(**k); mz,M=mzm(p,m); N=M['nseg']; T=1/baud
    if pam==2: lv=prbs(nsym)*2-1.
    else: a,b=prbs(nsym,9),prbs(nsym,11,5); lv=(2*a+(a^b))*2/3-1.
    if raw is not None: lv=raw
    t,y=wave(lv,T,min(0.4*T,8e-12)); A=vppd/2     # source EMF = 2x matched amplitude; single ended +-A/2*2
    pw=lambda s:" ".join(f"{a+20e-12:.6g} {p['VBB']+s*A*b:.6g}" for a,b in zip(t,y))
    drv="\n".join([f"Vsp sp 0 PWL(0 {p['VBB']+A*y[0]:.6g} {pw(1)})",f"Vsn sn 0 PWL(0 {p['VBB']-A*y[0]:.6g} {pw(-1)})","Rsp sp ippad 50","Rsn sn inpad 50"])
    sel=list(range(0,N)); dt=dt or min(T/30,.5e-12)
    d=run(net+"\n"+mz+"\n"+drv,f"tran {dt} {nsym*T+20e-12}",[f"v(j{s}{i})" for s in "pn" for i in sel]+["v(oppad)","v(onpad)","v(ippad)","v(inpad)"]+list(extra),post=f"linearize",keep=keep,timeout=580)
    t=d[:,0]; J=d[:,1:1+2*N]; ph=phase_law(M); z=(np.arange(N)+.5)*M['len']/N; dl=(M['len']-z)*1e-3*M['ng']/2.998e8
    phi=[sum(ph(np.interp(t-dl[i],t,J[:,i+q*N])) for i in range(N))*M['len']/N for q in (0,1)]
    dphi=phi[0]-phi[1]; P=.5*(1+np.sin(dphi))        # quadrature biased
    return dict(t=t,J=J,vod=d[:,2*N+1]-d[:,2*N+2],vop=d[:,2*N+1],von=d[:,2*N+2],vid=d[:,2*N+3]-d[:,2*N+4],P=P,dphi=dphi,T=T,lv=lv,x=d[:,2*N+5:])
def bw(f,x,ref=0): d=20*np.log10(abs(x)); d=d-d[ref]; i=np.argmax(d<-3); return f[i]/1e9 if d.min()<-3 else np.inf
def eye_metrics(r,skip=12):
    """vertical eye opening (fraction of outer amplitude) at best phase for NRZ, and extinction ratio"""
    t,T=r['t'],r['T']; best=(-9,0,0); n=len(r['lv'])
    for ph in np.linspace(0,1,33)[:-1]:
        for lag in range(0,16):
            k=np.arange(skip,n-18); y=np.interp((k+lag+ph)*T+20e-12,t,r['P']); L=r['lv'][k]
            lv=np.unique(L); g=[y[L==l] for l in lv]; o=min(b.min()-a.max() for a,b in zip(g[:-1],g[1:])); 
            A=g[-1].mean()-g[0].mean()
            if A>0 and o/A>best[0]: best=(o/A,10*np.log10(g[-1].mean()/max(g[0].mean(),1e-4)),(lag+ph)*T)
    return best
if __name__=="__main__":
    from concurrent.futures import ThreadPoolExecutor
    from da import summ
    db=lambda x:20*np.log10(abs(x))
    ex=ThreadPoolExecutor(6)
    J=dict(sp=ex.submit(sparam,120e9,120),ac=ex.submit(ac),n56=ex.submit(tran,56e9,180),n64=ex.submit(tran,64e9,180),n80=ex.submit(tran,80e9,200),p53=ex.submit(tran,53.125e9,220,4,0.9))
    f,s11,s21,s22,s12=J['sp'].result(); print(summ(f,s11,s21,s22)); D=s11*s22-s12*s21
    mu=(1-abs(s11)**2)/(abs(s22-D*np.conj(s11))+abs(s12*s21)); print("mu min %.3f at %.0f GHz"%(mu.min(),f[mu.argmin()]/1e9),"S12 max %.1f dB"%db(s12).max())
    f,eo,v,s=J['ac'].result(); print("driver->pad BW %.0f, E/O BW %.0f GHz (MZM included)"%(bw(f,v),bw(f,eo)))
    for n in ("n56","n64","n80","p53"):
        r=J[n].result(); k=r['t']>12*r['T']; e=eye_metrics(r)
        print(n,"Vpad %.2f Vppd  reverse bias %.2f..%.2f V  eye opening %.2f  ER %.1f dB"%(np.ptp(r['vod'][k]),r['J'][k].min(),r['J'][k].max(),e[0],e[1]))
