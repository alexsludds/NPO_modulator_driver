"""Output noise and SNR of the full driver (HBT VBIC noise + resistors; 50-ohm source noise included)."""
import sys, json, os; os.environ["NG_INIT"] = "option sparse\n"
from front import *
def onoise(fmax=150e9, n=75, front_only=False, **k):
    net, p = core(front_only=front_only, **k); o = "v(ippad,inpad)" if front_only else "v(oppad,onpad)"
    d = run(net+"\n"+SRC.format(v=p['VBI'], n=-.5)+("" if front_only else load(p)), f"noise {o} Vsp lin {n} {fmax/n} {fmax}", ["onoise_spectrum"], pre="", post="setplot noise1")
    return d[:, 0], d[:, 1]
def rms(f, s): s = np.where(np.isfinite(s), s, 0); return np.sqrt(np.trapezoid(s**2, f))
if __name__ == "__main__":
    f, s = onoise(**json.load(open(sys.argv[1]))); print(f[::10]/1e9, s[::10]*1e9, "nV/rtHz; integrated output noise %.2f mVrms" % (rms(f, s)*1e3))
