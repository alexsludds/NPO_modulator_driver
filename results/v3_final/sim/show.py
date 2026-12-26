"""print response, group delay and cursors of a saved parameter set"""
import sys, json; from front import *; from link import *; from outstage import sparam
db = lambda x: 20*np.log10(abs(x))
def cur(p): i = int(np.argmax(p)); return np.round(p[i % 32::32]/p[i], 3)[max(0, i//32-3):i//32+16]
if __name__ == "__main__":
    p = json.load(open(sys.argv[1])) if len(sys.argv) > 1 else {}; f, s, g = ac(160e9, 160, **p); h = g*trace(f); gd = -np.gradient(np.unwrap(np.angle(h)), f)/2/np.pi*1e12
    print(" f   drv  tot  S11  GD"); [print("%3d %5.1f %5.1f %5.1f %5.1f" % (f[i]/1e9, db(g[i]), db(h[i]), db(s[i]), gd[i])) for i in list(range(0, 10, 3))+list(range(9, 125, 6))]
    q = pulse(f, h); print("chain", isi(q), "\n", cur(q)); f, s11, s21, s22, s12 = sparam(160e9, 160); q = pulse(f, s21); print("reference output stage alone", isi(q), "\n", cur(q))
