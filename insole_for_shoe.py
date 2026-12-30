"""
Lattice insole for ONE foot in ONE shoe.      Run:  python insole_for_shoe.py
Needs: pip install -r requirements.txt
Makes, in the output folder: insole_lattice.stl, insole_cover.stl, insole_shape.stl, fit_check.png
All sizes in mm. This version is for a LEFT foot (+X = big toe side, +Y = toes).
"""
# ============================================================ 1  WHAT YOU CHANGE
FOOT_SCAN    = "foot_scan.obj"   # toes -X, big toe +Y, up +Z. Any unit, it is rescaled
FOOT_LENGTH  = 223.7      # real heel-to-toe length. PLACEHOLDER until measured

SHOE_NAME    = "Safety work shoe with toe cap, EU 36 (placeholder sizes)"
SHOE_LENGTH  = 238.0      # length of the shoe's own insole
OLD_HEEL     = 6.0        # thickness of the shoe's own insole at the heel
OLD_BALL     = 5.0        # ... at the ball
OLD_TOE      = 4.0        # ... and under the toe cap
SHOE_PHOTO   = None       # or "insole.jpg": dark insole on white paper, toes up
# If there is no photo: lay the shoe's insole flat, draw a straight line from the
# middle of the heel to the 2nd toe, and measure sideways from that line.
#             % of length from heel, to outer side, to inner side
STATIONS = [ (3, 14, 14), (8, 23, 22), (17, 29.5, 28.5), (30, 31, 29),
             (45, 36, 28), (58, 41.5, 31), (70, 44, 36.5), (80, 42.5, 37.5),
             (90, 33, 34.5), (96, 18, 27) ]
TOE_TIP_X    = 5.0        # sideways position of the toe tip

HEEL_GAP     = 3.0        # back of the foot to back of the insole
CLEARANCE    = 1.0        # gap between insole and shoe all round
HEEL, BALL, TOE   = 6.5, 4.6, 2.0       # insole thickness without the cover
HEEL_CUP          = 13.0                # extra height at the heel edge
ARCH_FILL         = 0.95                # share of the scanned arch height
COVER             = 1.8                 # tough fabric on thin foam
WALL_HEEL, WALL_BALL, WALL_MID, WALL_ARCH = .65, .75, .95, 1.30   # thin = soft
SHELL             = 1.6                 # thickness of the outer frame
CELL, VOX         = 7.0, 0.35           # lattice cell, detail

# ============================================================ 2  SETUP
import os, numpy as np, trimesh
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "output"); os.makedirs(OUT, exist_ok=True)
from scipy import ndimage as nd
from scipy.interpolate import splprep, splev
from scipy.spatial import cKDTree
from matplotlib.path import Path
from skimage.measure import find_contours, marching_cubes
def ramp(a, b, x):
    u = np.clip((x - a) / (b - a), 0, 1); return u * u * (3 - 2 * u)
def blur(A, mm): return nd.gaussian_filter(A, mm / VOX)
def closed_curve(P, n=6000, s=0):
    P = np.vstack([P, P[:1]]); t, _ = splprep(P.T, s=s, per=1)
    q = np.array(splev(np.linspace(0, 1, n, endpoint=False), t)).T
    a = np.r_[0, np.cumsum(np.hypot(*np.diff(np.vstack([q, q[:1]]), axis=0).T))]
    f = np.linspace(0, a[-1], n, endpoint=False); q = np.vstack([q, q[:1]])
    return np.c_[np.interp(f, a, q[:, 0]), np.interp(f, a, q[:, 1])]

# ============================================================ 3  SHOE OUTLINE
def outline_from_table():
    P = [(0, 0)] + [(b, p/100*SHOE_LENGTH) for p, a, b in STATIONS]
    P += [(TOE_TIP_X, SHOE_LENGTH)] + [(-a, p/100*SHOE_LENGTH) for p, a, b in STATIONS[::-1]]
    return closed_curve(np.array(P, float), s=6)
