import sys,os
K=os.path.expanduser("~/eda/IHP-Open-PDK/ihp-sg13g2/libs.tech/klayout"); sys.path[:0]=[K+"/python",K+"/python/pycell4klayout-api/source/python"]
import klayout.db as db
t=db.Technology.create_technology("sg13g2"); t.load(K+"/tech/sg13g2.lyt"); import sg13g2_pycell_lib
ly=db.Layout(); ly.dbu=.001; ly.technology_name="sg13g2"
N={1:'Activ',5:'Gat',6:'Cont',8:'M1',10:'M2',30:'M3',67:'M5',126:'TM1',36:'MIM',129:'Vmim',14:'pSD',28:'SalB',111:'EXTB',26:'TRANS',7:'nSD',19:'V1',27:'ntap',33:'EmWind',31:'nW'}
for n,p in (("npn13G2",dict(Nx=2)),("npn13G2",dict(Nx=5)),("npn13G2V",dict(Nx=4,le="5u")),("rppd",dict(w="4u",l="2u",Calculate="R")),("rsil",dict(w="6u",l="4u",Calculate="R")),("cmim",dict(w="6u",l="6u",Calculate="C"))):
    c=ly.create_cell(n,"SG13_dev",p); print("==",n,p,c.dbbox())
    for li in ly.layer_indexes():
        i=ly.get_info(li); r=db.Region(c.begin_shapes_rec(li)).merged()
        if r.count() and i.layer in N and i.layer not in(6,19,129,33) : print("  ",N[i.layer],i.datatype,[str(q.bbox().to_dtype(.001)) if q.is_box() else "P"+str(q.bbox().to_dtype(.001)) for q in list(r.each())[:9]])
