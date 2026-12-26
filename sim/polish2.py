"""Final tuning on transistor-level waveforms with the modulator attached: device values, modulator length / termination and offsets of the four Tx taps from the fast model's training evolve together (differential evolution with a shrinking step).
usage: polish2.py out.json generations seed in.json[:tap file] ...   -> out.json, out.taps.json"""
import sys, json, os, time; from tapfit import *
opt.TGT = 4.; K = list(B); enc = lambda p: np.array([np.log(p.get(k, s)/l)/np.log(h/l) for k, (l, h, s) in B.items()]); TS_ = .25          # tap offsets are scaled: 1 unit = 0.25
def ev(z):
    try:
        x, dt = z[:len(K)], z[len(K):]*TS_; p = full(np.clip(x, 0, 1)); P = {**F, **p}; m = metric(p, True); base = metric(p); base = base-(m["TD"]-.6*m["OMA"]+30*max(0, np.log(3.93/m["OS"])))        # everything in the fast cost except the waveform terms
        c = np.array(m["taps"]); c[[0, 1, 3, 4]] += dt; s = abs(np.delete(c, 2)).sum(); c[[0, 1, 3, 4]] *= min(1, .5/s)
        r = tran(lv=fr.LV, taps=c, pre=PRE, dut="mzm", m=mzpar(P), s11=m["sfs"], timeout=300, vtx=opt.VEFF, **p); y, ph = onmodel(r["t"], r["y"]), onmodel(r["t"], r["dphi"]); v, o, _ = fr.rxfast(.5*(1+np.sin(ph-np.radians(10)))); w = swing(y); o = 10*np.log10(o)
        return v-.6*o+30*max(0, np.log(4.05/w))+base+10*np.sum(np.clip(-x, 0, 9)**2+np.clip(x-1, 0, 9)**2), z, dict(TD=float(v), OMA=float(o), OS=float(w), pw=float(m["pw"]), s11=float(m["s11"]), pk=[float(m["pk_lo"]), float(m["pk"])], taps=c.round(4).tolist()), p
    except Exception as e: return 99., z, dict(err=repr(e)[:150]), None
if __name__ == "__main__":
    out, G, rng, nw = sys.argv[1], int(sys.argv[2]), np.random.default_rng(int(sys.argv[3])), int(os.environ.get("NW", 6)); sg = float(os.environ.get("SG", .03)); X = []; t0 = time.time()
    for f in sys.argv[4:]:
        p = json.load(open(f)); X.append(np.r_[enc(p), np.zeros(4)]); X.append(np.r_[enc(p), np.array([0, -.02, .015, .0])/TS_])
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(nw) as ex:
        C = sorted(ex.map(ev, X), key=lambda a: a[0]); [print("start %.3f" % c[0], c[2], flush=True) for c in C]
        for g in range(G):
            C = sorted(C, key=lambda a: a[0])[:12]; el = C[:6]; w = np.log(len(el)+.5)-np.log(np.arange(1, len(el)+1)); w /= w.sum(); mean = sum(a*e[1] for a, e in zip(w, el)); Y = []
            for i in range(2*nw):
                a, b = rng.integers(len(C), size=2); st = mean if i % 2 else C[rng.integers(min(3, len(C)))][1]; n = rng.standard_normal(len(st))*(rng.random(len(st)) < .4); Y.append(st+rng.uniform(.3, .8)*(C[a][1]-C[b][1])+sg*n)
            R = list(ex.map(ev, Y)); b0 = C[0][0]; C = sorted(C+R, key=lambda a: a[0]); sg *= 1.03 if C[0][0] < b0 else .93; q = C[0]; json.dump(q[3], open(out, "w"), indent=1); json.dump(q[2], open(out.replace(".json", ".taps.json"), "w")); print(g, "%.0fs" % (time.time()-t0), "%.3f" % q[0], q[2], "sg %.3f" % sg, flush=True)
