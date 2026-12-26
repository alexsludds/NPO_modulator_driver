"""Design values as drawn (results/drawn.json, written by layout/drawn.py from sim/values.json) and PVT corner definitions."""
import json, os
H = os.path.dirname(os.path.abspath(__file__)); f = os.path.join(H, "..", "results", "drawn.json"); D = json.load(open(f if os.path.exists(f) else os.path.join(H, "values.json")))
NOM = dict(VCC=2.7, VTT=D["VTT"], VT1=D["VT1"], VCAS=2.35); LV, HV = [{k: v*s for k, v in NOM.items()} for s in (.95, 1.05)]
S = dict(slow=dict(corner="wcs", T=100), fast=dict(corner="bcs", T=0))
CORN = dict(typ={}, hbt_slow=dict(corner="wcs"), hbt_fast=dict(corner="bcs"), T0=dict(T=0), T100=dict(T=100), R_hi=dict(k_r=1.1), R_lo=dict(k_r=.9), C_hi=dict(k_c=1.1), C_lo=dict(k_c=.9), V_lo=LV, V_hi=HV,
            all_slow=dict(**S["slow"], k_r=1.1, k_c=1.1, **LV), all_fast=dict(**S["fast"], k_r=.9, k_c=.9, **HV))
def par(**k): return {**D, **k}
