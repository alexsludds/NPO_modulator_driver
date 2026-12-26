"""Reduce the measured test-board S-parameters to data/channel.npz. usage: channel_import.py <TA_6002_6003_IL_C6_C7_Terminated.s4p> [FEXT .s4p ...]
Source: R. Mellitz, B. Gore, T. Palkert (Samtec), "C2C Mezzanine Test Board Channels for 200 Gb/s PAM4", IEEE P802.3df, July 2022 - "research grade C2C test board measurements": 2 in Tachyon 100G + 1 mm connectors + BGA vias, 14 dB at 53.125 GHz
https://www.ieee802.org/3/df/public/tools/c2c/mellitz_3df_02_2207.zip"""
import sys, os, numpy as np
def read(fn):
    u, fmt, b = 1e9, "MA", []
    for l in open(fn, errors="ignore"):
        l = l.split("!")[0].strip()
        if l.startswith("#"): q = l[1:].upper().split(); u = dict(HZ=1, KHZ=1e3, MHZ=1e6, GHZ=1e9)[q[0]]; fmt = q[2]
        elif l: b += l.split()
    d = np.array(b, float).reshape(-1, 33); x, y = d[:, 1::2], d[:, 2::2]
    return d[:, 0]*u, {"RI": lambda: x+1j*y, "MA": lambda: x*np.exp(1j*np.radians(y)), "DB": lambda: 10**(x/20)*np.exp(1j*np.radians(y))}[fmt]().reshape(-1, 4, 4)
def sdd(s):
    """ports 1,3 -> 2,4"""
    p = (0, 2, 1, 3); q = s[np.ix_(range(len(s)), p, p)]; M = np.array([[1, -1, 0, 0], [0, 0, 1, -1]])/2**.5; return M@q@M.T
f, s = read(sys.argv[1]); m = sdd(s)[::5]; x = [sdd(read(a)[1])[::5, 1, 0] for a in sys.argv[2:]]
np.savez_compressed(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "channel.npz"), f=f[::5], s=m, fext=np.array(x)); print(len(f[::5]), f[0], f[-1], "IL at 53.125 GHz %.2f dB" % (-20*np.log10(abs(np.interp(53.125e9, f[::5], abs(m[:, 1, 0]))))))
