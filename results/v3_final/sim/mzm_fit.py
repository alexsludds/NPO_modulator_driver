"""Fit a junction-loaded travelling-wave line to the measured electro-optic response of a 2 mm silicon MZM and translate it to a dual-drive (one line per arm) electrode.
Source: X. Liu, F. Yu et al., "Beyond 100 GHz Silicon Mach-Zehnder Modulators Enabled by Spatially Selective Optimization", arXiv 2611.35453 (2026).
  measured : response at -1..-5 V (Fig. S5c, digitized into data/mzm_eo_measured.json), VpiL = 1.50 V cm at -3 V, on-chip loss 4.5 dB
  TCAD     : junction C(V) = 325 fF/mm at 0 V, ~200 at -3 V, 175 at -6 V; Rs = 2.1 ohm mm (Fig. S2, S3); bias dependence of VpiL (Fig. S5b), scaled here to the measured 1.50
  fitted   : electrode L, C, dielectric loss, termination; conductor loss set to 5 ohm/mm at 30 GHz (the response alone does not determine it)
The device is a single-ended series push-pull line: the two junctions are in series across it, so the line sees C/2 and 2 Rs."""
import json, os, numpy as np; from scipy.optimize import least_squares
H = os.path.dirname(os.path.abspath(__file__)); D = json.load(open(H+"/../data/mzm_eo_measured.json")); NG = 3.9; CJ = lambda v: 325e-15*(1+v/.9)**-.304; RSJ = 2.1
def eo(f, L, C, R30, tand, Rt, cj, rj, ln=2., n=60, Rs=50., Rdc=2.):
    """V across the junction averaged along the arm in the optical frame, relative to the matched source voltage; per-mm units"""
    w = 2*np.pi*f; Zs = Rdc+R30*np.sqrt(1j*f/30e9)*2**.5*.7071*1.0+1j*w*L; Y = 1j*w*C*(1-1j*tand)+1/(rj+1/(1j*w*cj)); g = np.sqrt(Zs*Y); g = np.where(g.real < 0, -g, g); Z = np.sqrt(Zs/Y); z = (np.arange(n)+.5)*ln/n
    r = (Rt-Z)/(Rt+Z); Zi = Z*(1+r*np.exp(-2*g*ln))/(1-r*np.exp(-2*g*ln)); Vi = 2*Zi/(Zi+Rs); a = Vi/(1+r*np.exp(-2*g*ln)); v = a[:, None]*(np.exp(-g[:, None]*z)+(r*np.exp(-2*g*ln))[:, None]*np.exp(g[:, None]*z))
    return (v*np.exp(-1j*w[:, None]*(ln-z)*1e-3*NG/2.998e8)).mean(1)/(1+1j*w*rj*cj), Zi, Z, g
if __name__ == "__main__":
    F = [(int(v), np.array([a for a, b in zip(d["f"], d["dB"]) if b is not None])*1e9, np.array([b for b in d["dB"] if b is not None])) for v, d in D.items()]
    def res(p, full=False):
        L, C, R30, td, Rt, off = p; o = []
        for v, f, m in F:
            q = lambda x: 20*np.log10(abs(eo(x, L*1e-9, C*1e-15, R30, td, Rt, CJ(v)/2, 2*RSJ)[0])); o.append(q(f)-q(np.array([1e8]))-m+off)
        return o if full else np.concatenate(o)
    r = least_squares(res, [.5, 100, 5, .02, 42, 0], bounds=([.2, 20, 4.99, 0, 25, -.5], [1.2, 250, 5.01, .15, 60, .5])); print("L nH/mm, C fF/mm, R30 ohm/mm, tand, Rterm, offset", r.x.round(3), "rms dB %.2f" % np.sqrt((r.fun**2).mean()))
    g = np.arange(1, 130)*1e9
    for (v, f, m), e in zip(F, res(r.x, True)):
        h = 20*np.log10(abs(eo(g, *r.x[:1]*1e-9, r.x[1]*1e-15, *r.x[2:5], CJ(v)/2, 2*RSJ)[0])); h -= h[0]; print(f"-{v} V: rms {np.sqrt((e**2).mean()):.2f} dB, f3dB model {g[np.argmax(h<-3)]/1e9:.0f}, measured {f[m<-3][0]/1e9:.0f} GHz")
    x = r.x; _, zi, z, ga = eo(np.array([53e9]), x[0]*1e-9, x[1]*1e-15, x[2], x[3], x[4], CJ(3)/2, 2*RSJ); print("53 GHz: Z %.1f%+.1fj, loss %.2f dB/mm, n %.2f" % (z[0].real, z[0].imag, 8.686*ga[0].real, ga[0].imag*1e3/(2*np.pi*53e9)*2.998e8))
    json.dump(dict(L=x[0]*1e-9, C=x[1]*1e-15, R30=x[2], tand=x[3], Rt=x[4]), open(H+"/../data/mzm_fit.json", "w"), indent=1)
