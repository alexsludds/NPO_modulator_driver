"""Synthetic straight-line geometries for the full-wave correction of the 2-D line model, at both ends of the taper (IN / OUT width 5.75 / 2.5 um and 2 / 5 um), two lengths each so that the port parasitics cancel. Writes geo_l*.json and ports.json entries."""
import json, os
H = os.path.dirname(os.path.abspath(__file__)); P = json.load(open(H+"/ports.json")); b = lambda z0, z1, x0, y0, x1, y1: [z0, z1, [[x0, y0], [x0, y1], [x1, y1], [x1, y0]]]
for t, wi, wo in (("a", 5.75, 2.5), ("b", 2., 5.)):
    for l in (110, 220):
        json.dump(dict(box=[0, 0, l, 100], sig=dict(IN=[b(11.23, 14.23, 0, 30-wi/2, l, 30+wi/2)], OUT=[b(11.23, 14.23, 0, 85-wo/2, l, 85+wo/2)]), gnd=[b(1.46, 14.23, 0, 55, l, 59)]), open(H+f"/geo_l{t}{l}.json", "w"))
        P[f"l{t}{l}"] = [["inl", 0, 29, 1.5, 31, "TM2"], ["inr", l-1.5, 29, l, 31, "TM2"], ["oul", 0, 84, 1.5, 86, "TM2"], ["our", l-1.5, 84, l, 86, "TM2"]]
P["fi"] = [["pad", -653, 98, -649, 102, "TM2"], ["t1", -552, 99, -550, 101, "M5"], ["t2", -352, 99, -350, 101, "M5"], ["term", -236.9, 9.5, -234.9, 11.5, "M5"]]; P["fi_br"] = [["a", "pad", "t1"], ["b", "t1", "t2"], ["c", "t2", "term"]]
P["fo"] = [["end", 1735, 84, 1736.5, 86, "TM2"], ["t1", 1759, 99, 1761, 101, "M5"], ["t2", 1929, 99, 1931, 101, "M5"], ["pad", 2028, 98, 2032, 102, "TM2"]]; P["fo_br"] = [["a", "end", "t1"], ["b", "t1", "t2"], ["c", "t2", "pad"]]
P["cell"] = [["inl", 868, 29, 869.5, 31, "TM2"], ["inr", 1083.5, 29, 1085, 31, "TM2"], ["oul", 868, 84, 869.5, 86, "TM2"], ["our", 1083.5, 84, 1085, 86, "TM2"], ["base", 968.6, 5.5, 970.6, 6.6, "M5"], ["coll", 975.5, 20.1, 977.5, 21.7, "M5"]]
json.dump(P, open(H+"/ports.json", "w"), indent=0)
