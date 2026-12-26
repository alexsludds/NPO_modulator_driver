"""Host-to-driver channel (measured board S-parameters extended to the wanted loss) and link metrics."""
import os, numpy as np; from scipy.special import erfc
FN = 53.125e9; BAUD = 106.25e9
def line(f, loss=15.0, skin=0.5, dc=0.3, tpd=0.0):
    """S21 of a matched trace. loss: dB at Nyquist; skin: share of it that follows sqrt(f), rest is dielectric ~f.
    Phase from causality: skin loss a*sqrt(f) has equal excess phase; dielectric loss b*f has the log-frequency (Djordjevic-Sarkar) phase."""
    f = np.asarray(f, float); Np = (loss-dc)/8.686; a = skin*Np*np.sqrt(np.abs(f)/FN); b = (1-skin)*Np*np.abs(f)/FN
    ph = a-b*(2/np.pi)*np.log(np.maximum(np.abs(f), 1e6)/FN)            # excess phase lag, bulk delay removed
    return 10**(-dc/20)*np.exp(-a-b-1j*np.sign(f)*(ph+2*np.pi*np.abs(f)*tpd))
_D = dict(np.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "channel.npz"))); _f = np.r_[0, _D["f"]]; _db = np.log(abs(_D["s"][:, 1, 0])); _ph = np.unwrap(np.angle(_D["s"][:, 1, 0])); _k = _D["f"] < 50e9
_tau = -np.polyfit(_D["f"][_k], _ph[_k], 1)[0]; _ph = _ph+_tau*_D["f"]; _db = np.r_[0.4*_db[0], _db]; _ph = np.r_[0, _ph-2*np.pi*np.round(_ph[0]/2/np.pi)]          # bulk delay removed
LMEAS = -8.686*float(np.interp(FN, _f, _db))
_m = _f > 75e9; _sa, _sp = [np.polyfit(_f[_m], y[_m], 1)[0] for y in (_db, _ph)]
def trace(f, loss=15.0, s11=None, meas=True):
    """voltage at the driver / SerDes voltage of a matched link. Measured board (13.9 dB at Nyquist, reflections included) times an ideal line making up the wanted loss; above 90 GHz extrapolated.
    s11 = (f, S11 of the driver): adds the re-reflection between driver and board"""
    f = np.asarray(f, float)
    if not meas: return line(f, loss)
    a = np.abs(f); x = np.maximum(a-_f[-1], 0); H = np.exp(np.interp(a, _f, _db)+_sa*x+1j*(np.interp(a, _f, _ph)+_sp*x)); d = loss-LMEAS; Np = d/8.686; q, b = .5*Np*np.sqrt(a/FN), .5*Np*a/FN
    H = H*np.exp(-q-b-1j*(q-b*(2/np.pi)*np.log(np.maximum(a, 1e6)/FN)))
    if s11 is not None:
        s22 = np.interp(a, _f[1:], _D["s"][:, 1, 1].real, right=0)+1j*np.interp(a, _f[1:], _D["s"][:, 1, 1].imag, right=0); g = np.interp(a, s11[0], np.real(s11[1]), right=0)+1j*np.interp(a, s11[0], np.imag(s11[1]), right=0); H = H/(1-s22*g)      # the added line sits on the SerDes side
    return np.where(f < 0, np.conj(H), H)
FTX = float(os.environ.get("FTX", 55e9))          # SerDes bandwidth; env FTX=70e9 for the faster-SerDes study
def serdes(f, f3=None):
    """SerDes output bandwidth: 4th-order Bessel-Thomson low-pass (55 GHz -> 4 ps 20-80 % edges), delay removed"""
    f3 = f3 or FTX; s = 1j*np.asarray(f, float)/f3*2.114; return 105/(105+105*s+45*s**2+10*s**3+s**4)*np.exp(s)
def txpulse(f, T):
    """one-symbol NRZ pulse at the SerDes output"""
    return T*np.sinc(f*T)*serdes(f)
PRE = 2                                     # Tx FFE: 2 pre-cursor taps, main, 2 post-cursor taps (3 + 1 was no better)
def ffe_taps(q, npre=PRE, nt=5, os_=32, reg=1e-3):
    """5-tap SerDes FFE for pulse response q (T/os_): regularised least squares, main tap = 1. Returns taps."""
    i0 = int(np.argmax(q)); best = None
    for i in range(i0-10, i0+14, 2):
        h = q[i % os_::os_]; n0 = i//os_; X = np.array([np.roll(h, j-npre) for j in range(nt)]).T; d = np.zeros(len(h)); d[n0] = h.max(); w = h.max()*np.sqrt(reg)*np.eye(nt); c, *_ = np.linalg.lstsq(np.vstack([X, w]), np.r_[d, np.zeros(nt)], rcond=None); e = ((X@c-d)**2).sum()
        if c[npre] > 0 and (best is None or e < best[0]): best = (e, c/c[npre])
    return best[1]
