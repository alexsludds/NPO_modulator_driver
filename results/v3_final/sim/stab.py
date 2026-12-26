"""Stability: mu factor (differential / common mode) from 2-port S-parameters to 200 GHz, with supply inductance, plus large step ring-down."""
import sys, json, os; from design import *; from front import *; from concurrent.futures import ThreadPoolExecutor
def sp(mode="d", fmax=200e9, n=200, **k):
    net, p = core(**k); s = -.5 if mode == "d" else .5; v = p['VTT']
    e = (lambda a, b: [f"vr({a})-vr({b})", f"vi({a})-vi({b})"]) if mode == "d" else (lambda a, b: [f"(vr({a})+vr({b}))/2", f"(vi({a})+vi({b}))/2"]); m = 1 if mode == "d" else 2
    a = f"ac lin {n} {fmax/n} {fmax}"; V = e("rfp", "rfn")+e("oppad", "onpad"); c = lambda d, i: m*(d[:, i]+1j*d[:, i+1])
    d1 = run(net+"\n"+SRC.format(v=p['VBI'], n=s)+load(p), a, V)
    d2 = run(net+"\n"+f"Vsp sp 0 {p['VBI']}\nRsp sp rfp 50\nRsn sp rfn 50\nVop so 0 dc {v} ac .5\nVon sn 0 dc {v} ac {s}\nRLp oppad so 50\nRLn onpad sn 50", a, V)
    return d1[:, 0], 2*c(d1, 1)-1, 2*c(d1, 3), 2*c(d2, 3)-1, 2*c(d2, 1)
def mu(s11, s21, s22, s12): D = s11*s22-s12*s21; return np.minimum((1-abs(s11)**2)/(abs(s22-D*np.conj(s11))+abs(s12*s21)), (1-abs(s22)**2)/(abs(s11-D*np.conj(s22))+abs(s12*s21)))
def ring(mode, **k):
    """0.6 V input step; residual oscillation 0.7-1 ns later"""
    net, p = core(**k); b = p['VBI']; s = -1 if mode == "d" else 1
    d = run(net+"\n"+f"Vsp sp 0 PULSE({b} {b+.15} 20p 3p 3p 5n 9n)\nVsn sn 0 PULSE({b} {b+s*.15} 20p 3p 3p 5n 9n)\nRsp sp rfp 50\nRsn sn rfn 50\n"+load(p), "tran 0.5p 1n 0 0.5p", ["v(oppad)", "v(z1p)", "v(z2p)", "v(ippad)"], post="linearize"); q = d[d[:, 0] > .7e-9]; assert d[-1, 0] > .99e-9
    x = q[:, 1:]; t = q[:, 0]; return np.array([np.ptp(y-np.polyval(np.polyfit(t*1e9, y, 2), t*1e9)) for y in x.T]).max()
if __name__ == "__main__":
    RES = os.path.dirname(os.path.abspath(__file__))+"/../results"; J = [(c, m, r) for r in ("ideal", "rails") for c in ("typ", "all_slow", "all_fast") for m in "dc"]
    def f(j):
        a = par(**CORN[j[0]], rails=j[2] == 'rails'); r = sp(j[1], **a); u = mu(*r[1:]); q = r[0] > 0; db = lambda x: 20*np.log10(abs(x)); i = int(u.argmin()); lo = r[0] < 54e9
        return dict(mu=float(u.min()), f=r[0][i]/1e9, S22=float(db(r[3])[lo].max()), S12=float(db(r[4]).max()), S21pk=float(db(r[2]).max()), ring_uV=float(ring(j[1], **a)*1e6))
    with ThreadPoolExecutor(4) as ex: R = {"_".join(j): r for j, r in zip(J, ex.map(f, J))}
    json.dump(R, open(RES+"/stability.json", "w"), indent=1); [print(k, {a: round(b, 3) for a, b in v.items()}) for k, v in R.items()]
