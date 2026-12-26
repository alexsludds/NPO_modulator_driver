"""Minimal ngspice runner: run a netlist, return requested vectors as numpy arrays."""
import os, re, subprocess, tempfile, pathlib, shutil, fcntl, time, contextlib
import numpy as np
PDK = os.environ.get("PDK_ROOT_IHP", os.path.expanduser("~/eda/IHP-Open-PDK")) + "/ihp-sg13g2"
MODELS = PDK + "/libs.tech/ngspice/models"
NGSPICE = os.environ.get("NGSPICE", "ngspice")

@contextlib.contextmanager
def slot(n=int(os.environ.get("NG_SLOTS", 8))):
    """at most n transient simulations at a time over ALL processes of this project: too many at once exhaust the memory and crash the machine"""
    fs = [open(os.path.join(tempfile.gettempdir(), f"npo_ng_slot{i}"), "w") for i in range(n)]; got = False
    try:
        while not got:
            for f in fs:
                try: fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB); got = True; break
                except OSError: pass
            else: time.sleep(.3)
        yield
    finally: [f.close() for f in fs]

def run(net, analysis, vecs, pre="", post="", timeout=300, keep=None):
    """net: circuit cards. analysis: control line(s). vecs: ngspice expressions (real).
    Returns array [npts, 1+len(vecs)], first column = sweep."""
    d = tempfile.mkdtemp(prefix="ng_"); tr = analysis.startswith("tran")
    if tr and not os.environ.get("NG_SAVEALL"): pre += "\nsave " + " ".join(sorted(set(re.findall(r"[vi]\([^()]+\)", " ".join(vecs)))))        # keep only what is read back: the default stores every node, gigabytes on long patterns
    try:
        deck = f"""* auto
{net}
.control
set wr_singlescale
set numdgt=9
option numdgt=9
set num_threads=1
{pre}
{analysis}
{post}
wrdata out.txt {' '.join(vecs)}
quit
.endc
.end
"""
        pathlib.Path(d, "a.cir").write_text(deck)
        if keep: pathlib.Path(keep).write_text(deck)
        ini = pathlib.Path(d, ".spiceinit")
        ini.write_text("set ngbehavior=hsa\nset ng_nomodcheck\noption klu\n" + os.environ.get("NG_INIT", ""))
        with slot() if tr else contextlib.nullcontext(): p = subprocess.run([NGSPICE, "-b", "a.cir"], cwd=d, capture_output=True, text=True, timeout=timeout)
        f = pathlib.Path(d, "out.txt")
        if not f.exists():
            raise RuntimeError(p.stdout[-3000:] + p.stderr[-3000:])
        return np.loadtxt(f)
    finally:
        shutil.rmtree(d, ignore_errors=True)

def lib(corner="typ"):
    return f'.lib {MODELS}/cornerHBT.lib hbt_{corner}'
