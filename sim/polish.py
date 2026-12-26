"""Final tuning on the large-signal 106 GBd PAM4 waveform into 50 ohm: settled outer swing (7 threes / 6 zeros, the IEEE OMA definition) and TDECQ-type penalty after the 15-tap FFE + 1-tap DFE reference receiver.
usage: polish.py in.json out.json generations [seed]"""
import sys, json, os, time; from concurrent.futures import ThreadPoolExecutor
import opt; from opt import *; from tb import tran, meas, symbols; import opt_rx; from opt_rx import receive, Q
LS = Q.pattern(symbols(4, 170))
def big(p, m, lv=LS, **k):
    r = tran(lv=lv, taps=m['taps'], pre=PRE, s11=m['sfs'], **{**dict(timeout=500, vtx=opt.VEFF), **p, **k}); q, w = receive(r['t'], .5+r['y']/12, lv); e = meas(**r); g = w['g']; T = r['T']
    f = lambda k0, c: np.interp((k0+q['d']+np.linspace(-1, 1, 33)+c)*T, r['t'], r['y']).mean(); lvl = f(63, 0)-f(69, .5); y = r['y'][r['t'] > 2*T]
    return dict(outer=lvl, tdecq=q['tdecq'], height=e['height'], eyeouter=e['swing'], RLM=e['RLM'], sndr=e['sndr'], pp=np.ptp(y), q=q, r=r, w=w)
def ev(x):
    try:
        p = full(x); m = metric(p, True); e = big(p, m); P = {**F, **p}
        o = opt_rx.optical(m['taps'], m=mzpar(P), off=(10.,), lv=LS, vtx=opt.VEFF, s11=m['sfs'], timeout=300, **p)[0][0]; e.update(o_tdecq=o['tdecq'], o_er=o['er'], o_oma=o['oma_dB'])
        c = e['tdecq']-.6*e['height']+25*max(0, np.log(4.03/e['outer']))+8*max(0, .93-e['RLM'])+.08*max(0, m['s11']+11)+.08*max(0, m['s22']+6)+40*max(0, m['pw']-.59)+2*m['pw']+.12*max(0, 7.5-(m['pk']-m['pk_lo']))+10*np.sum(np.clip(-x, 0, 9)**2+np.clip(x-1, 0, 9)**2)
        c += 6*sum(max(0, d-(P['VCC']-l))+max(0, h-d) for d, l, h in ((P['RL1']*(P['I1L']+P['I1H'])/2, 2.40, .13), (P['RL2']*(P['I2L']+P['I2H'])/2, 2.27, .28))); return c, e, m
    except Exception as ex: return 99., {}, dict(err=repr(ex)[:200])
sh = lambda r: "cost %.3f " % r[0]+(" ".join("%s %.3f" % (k, r[1][k]) for k in ("outer", "tdecq", "height", "eyeouter", "RLM", "pp"))+" pw %.3f s11 %.1f s22 %.1f pk %.1f/%.1f txpk %.2f" % tuple(r[2][k] for k in ("pw", "s11", "s22", "pk", "pk_lo", "txpk")) if r[1] else str(r[2]))
if __name__ == "__main__":
    p0 = json.load(open(sys.argv[1])); x = np.array([np.log(p0[k]/l)/np.log(h/l) for k, (l, h, _) in B.items()]); rng = np.random.default_rng(int(sys.argv[4]) if len(sys.argv) > 4 else 0); nw = int(os.environ.get("NW", 8)); sg = float(os.environ.get("SG", .06)); t = time.time()
    with ThreadPoolExecutor(nw) as ex:
        best = ev(x); C = [(best[0], x)]; print("start %.0fs" % (time.time()-t), sh(best), flush=True)
        for g in range(int(sys.argv[3])):
            C.sort(key=lambda a: a[0]); el = C[:5]; mean = sum(w*e[1] for w, e in zip((.4, .25, .15, .12, .08), el))/sum((.4, .25, .15, .12, .08)[:len(el)])
            X = [mean+sg*rng.standard_normal(len(x))+(.7*(el[rng.integers(len(el))][1]-el[rng.integers(len(el))][1])) for _ in range(nw)]; R = list(ex.map(ev, X)); C += [(r[0], y) for r, y in zip(R, X)]; j = int(np.argmin([r[0] for r in R]))
            if R[j][0] < best[0]: best, x = R[j], X[j]; json.dump(full(x), open(sys.argv[2], "w"), indent=1); sg *= 1.05
            else: sg *= .9
            print(g, "%.0fs" % (time.time()-t), sh(best), "sg %.3f" % sg, flush=True)
