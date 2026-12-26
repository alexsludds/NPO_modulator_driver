"""Device sizing from the electrical values: resistors (rppd 260 ohm/sq + 70 ohm.um contacts, rsil 7 ohm/sq + 9 ohm.um) and MIM caps (1.5 fF/um2 + 40 aF/um)."""
import json, os, math
V = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "sim", "values.json")))
g5 = lambda v: round(round(v/.005)*.005, 3); gw = lambda v: round(math.ceil(v/.1-1e-9)*.1, 3)
def res(R, I=0., wmin=2., wmax=60.):
    """(type, w, l) for R ohm carrying I mA dc; w from the 1.2 mA/um limit (derated to 1.0; rsil contacts 0.8)"""
    w = gw(max(wmin, I/1.0, 200.5/R))
    if w <= wmax and (R > 12 or w <= 36 and I > 2 and wmax): return ("rppd", w, g5((R*w-70)/260))
    w = gw(max(wmin, I/.8, 12.5/R)); return ("rsil", w, g5((R*w-9)/7))
def rval(k): t, w, l = k; return (260*l+70)/w if t == "rppd" else (7*l+9)/w
def mim(C, h=None):
    """(w, l) um of a MIM of C farad; square unless height h is given"""
    C = C*1e15; f = lambda a, b: 1.5*a*b+.04*2*(a+b)
    if h is None: a = (-.16+math.sqrt(.16**2+6*C))/3; a = round(a*20)/20; return (a, a)
    a = (C-.08*h)/(1.5*h+.08); return (round(a*20)/20, h)
def cval(k): return (1.5*k[0]*k[1]+.08*(k[0]+k[1]))*1e-15
def sizes(V=V):
    """drawn geometry of every R and C: R[name] = (type, w, l), M[name] = (w, l)"""
    I, mA = V['I'], 1e3; par = lambda t, w, r: (t, w, g5((r*w-(70 if t == "rppd" else 9))/(260 if t == "rppd" else 7)))
    R = dict(RE=par("rppd", max(12. if V['RE'] < 38.5 else 11.3, gw(201/V['RE'])), V['RE']), RT=par("rppd", 20., .15/I), RSN=("rppd", 12., .5), RCC=("rppd", 8., .5), RCD=("rsil", 2.5, g5((2.5*V.get('Rcd', 15.)-9)/7)) if V.get('Rcd', 15.) < 30 else ("rppd", gw(200.5/V['Rcd']), g5((gw(200.5/V['Rcd'])*V['Rcd']-70)/260)), RBT=("rppd", 2., .5), RB=par("rppd", 50., V['Rbt']), RI=par("rppd", 20., V['Rt']),
             RTR=par("rppd", 4., .75/I), RTRB=par("rppd", 4., 75.), RBH=("rppd", 2., 7.42), RIN=par("rppd", 12., 50.), R3=par("rppd", 30., V['R3']) if V['R3'] < 11 else res(V['R3'], V['I3']/2*mA), RL3=res(V['RL3'], V['VT1']/2/V['RL3']*mA*.7, 6.), RTP=res(.3/V['I3'], V['I3']/2*mA))
    M = dict(CB=(50., 12.), CDE=mim(2*V['Cde']) if V['Cde'] < 45e-15 else mim(2*V['Cde'], 7.6), CSN=(16.3, 16.3), CT=(18.3, 18.3), CZ=(88., 32.), CV=(18., 18.), C3=mim(2*V['C3'], 11.) if V['C3'] > 9e-14 else mim(2*V['C3']))
    for k in "12":
        il, ih = V[f'I{k}L']/2*mA, V[f'I{k}H']/2*mA
        R[f'R{k}L'] = res(V[f'R{k}L'], il); R[f'R{k}H'] = res(V[f'R{k}H'], 0, 2., 15. if V[f'R{k}H'] > 15 else 0); R[f'RL{k}'] = res(V[f'RL{k}'], il+ih, 4.); R[f'RTL{k}'] = res(150/il, il); R[f'RTH{k}'] = res(150/ih, ih); R[f'RTE{k}'] = res(.15/V[f'IE{k}'], V[f'IE{k}']*mA); M[f'C{k}H'] = mim(2*V[f'C{k}H'])
    R['Rbd'] = ('rsil', 2.5, g5((2.5*V['Rbd']-9)/7)) if V['Rbd'] < 30 else res(V['Rbd'], 0, 2.); return R, M
def nf(I): return max(1, min(10, math.ceil(I/1.25e-3-1e-9)))         # sink fingers