def outline_from_photo(name):
    from skimage import io, color, filters
    A = io.imread(os.path.join(HERE, name))[..., :3]; G = nd.gaussian_filter(color.rgb2gray(A), 2)
    M = nd.binary_fill_holes(G < filters.threshold_otsu(G)); L, n = nd.label(M)
    M = L == 1 + np.argmax(nd.sum(M, L, range(1, n + 1)))
    c = max(find_contours(np.pad(M, 2).astype(float), .5), key=len)[:-1]
    P = np.c_[c[:, 1], -c[:, 0]]; P -= P.min(0); P *= SHOE_LENGTH / P[:, 1].max()
    z = P[:, 0] + 1j*P[:, 1]; k = np.fft.fftfreq(len(z), 1/len(z))
    z = np.fft.ifft(np.fft.fft(z) * np.exp(-(abs(k)/18)**4)); P = np.c_[z.real, z.imag]
    h = P[P[:, 1] < .2*SHOE_LENGTH]; P[:, 0] -= (h[:, 0].min() + h[:, 0].max())/2
    return closed_curve(P[::max(len(P)//400, 1)])
shoe = outline_from_photo(SHOE_PHOTO) if SHOE_PHOTO else outline_from_table()
shoe[:, 1] = (shoe[:, 1] - shoe[:, 1].min()) * SHOE_LENGTH / np.ptp(shoe[:, 1])
if np.sum(shoe[:, 0]*np.roll(shoe[:, 1], -1) - np.roll(shoe[:, 0], -1)*shoe[:, 1]) < 0: shoe = shoe[::-1]

x = np.arange(-62, 56, VOX); y = np.arange(-8, SHOE_LENGTH + 8, VOX)
X, Y = np.meshgrid(x, y, indexing="ij"); grid = np.c_[X.ravel(), Y.ravel()]
near, idx = cKDTree(shoe).query(grid)
to_shoe = np.where(Path(shoe).contains_points(grid), near, -near).reshape(X.shape)
d = to_shoe - CLEARANCE                                  # mm inside the insole edge
PERIM = np.hypot(*np.diff(np.vstack([shoe, shoe[:1]]), axis=0).T).sum()
along = (idx * PERIM / len(shoe)).reshape(X.shape)       # position along the edge

# ============================================================ 4  FOOT INTO SHOE
foot = trimesh.load(os.path.join(HERE, FOOT_SCAN)); V = foot.vertices
V = np.c_[V[:, 1], -V[:, 0], V[:, 2]]; V *= FOOT_LENGTH / np.ptp(V[:, 1])
V -= [0, V[:, 1].min(), V[:, 2].min()]
def edges(P, ys, band=3):                                # left and right edge at each y
    return np.array([(P[abs(P[:, 1]-q) < band, 0].min(), P[abs(P[:, 1]-q) < band, 0].max()) for q in ys])
low = V[V[:, 2] < 30][:, :2]; ys = np.r_[20:55:8, 130:175:8] + HEEL_GAP; se = edges(shoe, ys)
best = (1e9, 0, 0)
for deg in np.arange(-8, 8.1, .5):                       # turn the foot until it is centred
    c, s_ = np.cos(np.radians(deg)), np.sin(np.radians(deg))
    Q = np.c_[c*low[:, 0] - s_*low[:, 1], s_*low[:, 0] + c*low[:, 1]]; Q[:, 1] += HEEL_GAP - Q[:, 1].min()
    m = se.mean(1) - edges(Q, ys, 5).mean(1); e = m.std()
    if e < best[0]: best = (e, deg, m.mean())
TURN, SHIFT = best[1:]; c, s_ = np.cos(np.radians(TURN)), np.sin(np.radians(TURN))
V = np.c_[c*V[:, 0] - s_*V[:, 1] + SHIFT, s_*V[:, 0] + c*V[:, 1], V[:, 2]]
V[:, 1] += HEEL_GAP - V[:, 1].min(); foot.vertices = V; TOES = V[:, 1].max()

# ============================================================ 5  SOLE HEIGHT MAP
P = trimesh.sample.sample_surface(foot, 3_000_000, seed=1)[0]
i = np.rint((P[:, 0]-x[0])/VOX).astype(int); j = np.rint((P[:, 1]-y[0])/VOX).astype(int)
ok = (i >= 0) & (i < len(x)) & (j >= 0) & (j < len(y))
sole = np.full(X.shape, np.inf); np.minimum.at(sole, (i[ok], j[ok]), P[ok, 2])
s = np.clip((Y - HEEL_GAP) / (TOES - HEEL_GAP), 0, 1.1)  # 0 heel, 1 toes, on the FOOT

# ============================================================ 6  TOP SURFACE
inside = d > 0
lo = np.where(inside, X, 1e9).min(0); hi = np.where(inside, X, -1e9).max(0)
u = (X - lo) / np.maximum(hi - lo, 25)                   # 0 outer side, 1 inner side
f = sole < 24; w = blur(f*1., 4); up = blur(np.where(f, sole, 0), 4) / np.maximum(w, 1e-4)
fill = nd.distance_transform_edt(w < .15, return_distances=False, return_indices=True)
up = blur(up[tuple(fill)], 2)                            # carry the edge value outwards
heel = 1 - ramp(.17, .38, s); mid = ramp(.17, .38, s)*(1 - ramp(.42, .75, s)); fore = 1 - heel - mid
base = HEEL + (BALL-HEEL)*ramp(.30, .62, s) + (TOE-BALL)*ramp(.80, 1, s)
cup  = HEEL_CUP * np.clip((17 - d)/17, 0, 1)**2.2
cap  = 4.5 + 15.5*ramp(.22, .8, u); arch = ARCH_FILL*up; arch = arch/(1 + (arch/cap)**4)**.25
arch = np.maximum(arch, cup*(1 - ramp(.17, .5, s)))
lip  = 2.0*np.clip((11 - d)/11, 0, 1)**2*(1 - ramp(.78, .92, s))
top  = blur(base + heel*cup + mid*arch + fore*lip, 3.5)

# ============================================================ 7  UNDERSIDE
rise = np.maximum(top - np.minimum(2.2, .42*top), 0); R = np.minimum(6.5 + 1.1*rise, 21)
e = np.clip((R - d)/R, 0, 1); under = rise*(1 - np.sqrt(np.maximum(1 - e**2.15, 0)))

# ============================================================ 8  SOFT AND FIRM ZONES
spot = lambda a, wa, b, wb: np.exp(-((u-a)/wa)**2 - ((s-b)/wb)**2)
wall = np.full(X.shape, WALL_MID)
wall += (WALL_BALL-wall)*np.clip(spot(.74, .24, .73, .065) + spot(.36, .32, .69, .065), 0, 1)
wall += (WALL_HEEL-wall)*spot(.5, .34, .13, .10)
wall += (WALL_ARCH-wall)*np.exp(-((s-.43)/.13)**2)*ramp(.42, .72, u)

# ============================================================ 9  LATTICE, SHELL, WINDOWS
grad = lambda A: np.gradient(A, VOX)
hx, hy = grad(top); ux, uy = grad(under); ct = 1/np.sqrt(1+hx**2+hy**2); cu = 1/np.sqrt(1+ux**2+uy**2)
rnd = lambda r: r - np.sqrt(np.maximum(r*r - np.clip(r-d, 0, r)**2, 0))
q = 2*np.pi/CELL; sx, cx, sy, cy = np.sin(q*X), np.cos(q*X), np.sin(q*Y), np.cos(q*Y)
def body(Z): return np.minimum.reduce([d, (top - rnd(1)*.8 - Z)*ct, (Z - under)*cu])
def lattice(Z):
    sz, cz = np.sin(q*(top-Z)), np.cos(q*(top-Z)); g = sx*cy + sy*cz + sz*cx
    gx, gy, gw = q*(cx*cy - sz*sx), q*(cy*cz - sx*sy), q*(cz*cx - sy*sz)
    return wall/2 - abs(g)/np.maximum(np.sqrt((gx+gw*hx)**2 + (gy+gw*hy)**2 + gw**2), .35*q)
a = 9.0                                                  # air holes, 9 mm apart
dots = np.minimum(np.hypot((X+a/2) % a - a/2, (Y+.866*a) % (1.732*a) - .866*a),
                  np.hypot(X % a - a/2, Y % (1.732*a) - .866*a))
air = np.where((s > .36) & (s < .93) & (d > 9), dots - 1.25, 9)
pb = 12.5; hb = pb*.866; row = np.round(Y/hb); off = (row % 2)*pb/2      # bottom honeycomb
cxx = np.round((X+off)/pb)*pb - off; cyy = row*hb; ax, ay = abs(X-cxx), abs(Y-cyy)
hexa = np.maximum(ax, ax*.5 + ay*.866) - 4.45
pick = lambda A: A[np.clip(np.rint((cxx-x[0])/VOX).astype(int), 0, len(x)-1), np.clip(np.rint((cyy-y[0])/VOX).astype(int), 0, len(y)-1)]
room = nd.distance_transform_edt((under < .25) & inside)*VOX
hexa = np.where((pick(room) > 5.8) & (pick(top) > 4.2), hexa, 9)
pit = PERIM/round(PERIM/13.0); mida = (np.floor(along/pit) + .5)*pit      # side slots
k = np.clip((mida/PERIM*len(shoe)).astype(int), 0, len(shoe)-1)
edge_h = top[tuple(nd.distance_transform_edt(d <= .4, return_distances=False, return_indices=True))]
eh = nd.map_coordinates(edge_h, [(shoe[k, 0]-x[0])/VOX, (shoe[k, 1]-y[0])/VOX], order=1)
half = (eh - 5.0 - 2.4)/2; zm = (eh - 5.0 + 2.4)/2
def slots(Z):                                            # angular windows with cut corners
    b = abs(along - mida - .55*(Z - zm)); h = abs(Z - zm); w_ = pit*.36
    return np.where(half > 1.5, np.maximum.reduce([b - w_, h - half, (b - w_ + h - half + 1.8)*.707]), 9)
ehs = blur(edge_h, 1.5)
def groove(Z): return np.minimum(.75 - np.hypot(Z - (ehs - 3.3), d), (ehs - 9)*.5)      # line below the rim
def solid(Z):
    deep  = np.minimum(d, (Z - under)*cu)                # depth behind the outside face
    skin  = np.minimum(.8 - (top - Z)*ct, air)
    shell = np.minimum(SHELL - deep, np.where(under < .25, hexa, slots(Z)))
    rim   = 1.8 - np.hypot(np.maximum(d - .9, 0), np.maximum(top - Z - 1.4, 0))
    return np.minimum(np.minimum(body(Z), -groove(Z)), np.maximum.reduce([np.minimum(lattice(Z), deep - SHELL*.75), skin, shell, rim]))
def cover(Z):
    return np.minimum(np.minimum.reduce([d - .25, (top + COVER - rnd(1.2) - Z)*ct, (Z - top)*ct]), air)

# ============================================================ 10  FIT CHECK
def shoe_wall(Z, sh):            # how far the shoe's inside wall leans out (+) or in (-)
    return np.where(sh < .35, 2*np.sin(np.clip(Z/24, 0, 1)*np.pi) - 5*ramp(20, 50, Z), 3*np.sin(np.clip(Z/30, 0, 1)*np.pi))
def corner(Z, r=4.0): return np.where(Z < r, r - np.sqrt(np.maximum(r*r - (r - np.minimum(Z, r))**2, 0)), 0)
sh = Y/SHOE_LENGTH; full = top + COVER; gap = np.inf
for Z in np.arange(0, full[inside].max(), .5):
    here = inside & (Z >= under) & (Z <= full)
    if here.any(): gap = min(gap, (to_shoe + shoe_wall(Z, sh) - corner(Z))[here].min())
at = lambda yy, xx: full[np.argmin(abs(x-xx)), np.argmin(abs(y-yy))]
wid = lambda q_: np.ptp(shoe[abs(shoe[:, 1]-q_*SHOE_LENGTH) < 1, 0]) - 2*CLEARANCE
wf = edges(V[V[:, 2] < 30], [HEEL_GAP + .72*FOOT_LENGTH], 5)[0]
rows = [("Toe room in front of the foot", SHOE_LENGTH - TOES, 8, 16),
        ("Smallest gap between insole and shoe", gap, 0, 3),
        ("Foot raised at the heel", at(HEEL_GAP+30, 0) - OLD_HEEL, -1, 3),
        ("Foot raised at the ball", at(HEEL_GAP+160, -5) - OLD_BALL, -1, 2),
        ("Height added under the toe cap", at(.95*SHOE_LENGTH, 5) - OLD_TOE, -3, 0),
        ("Foot wider than the insole at the ball", np.ptp(wf) - wid(.72), -5, 8)]
print("\nFIT CHECK:", SHOE_NAME); BAD = 0
for n, val, a0, b0 in rows:
    good = a0 <= round(val, 2) <= b0; BAD += not good
    print(f"  {'OK    ' if good else 'CHANGE'} {n:40s}{val:6.1f} mm   (wanted {a0} to {b0})")
print(f"  Foot turned {TURN:.1f} deg and moved {SHIFT:.1f} mm to sit in the middle\n")
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
fig = plt.figure(figsize=(13, 8)); A = fig.add_subplot(1, 2, 1); A.set_aspect("equal")
A.contourf(X, Y, (sole < 32)*1., [.5, 2], colors=["#f0c9b0"]); A.plot(*np.vstack([shoe, shoe[:1]]).T, "k", lw=2)
A.contour(X, Y, d, [0], colors=["#0891b2"]); A.set_title("Black: shoe   Blue: insole   Skin: foot"); A.set_xlabel("mm")
for n, (t, yy) in enumerate((("Heel", 30), ("Arch", 95), ("Ball", 163))):
    B = fig.add_subplot(3, 2, 2*n+2); jj = np.argmin(abs(y - yy - HEEL_GAP)); o = inside[:, jj]; zz = np.arange(0, 40, .5)
    B.fill_between(x[o], under[o, jj], top[o, jj], color="#22a5b8"); B.fill_between(x[o], top[o, jj], full[o, jj], color="#333")
    a0, b0 = edges(shoe, [y[jj]], 1)[0]; wl = shoe_wall(zz, y[jj]/SHOE_LENGTH) - corner(zz)
    B.plot(np.r_[(a0-wl)[::-1], b0+wl], np.r_[zz[::-1], zz], "k", lw=2)
    lift = np.percentile((full - sole)[inside & np.isfinite(sole) & (d > 6) & (sole < 40)], 97)
    B.plot(x, np.where(np.isfinite(sole[:, jj]), sole[:, jj] + lift, np.nan), color="#d9825b")
    B.set_aspect("equal"); B.set_ylim(-1, 38); B.set_xlim(-55, 50); B.set_title(t)
plt.tight_layout(); plt.savefig(os.path.join(OUT, "fit_check.png"), dpi=110)

# ============================================================ 11  SAVE THE PARTS
def save(fn, name):
    z = np.arange(-.7, full[inside].max() + 1.5, VOX); F = np.stack([fn(Z) for Z in z], 2).astype("f4")
    F[abs(F) < 2e-3] = -2e-3; F = np.pad(F, 1, constant_values=-1)
    v, t, _, _ = marching_cubes(F, 0, spacing=(VOX,)*3); v += [x[0]-VOX, y[0]-VOX, z[0]-VOX]
    M = trimesh.Trimesh(v, t[:, ::-1]); lab = trimesh.graph.connected_component_labels(M.face_adjacency, node_count=len(M.faces))
    M.update_faces(lab == np.bincount(lab).argmax()); M.remove_unreferenced_vertices()   # drop loose crumbs
    M.export(os.path.join(OUT, name)); print(name, "closed:", M.is_watertight, " size:", M.extents.round(1), " volume cm3:", round(M.volume/1000, 1))
if __name__ == "__main__":
    save(solid, "insole_lattice.stl"); save(cover, "insole_cover.stl"); save(body, "insole_shape.stl")
    n = np.roll(shoe, -8, 0) - np.roll(shoe, 8, 0); n = np.c_[n[:, 1], -n[:, 0]]/np.hypot(*n.T)[:, None]
    f = slice(None, None, 15); S, N = shoe[f], n[f]; sv = S[:, 1]/SHOE_LENGTH                # inside of the shoe, to look at
    H = 26 + 26*(1 - ramp(.15, .75, sv)) ; lv = np.linspace(0, 1, 24)
    rings = [np.c_[S + N*(shoe_wall(t*H, sv) - corner(t*H))[:, None], t*H] for t in lv]; m = len(S)
    fc = [[(i*m+a), (i*m+(a+1) % m), ((i+1)*m+(a+1) % m), ((i+1)*m+a)] for i in range(len(lv)-1) for a in range(m)]
    trimesh.Trimesh(np.vstack(rings), [t for q_ in fc for t in (q_[:3], [q_[0], q_[2], q_[3]])]).export(os.path.join(OUT, "shoe_inside.stl"))
    foot.apply_translation([0, 0, float(np.percentile((full - sole)[inside & np.isfinite(sole) & (d > 6) & (sole < 40)], 97))])
    foot.export(os.path.join(OUT, "foot_in_shoe.stl")); print("Problems to fix:", BAD)
