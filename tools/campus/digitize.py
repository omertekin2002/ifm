"""Digitise the architects' landscape plan into site.json (metres, campus frame v2).

Needs the private reference folder (~/Pictures/ifc-reference), so only run it to redo the tracing:
  uv run --with opencv-python-headless --with numpy --with shapely python -I tools/campus/digitize.py OUT_DIR
Frame v2: X = south-east along the spine, Z = south-west toward the motorway, Y = 0 at the plaza deck
(+83.90 m above sea level). Scale 0.3745 m/px comes from the dimensioned D/E/F parcel drawing.
"""
import json, os, sys
import numpy as np, cv2
from shapely.geometry import Polygon, MultiPolygon, box
from shapely.ops import unary_union

OUT = sys.argv[1]
REF = os.path.expanduser('~/Pictures/ifc-reference/00-site/plan-spdo-special-project-area-landscape-site-plan.png')
S, U0, V0 = .3745, 1482., 521.
im = cv2.imread(REF)[:, :, :3]
H, W = im.shape[:2]
f = lambda u, v: (u / 1.9162, 30 + v / 1.878)          # three reading crops -> plan pixels
g = lambda u, v: (922 + u / 1.8426, 30 + v / 1.878)
h = lambda u, v: (1884 + u / 1.9162, 30 + v / 1.878)
m = lambda pts: [[round((x - U0) * S, 2), round((y - V0) * S, 2)] for x, y in pts]
F = lambda *a: [f(*p) for p in a]
G = lambda *a: [g(*p) for p in a]
HH = lambda *a: [h(*p) for p in a]

KERB = (F((250,740),(290,530),(330,470),(520,270),(650,150),(720,118),(980,118),(1340,115)) +
  G((0,112),(900,103),(1500,100),(1720,118)) +
  HH((0,135),(205,205),(360,245),(400,285),(510,300),(780,325),(1000,285),(1160,250),(1370,180),(1480,150),(1590,130),(1690,160),
     (1760,230),(1778,330),(1770,400),(1720,480),(1640,600),(1530,830),(1410,980),(1310,1140),(1180,1310),(930,1500),(650,1580),(390,1660),(200,1690)) +
  G((1700,1722),(1080,1728),(560,1728),(0,1728)) + F((1830,1728),(1000,1728),(400,1728),(290,1700),(250,1620),(250,1270)))
DECK = (F((253,735),(262,650),(285,540),(300,530),(640,170),(735,125),(830,120),(975,122),(975,135),(872,240),(918,288),(1005,215),(1022,235),
     (950,312),(1000,380),(1115,285),(1300,480),(1275,510),(1325,560),(1378,520),(1505,640),(1465,685),(1535,750),(1695,750),(1695,535),(1865,535),(1865,478)) +
  G((95,478),(160,478),(160,455),(340,455),(340,558),(555,558),(555,145),(605,145),(605,130),(618,130),(618,445),(675,445),(680,350),(795,350),
    (785,235),(1060,235),(1050,350),(1168,350),(1168,445),(1222,445),(1222,358),(1415,358),(1415,153),(1462,153),(1462,380),(1640,380),(1640,153),(1718,153),(1718,370)) +
  HH((180,372),(180,570),(205,570),(205,518),(390,518),(390,362),(830,362),(975,372),(1160,300),(1470,200),(1485,240),(1580,207),(1672,445),(1550,700),(1540,740),
     (1495,840),(1380,1035),(1320,1015),(1215,1115),(1055,1280),(1000,1340),(830,1505),(715,1550),(600,1445),(560,1400),(435,1520),(378,1520),(378,1330),(203,1330),(187,1330),(187,1480)) +
  G((1722,1480),(1722,1342),(1675,1342),(1675,1670),(1410,1670),(1410,1640),(1455,1640),(1455,1565),(1300,1565),(1300,1635),(1345,1640),(1345,1670),(1080,1670),(940,1660),
    (890,1610),(870,1530),(850,1560),(700,1565),(680,1440),(575,1440),(560,1485),(380,1480),(345,1515),(335,1515),(335,1460),(310,1490),(105,1492)) +
  F((1870,1480),(1625,1480),(1625,1215),(1440,1215),(1090,1575),(1010,1575),(878,1430),(765,1520),(715,1480),(650,1535),(498,1385),(555,1325),(525,1290),(555,1260),
    (515,1220),(515,1160),(615,1160),(665,1115),(422,1112),(422,1010),(390,1012),(415,975),(370,985),(275,890),(470,700),(435,665),(350,752),(270,735)))

