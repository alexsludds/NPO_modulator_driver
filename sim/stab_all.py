"""Differential and common-mode mu factor to 200 GHz at every PVT corner and at minimum / maximum boost, plus the emitter-capacitor damping margin."""
from stab import *
if __name__ == "__main__":
    J = [(c, b, m, {}) for c in CORN for b in (.05, 1., 1.5) for m in "dc"]+[("all_fast", 1.5, "d", x) for x in (dict(Rcd=par()["Rcd"]*.7), dict(Cde=par()["Cde"]*1.3), dict(Rcd=par()["Rcd"]*.7, Cde=par()["Cde"]*1.2))]
    def f(j): r = sp(j[2], 200e9, 100, **par(**{**CORN[j[0]], "boost": j[1], **j[3]})); u = mu(*r[1:]); return float(u.min()), float(r[0][u.argmin()]/1e9), float(20*np.log10(abs(r[2]).max()))
    with ThreadPoolExecutor(8) as ex: R = list(ex.map(f, J))
    for c in CORN: q = [r for j, r in zip(J, R) if j[0] == c and not j[3]]; print("%-9s worst mu %.3f at %.0f GHz" % (c, *min(q)[:2]))
    for j, r in list(zip(J, R))[-3:]: print("margin", {k: float("%.3g" % v) for k, v in j[3].items()}, "mu %.3f at %.0f GHz, gain peak %.1f dB" % r)
    json.dump([dict(corner=j[0], boost=j[1], mode=j[2], mu=r[0], f=r[1]) for j, r in zip(J, R) if not j[3]], open(os.path.dirname(os.path.abspath(__file__))+"/../results/stab_all.json", "w"), indent=1)