SMAX = 1.5                                  # 0.9 Vppd peak-limited SerDes with a 0.6 Vppd main tap: sum of |taps| <= 1.5
def rx_penalty(q, nf=15, npre=3, os_=32, sig=.7/6/3.414):
    """linear estimate of TDECQ (dB): noise enhancement + residual ISI after an MMSE 15-tap FFE + 1-tap DFE; q = pulse response including the receiver filter; noise relative to the settled outer level (sum of q)"""
    dc = q.reshape(-1, os_).sum(0).mean() if len(q) % os_ == 0 else q.sum()/os_; i0 = int(np.argmax(q)); best = 99.
    for i in range(i0-8, i0+9, 4):
        h = q[i % os_::os_]/dc; n0 = i//os_; X = np.array([np.roll(h, j-npre) for j in range(nf)]).T; keep = np.arange(len(h)) != n0+1; A = X[keep]*.373; d = np.zeros(len(h)); d[n0] = .373; d = d[keep]      # rms of the PAM4 levels for unit outer swing
        w = np.linalg.solve(A.T@A+sig**2*RNOISE[:nf, :nf], A.T@d); w = w/(X[n0]@w); e = ((A@w-d)**2).sum()+sig**2*(w@RNOISE[:nf, :nf]@w)+(.373*max(0, abs(X[n0+1]@w)-.3))**2; best = min(best, 5*np.log10(e/sig**2))
    return best
_g = np.linspace(0, 4, 2001)
def bess(f): s = 2.1139*1j*np.asarray(f)/FN; return 105/(105+105*s+45*s**2+10*s**3+s**4)
_h = abs(bess(_g*BAUD))**2; _r = np.array([(_h*np.cos(2*np.pi*_g*i)).sum() for i in range(15)]); RNOISE = (_r/_r[0])[abs(np.subtract.outer(range(15), range(15)))]
def ffe_rx(q, smax=None, os_=32):
    """5 Tx taps (main = 1) that minimise rx_penalty for the pulse q (receiver filter included) within the SerDes peak limit"""
    from scipy.optimize import minimize
    S = smax or SMAX; R = [np.roll(q, (k-2)*os_) for k in (0, 1, 3, 4)]; i0 = int(np.argmax(q)); w = slice(max(0, i0//os_-12)*os_, (i0//os_+36)*os_)
    def f(x): return rx_penalty((q+sum(a*r for a, r in zip(x, R)))[w])+20*max(0, 1+abs(x).sum()-S)+2*max(0, .5-(1+x.sum()))
    b = min((minimize(f, x0, method="Nelder-Mead", options=dict(maxfev=140, xatol=2e-3, fatol=2e-3)) for x0 in ([.03, -.15, -.02, 0], [.05, -.25, -.1, .02])), key=lambda r: r.fun).x
    return np.r_[b[:2], 1, b[2:]]
def Hffe(f, c, T, npre=PRE): return sum(a*np.exp(-2j*np.pi*f*(k-npre)*T) for k, a in enumerate(c))
def pulse(f, H, T=1/BAUD, os=32, span=64):
    """pulse response of H (sampled on uniform f grid without dc) at T/os"""
    F = np.fft.rfftfreq(os*span, T/os); h = np.interp(F, f, np.abs(H), right=0)*np.exp(1j*np.interp(F, f, np.unwrap(np.angle(H))))
    h[F > f[-1]] = 0; h = h*np.where(F > .8*f[-1], np.cos(np.clip((F-.8*f[-1])/(.2*f[-1]), 0, 1)*np.pi/2)**2, 1)
    h[0] = np.sign(np.real(H[0]))*abs(H[0]) if abs(H[0]) else 0; return np.fft.irfft(h*txpulse(F, T), os*span)*os/T
def isi(p, os=32, M=4, jit=0.05):
    """worst-case PAM-M eye: returns (peak-distortion opening, rms-ISI SNDR dB, main cursor) at the best phase, worst over +-jit UI"""
    i0 = int(np.argmax(p)); best = (-9, 0, 0); d = max(1, int(round(jit*os)))
    def q(i):
        s = p[(i % os)::os]; m = max(p[i % len(p)], 1e-9); r = np.abs(s).sum()-abs(m); r2 = (s**2).sum()-m**2
        return 1-(M-1)*r/m, 10*np.log10(m**2/r2), m
    for i in range(i0-os//2, i0+os//2):
        a = [q(i+e) for e in (-d, 0, d)]; o = min(x[0] for x in a)
        if o > best[0]: best = (o, min(x[1] for x in a), a[1][2])
    return best
LOT = np.r_[-.15, -.1, -.5, 1, -.6, -.2, [-.15]*4, [-.1]*5]; HIT = np.r_[.1, .25, .1, 1, .2, .3, [.15]*4, [.1]*5]        # P802.3dj reference receiver tap limits, as in tdecq.py
def dcval(H): return ((4*H[0]-H[1])/3).real          # points at df, 2 df
def with_dc(f, H): return np.r_[0, f], np.r_[dcval(H), H]
