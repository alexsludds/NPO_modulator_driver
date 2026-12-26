"""On-chip termination trim at 3 mA boost, transistor level, extinction ratio matched to 3.55-3.6 dB: does lowering the input, output-back and output-stage input terminations by 9 % help?"""
import sys
from corners import *; import json; from concurrent.futures import ProcessPoolExecutor
p=par(); X=json.load(open(RES+"/pvt.json")); K=("RT","Rbt","Rt"); d=lambda *q:{k:p[k]/1.1 for k in q}
def go(a):
    n,c,e,k=a; o=link4(p,c,1.5,n=4,sw=SWG,ermin=e,x0=np.array(X[c]["x"]),**k); return n,c,e,round(o["tdecq"],3),round(o["er"],2)
if __name__=="__main__":
    J=[("all three","typ",4.1,d(*K)),("input","all_slow",3.8,d("RT")),("out back","all_slow",3.85,d("Rbt")),("stage in","all_slow",3.85,d("Rt")),("nominal","all_slow",3.8,{}),("all three","all_slow",3.95,d(*K))]
    with ProcessPoolExecutor(4) as ex:
        for r in ex.map(go,J): print(r,flush=True)
