"""OMA - TDECQ at transistor level, phase-shifter loss included, link trained for the best OMA - TDECQ under a TDECQ cap. usage: oma.py set.json tag corner,corner|all [cap typ, cap corners]
set.json: parameter overrides (or the list written by omafast.py), appends to results/oma_<tag>.jsonl"""
from corners import *; from omafast import ev, loss; from concurrent.futures import ProcessPoolExecutor
def go(a):
    s, tag, c, cap = a; s = {k: v for k, v in s.items() if k not in ("td", "er", "c")}
    try:
        f = ev({**s, "c": c, "td": cap-.1}, nfev=300); q = link4({**par(), **s}, c, 1.5, n=4, sw=.5, ermin=3.6, wo=1., tdmax=cap, x0=np.array(f["x"])); l = loss({**par(), **s})
        r = dict(c=c, cap=cap, tdecq=q["tdecq"], oma=q["oma_dB"], er=q["er"], loss=l, net=q["oma_dB"]-q["tdecq"]-l, swing=q["swing"], fast=f["net"], Jmin=q["Jmin"], Jmax=q["Jmax"], taps=q["taps"], x=q["x"]); open(f"{RES}/oma_{tag}.jsonl", "a").write(json.dumps(dict(set=s, **r))+"\n"); return r
    except Exception as e: return dict(c=c, err=repr(e)[-250:])
if __name__ == "__main__":
    s = json.load(open(sys.argv[1])); s = s[1] if isinstance(s, list) else s; C = list(CORN) if sys.argv[3] == "all" else sys.argv[3].split(","); caps = [float(v) for v in sys.argv[4].split(",")] if len(sys.argv) > 4 else [2.2, 2.2]
    with ProcessPoolExecutor(int(os.environ.get("NW", 5))) as ex:
        for r in ex.map(go, [(s, sys.argv[2], c, caps[0] if c == "typ" else caps[1]) for c in C]): print({k: round(v, 2) if isinstance(v, float) else v for k, v in r.items() if k not in ("taps", "x")}, flush=True)
