"""DC transfer of the full chain: where does it compress? columns: input, then local gain at each point relative to small signal"""
import sys, json; from front import *
def sweep(amp=.5, n=41, **k):
    net, p = core(**k); v = p['VBI']; o = ["v(i1p)-v(i1n)", "v(z1p)-v(z1n)", "v(z2p)-v(z2n)", "v(ippad)-v(inpad)", "v(oppad)-v(onpad)"]
    d = run(net+"\n"+f"Vd d 0 0\nEp sp 0 vol='{v}+v(d)'\nEn sn 0 vol='{v}-v(d)'\nRsp sp rfp 50\nRsn sn rfn 50\n"+load(p), f"dc Vd {-amp} {amp} {2*amp/(n-1)}", o); return d
if __name__ == "__main__":
    d = sweep(**json.load(open(sys.argv[1]))); x = d[:, 1]; print("matched in Vpk | stage values (V diff) | gain/small-signal gain per stage")
    c = len(d)//2; g0 = [(d[c+1, i+1]-d[c-1, i+1])/(d[c+1, i]-d[c-1, i]) for i in range(1, 5)]
    for j in range(c, len(d), 2): print("%.3f |" % x[j], d[j, 2:].round(3), "|", [round((d[min(j+1, len(d)-1), i+1]-d[j-1, i+1])/(d[min(j+1, len(d)-1), i]-d[j-1, i])/g0[i-1], 2) for i in range(1, 5)])