# ---- building outlines: white fields with a dark outline -------------------------------------------------
k = 3
big = cv2.resize(im, None, fx=k, fy=k, interpolation=cv2.INTER_CUBIC)
white = cv2.morphologyEx((big.min(2) > 247).astype(np.uint8), cv2.MORPH_OPEN, np.ones((9, 9)))
n, lab, st, cen = cv2.connectedComponentsWithStats(white, connectivity=4)
SEEDS = {'G': (330, 515), 'H': (560, 310), 'IJ': (720, 440), 'DEF': (640, 700), 'KT': (1180, 410), 'CBRT': (1420, 270), 'HalkB': (1655, 290), 'HalkA': (1650, 770),
  'VakifB': (1918, 360), 'VakifA': (1918, 690), 'KL': (2230, 340), 'M': (2580, 190), 'N': (2700, 270), 'BC': (2230, 640), 'A1': (2460, 648), 'A2': (2330, 770),
  'Ziraat': (1280, 760), 'Pav127': (1070, 455), 'Pav132': (2060, 480), 'Pav169': (2040, 575), 'Rec1': (375, 175), 'Rec2': (310, 240), 'Rec3': (246, 303)}
blds = {}
for name, (sx, sy) in SEEDS.items():
    i = lab[sy * k, sx * k]
    assert i, name
    mm = cv2.dilate((lab == i).astype(np.uint8), np.ones((7, 7)))
    c = max(cv2.findContours(mm, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0], key=cv2.contourArea)
    ap = cv2.approxPolyDP(c, 3.2 * k, True)[:, 0, :] / k
    blds[name] = Polygon(ap).buffer(0)

deck = Polygon(DECK).buffer(0)
kerb = Polygon(KERB)
solid = unary_union(list(blds.values()))
open_deck = unary_union([deck, solid]).difference(solid)

# ---- surface finishes by colour ---------------------------------------------------------------------------
sm = cv2.bilateralFilter(im, 7, 30, 5)
hsv = cv2.cvtColor(sm, cv2.COLOR_BGR2HSV).astype(int)
hh, ss, vv = hsv[..., 0], hsv[..., 1], hsv[..., 2]
mask = np.zeros((H, W), np.uint8)
def fill(poly, val, dst):
    for q in (poly.geoms if hasattr(poly, 'geoms') else [poly]):
        cv2.fillPoly(dst, [np.array(q.exterior.coords).round().astype(np.int32)], val)
