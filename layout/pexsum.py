"""Node capacitance of the front-end wiring from the Magic extraction (total per net; coupling to the other terminal of a drawn MIM left out)."""
import re, os, collections
H = os.path.dirname(os.path.abspath(__file__))+"/out/pex/"; S = dict(a=1e-3, f=1., p=1e3); t = collections.defaultdict(lambda: collections.Counter())
for l in open(H+"pexcell.spice"):
    m = re.match(r"^C\S+ (\S+) (\S+) ([\d.eE+-]+)([afp])", l)
    if m: a, b, v, u = m.groups(); v = float(v)*S[u]; t[a][b] += v; t[b][a] += v
if __name__ == "__main__":
    for n in "x1 el1 eh1 ch1 vb1 y1 bf1 z1 tl1 x2 el2 eh2 ch2 vb2 y2 bf2 z2 tl2 ep d tp".split():
        for s in ("p", ""):
            if n+s in t: c = t[n+s]; print("%-4s %6.1f fF " % (n+s, sum(c.values())), {k: round(v, 1) for k, v in c.most_common(6)}); break