fill(deck, 1, mask); fill(solid, 0, mask)
inside = mask > 0
classes = {
  'sett': (ss < 20) & (vv > 150) & (vv < 208),
  'lawn': (hh > 30) & (hh < 90) & (ss > 55),
  'pool': (hh > 92) & (hh < 112) & (ss > 60),
  'wood': (hh < 17) & (ss > 45) & (ss < 120) & (vv > 120) & (vv < 205),
}
out_surf = {}
for name, c in classes.items():
    q = (c & inside).astype(np.uint8)
    if name == 'lawn':                              # tree icons sit on lawns: treat dark blobs as lawn when surrounded by it
        q |= ((vv < 140) & (ss > 40) & inside).astype(np.uint8)
    close, op = {'sett': (9, 7), 'lawn': (7, 5), 'pool': (3, 3), 'wood': (5, 7)}[name]
    q = cv2.morphologyEx(cv2.morphologyEx(q, cv2.MORPH_CLOSE, np.ones((close, close))), cv2.MORPH_OPEN, np.ones((op, op)))
    polys = []
    cs, hier = cv2.findContours(q, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    for i, ct in enumerate(cs):
        if hier[0][i][3] >= 0 or cv2.contourArea(ct) < 60: continue
        ring = cv2.approxPolyDP(ct, 1.6, True)[:, 0, :]
        if len(ring) < 3: continue
        holes, j = [], hier[0][i][2]
        while j >= 0:
            if cv2.contourArea(cs[j]) > 90: holes.append(cv2.approxPolyDP(cs[j], 1.6, True)[:, 0, :])
            j = hier[0][j][0]
        p = Polygon(ring, [x for x in holes if len(x) >= 3]).buffer(0)
        if p.area > 60: polys.append(p)
    out_surf[name] = polys

# ---- trees: dark round icons ------------------------------------------------------------------------------
dark = ((vv < 125) & (ss > 45)).astype(np.uint8)
dt = cv2.distanceTransform(cv2.morphologyEx(dark, cv2.MORPH_OPEN, np.ones((3, 3))), cv2.DIST_L2, 5)
dt = cv2.GaussianBlur(dt, (5, 5), 0)
pk = (dt == cv2.dilate(dt, np.ones((9, 9)))) & (dt > 1.6)
trees = [(float(x), float(y), float(dt[y, x])) for y, x in zip(*np.nonzero(pk))]

# ---- dark grey pavilions ----------------------------------------------------------------------------------
pv = cv2.morphologyEx(((vv > 85) & (vv < 140) & (ss < 28)).astype(np.uint8), cv2.MORPH_OPEN, np.ones((7, 7)))
pavs = []
for ct in cv2.findContours(pv, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0]:
    if cv2.contourArea(ct) < 200: continue
    (cx, cy), (w, l), a = cv2.minAreaRect(ct)
    pavs.append([cx, cy, w + 2, l + 2, a])

low = np.zeros((H, W), np.uint8); fill(kerb, 1, low); fill(deck.buffer(3), 0, low); fill(solid, 0, low)
q = (((hh > 28) & (hh < 95) & (ss > 13)) & (low > 0)).astype(np.uint8); q = cv2.morphologyEx(cv2.morphologyEx(q, cv2.MORPH_CLOSE, np.ones((5, 5))), cv2.MORPH_OPEN, np.ones((7, 7)))
out_surf['lowlawn'] = [p for p in (Polygon(cv2.approxPolyDP(c, 1.8, True)[:, 0, :]).buffer(0) for c in cv2.findContours(q, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0] if cv2.contourArea(c) > 150 and len(cv2.approxPolyDP(c, 1.8, True)) > 2) if p.area > 150]
col_low = (120, 200, 120)

def ring_out(poly):
    r = []
    for q in (poly.geoms if hasattr(poly, 'geoms') else [poly]):
        r.append([m(list(q.exterior.coords)[:-1])] + [m(list(i.coords)[:-1]) for i in q.interiors])
    return r
site = {
  'frame': {'metres_per_px': S, 'origin_px': [U0, V0], 'deck_asl': 83.9, 'lower_asl': 77.0},
  'kerb': m(KERB), 'deck': m(list(deck.exterior.coords)[:-1]) if deck.geom_type == 'Polygon' else None,
  'buildings': {kk: m(list(v.exterior.coords)[:-1]) for kk, v in blds.items()},
  'surfaces': {kk: [r for p in v for r in ring_out(p)] for kk, v in out_surf.items()},
  'trees': [[round((x - U0) * S, 2), round((y - V0) * S, 2), round(r * S, 2)] for x, y, r in trees],
  'pavilions': [[round((c[0] - U0) * S, 2), round((c[1] - V0) * S, 2), round(c[2] * S, 2), round(c[3] * S, 2), round(c[4], 1)] for c in pavs],
}
json.dump(site, open(os.path.join(OUT, 'trace.json'), 'w'))
print({kk: len(v) for kk, v in blds.items() if False}, 'deck', deck.geom_type, round(deck.area * S * S), 'm2;', {kk: (len(v), round(sum(p.area for p in v) * S * S)) for kk, v in out_surf.items()}, 'trees', len(trees), 'pav', len(pavs))
dbg = (im * .35 + 160).clip(0, 255).astype(np.uint8)
col = {'sett': (90, 90, 90), 'lawn': (40, 160, 40), 'pool': (230, 160, 40), 'wood': (40, 90, 160), 'lowlawn': col_low}
for kk, v in out_surf.items():
    for p in v: fill(p, col[kk], dbg)
for kk, v in blds.items(): cv2.polylines(dbg, [np.array(v.exterior.coords).round().astype(np.int32)], True, (0, 0, 220), 2)
cv2.polylines(dbg, [np.array(DECK).round().astype(np.int32)], True, (255, 0, 255), 2)
for x, y, r in trees: cv2.circle(dbg, (int(x), int(y)), 4, (0, 60, 0), -1)
for c in pavs: cv2.drawContours(dbg, [cv2.boxPoints(((c[0], c[1]), (c[2], c[3]), c[4])).astype(np.int32)], -1, (200, 0, 0), 2)
cv2.imwrite(os.path.join(OUT, 'trace.png'), dbg)
