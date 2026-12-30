"""
INDX front dock crossbar brackets for the Voron 2.4 (no gantry flip).

Builds, in the ACTIVE Fusion design, a component "Front dock brackets" holding:
  - Bracket L / Bracket R : C-brackets on the TOP face of each gantry Y extrusion, behind the
    front idler's Z belt clamp, bridging over both A/B belt runs and dropping an arm inboard of
    the front idler to carry the 1515 crossbar ends in front of the idlers' rear face.
  - Socket L / Socket R   : end sockets that take the 1515 ends and bolt to the arms through
    vertical slots (dock height adjustment, set with Bondtech's alignment jig). The bracket-to-
    bracket span is fixed by the gantry (392 mm on a 350); a shorter bar is taken up by a solid
    printed extension on the socket, set by `bar_len`. See docs/geometry.md.
  - 1515 bar (reference)  : the crossbar, for clearance checks only (it is bought, not printed).
  - Dock 0..3 (reference) : copies of Bondtech's 1515 dock body at the dock pitch.

Run it through Fusion's built-in MCP server (entry point run(_context)); print() is the only
output channel. Only the fillet/chamfer and label steps catch anything, because a blend that one
edge will not take should not cost the rest of the part; every failure is printed. The solids are
built with TemporaryBRepManager, so this works in a direct (non-parametric) design like the official
Voron 2.4r2 assembly; the fillets, chamfers and part labels are real Fusion features applied
to those bodies afterwards. Re-running replaces the component.

Model frame (Voron 2.4r2 350 assembly as distributed, mm): X across the printer, Y front->back,
Z up. Gantry centre x = 127. Left Y extrusion x -128..-108, z 68..88, front end y = -58.

Positions that come from Bondtech's INDX_simplified_1.19.step placed on the X-carriage MGN12H
block (see docs/geometry.md): with a tool seated in the dock,
  bar centre z            = 84.2   (6.2 mm above the Y-extrusion centre plane)
  XY-joint front          = bar front face + 57.08
  nozzle centre           = bar front face + 38.9
  INDX clearance_y rule   = parked tools + 26 mm, so printable nozzle min = bar front + 64.9

Nothing that touches the printer is styled: the plate's seat on the Y extrusion, its 2x M3 and
the T-slot key, the arm's position inboard of the idler, the bar pocket, the dock height and the
screw positions are all set by the "interface" parameters and are untouched by the "styling"
ones. See docs/geometry.md.

License: GPL-3.0-or-later (same as Bondtech INDX and Voron).
"""
import math
import traceback
import adsk.core, adsk.fusion

# ---------------------------------------------------------------- parameters (mm)
P = dict(
    # ---- interface: every one of these is measured off the printer or Bondtech's CAD ----
    gantry_cx      = 127.0,   # gantry centre line (x)
    yext_inner     = -108.0,  # left Y extrusion inner face (x)
    yext_outer     = -128.0,  # left Y extrusion outer face (x)
    yext_top       = 88.0,    # Y extrusion top face (z)  <- the plate seats here
    yext_slot_x    = -118.0,  # top T-slot centre (x)
    idler_inner    = -82.0,   # front idler / tensioner inboard face (x)  ** measure yours **
    idler_rear     = -30.0,   # rear end of front idler top + Z belt clamp (y)
    idler_gap      = 2.0,     # arm to idler clearance (x)
    xy_front_off   = 57.08,   # XY-joint front minus bar front face, tool docked
    xy_clear       = 3.0,     # bracket rear end to XY joint at docking (y)
    bar            = 15.0,    # 1515
    bar_len        = 300.0,   # MEASURED length of your 1515. The sockets grow an extension to
                              # take up whatever it is short of the bracket-to-bracket span
                              # (392.0 on a 350 = zero extension). See checks() for the limits.
    bar_zc         = 84.2,    # bar centre height (z), from Bondtech's reference
    plate_t        = 8.0,     # top plate thickness
    plate_y0_gap   = 1.0,     # gap behind the Z belt clamp (y)
    plate_len      = 22.0,    # top plate length along y (two M3 at plate_pitch)
    plate_pitch    = 14.0,    # M3 screw pitch along y (5.7 mm BHCS heads, 8.3 mm apart)
    key_w          = 5.6,     # key into the 2020 top slot (opening ~6.2)
    key_h          = 1.5,     # set to 0.0 to delete the key (T-nuts with a raised collar)
    key_relief     = 7.0,     # key notched away over this length at each screw
    key_stub_min   = 2.0,     # a leftover key shorter than this runs out to the plate end
    arm_t          = 6.0,     # arm thickness (x)
    arm_drop       = 2.0,     # arm bottom below the socket flange (z)
    flange_t       = 5.0,     # socket flange thickness (x)
    tube_len       = 30.0,    # bar engagement (x): how far the bar sits inside the socket
    tube_wall      = 4.0,
    clamp_inset    = 7.5,     # bar clamp screws, in from each end of the engaged length
    bar_end_relief = 1.0,     # slack behind the bar's end face, for cut-length tolerance
    bar_fit        = 0.45,    # pocket = bar + this (0.15/side clearance + 0.07/wall bias)
    slot_travel    = 5.0,     # +/- dock height adjustment
    m3_clear       = 3.5,
    insert_d       = 4.6,     # Voron-standard M3x5x4 heat-set insert hole
    insert_depth   = 5.0,
    dock_pitch     = 50.0,    # see indx_dock_spacing_comb.py: 46.92 is the floor with the
                              # dual-4010 ducts, so 50 leaves about 3 mm to each parked tool
    docks          = 4,
    # ---- styling: shape only, no fit depends on these ----
    plate_r_out    = 6.0,     # plate corners, outboard end (plan view)
    plate_r_in     = 4.0,     # plate corner at the inboard rear
    arm_nose_r     = 8.0,     # arm front-bottom radius
    arm_nose_ch    = 5.0,     # 45-degree taper on the arm's front top (prints at 45)
    arm_sweep_r    = 12.0,    # arm underside sweeping up to the plate
    flange_r       = 7.0,     # socket flange corners
    tube_r         = 1.6,     # socket tube corners (bounded by the 4 mm wall)
    tube_end_ch    = 2.5,     # taper on the tube's open end
    lead_in        = 1.0,     # bar lead-in at the pocket mouth
    blend_r        = 3.0,     # fillet at the structural junctions
    tube_root_r    = 1.5,     # fillet where the tube grows out of the flange
    edge_ch        = 0.5,     # chamfer on every remaining sharp outside edge
    label_h        = 8.0,     # "L" / "R" on the arm's outboard face
    label_h_s      = 5.0,     # "L" / "R" on the socket's tube top
    label_depth    = 0.5,
)

# derived
def derive(p):
    d = dict(p)
    d['plate_y0'] = p['idler_rear'] + p['plate_y0_gap']
    d['plate_y1'] = d['plate_y0'] + p['plate_len']
    d['bar_front'] = d['plate_y1'] + p['xy_clear'] - p['xy_front_off']
    d['arm_x0'] = p['idler_inner'] + p['idler_gap']           # arm outboard face
    d['arm_x1'] = d['arm_x0'] + p['arm_t']                    # arm inboard face
    d['flange_x1'] = d['arm_x1'] + p['flange_t']              # flange inboard face
    d['span'] = 2 * (p['gantry_cx'] - d['flange_x1'])         # bar length that needs no extension
    d['bar_end_x'] = p['gantry_cx'] - p['bar_len'] / 2        # where the bar's end face lands
    d['reach'] = d['bar_end_x'] - d['flange_x1']              # printed extension, per side
    d['pocket'] = p['bar'] + p['bar_fit']
    d['tube_h'] = d['pocket'] + 2 * p['tube_wall']
    # the flange wraps the tube exactly: no slab sticking out past it
    d['flange_z0'] = p['bar_zc'] - d['tube_h'] / 2
    d['flange_z1'] = p['bar_zc'] + d['tube_h'] / 2
    d['flange_y0'] = d['bar_front'] - p['tube_wall'] - 10.0
    d['flange_y1'] = d['bar_front'] + p['bar'] + p['tube_wall'] + 10.0
    d['arm_y0'] = d['flange_y0']
    d['arm_z0'] = d['flange_z0'] - p['arm_drop']
    d['arm_z1'] = p['yext_top'] + p['plate_t']
    d['slot_z0'] = p['bar_zc'] - p['slot_travel'] - p['m3_clear'] / 2
    d['nozzle_min_y'] = d['bar_front'] + 64.9
    return d

D = derive(P)

def checks(d):
    # every number here is a clearance the design depends on
    assert d['plate_y0'] > d['idler_rear'], 'plate overlaps the Z belt clamp'
    assert d['arm_x0'] - d['idler_inner'] >= 1.5, 'arm too close to the front idler'
    assert 60.0 < d['arm_z0'] < d['bar_zc'] - d['bar'] / 2, 'arm bottom'
    # inner belt span sits 16-17 mm off the inner face (x -92.5..-91.1 on the left)
    assert d['arm_x0'] - (d['yext_inner'] + 17.0) >= 5.0, 'arm too close to the inner belt run'
    assert d['plate_len'] >= d['plate_pitch'] + 2 * (5.7 / 2 + 1.0), 'M3 heads do not fit on the plate'
    assert d['key_w'] > d['m3_clear'], 'screw hole is wider than the key'
    assert d['tube_wall'] >= 1.6 and d['arm_t'] >= 1.6 and d['flange_t'] >= 1.6, '4-perimeter floor'
    assert d['insert_depth'] < d['arm_t'], 'insert breaks through the arm'
    assert d['arm_y0'] < d['bar_front'], 'arm does not reach the bar'
    # --- bar length and the socket extension that makes up the difference ---
    assert d['reach'] >= -0.001, \
        'bar_len %.1f is longer than the brackets span (%.1f max)' % (d['bar_len'], d['span'])
    # The extension is a printed cantilever holding the dock height, which is the one dimension
    # a tool change cannot tolerate drifting. It sits at the END of the beam, where the bending
    # moment is lowest, but there is still a limit.
    assert d['reach'] <= 60.0, \
        'socket extension %.1f mm is too long to stay stiff; use a longer bar' % d['reach']
    assert d['tube_len'] >= 12.0, 'too little bar inside the socket'
    assert d['tube_len'] >= d['reach'] / 2.0, \
        'engagement %.1f too short for a %.1f mm extension' % (d['tube_len'], d['reach'])
    assert 2 * d['clamp_inset'] + 6.0 <= d['tube_len'], 'clamp screws do not fit the engagement'
    free = d['bar_len'] - 2 * d['tube_len']
    assert free >= (d['docks'] - 1) * d['dock_pitch'] + 30.0, \
        'only %.1f mm of bar is free between the sockets; the dock row needs %.1f' % (
            free, (d['docks'] - 1) * d['dock_pitch'] + 30.0)
    # --- styling must not eat into anything structural ---
    h, L = d['arm_z1'] - d['arm_z0'], d['flange_y1'] - d['arm_y0']
    assert d['arm_nose_r'] < h and d['arm_sweep_r'] < h, 'arm radii taller than the arm'
    assert d['arm_nose_r'] + d['arm_sweep_r'] < L, 'arm radii longer than the arm'
    # the underside sweep must still back the rear screw slot
    dy = d['arm_sweep_r'] - 5.0      # the rear screw sits 5 mm in from the flange end
    z_at_slot = d['arm_z0'] + d['arm_sweep_r'] - math.sqrt(max(d['arm_sweep_r'] ** 2 - dy ** 2, 0.0))
    assert z_at_slot <= d['slot_z0'] - 3.0, 'arm sweep cuts into the rear screw slot'
    assert d['flange_r'] <= min(d['flange_y1'] - d['flange_y0'], d['tube_h']) / 2, 'flange radius'
    # the tube's rounded corner must keep a wall against the square pocket corner
    assert (d['tube_wall'] - d['tube_r']) * math.sqrt(2) - d['tube_r'] >= 1.0, 'tube corner too round'
    assert d['tube_end_ch'] < d['tube_wall'], 'tube end taper breaks into the pocket'
    assert max(d['plate_r_out'], d['plate_r_in']) < d['plate_len'] / 2, 'plate corner radius'
    return True

checks(D)

# ---------------------------------------------------------------- B-rep helpers (mm in, cm out)
TB = adsk.fusion.TemporaryBRepManager.get()
V = adsk.core.Vector3D.create
Pt = lambda x, y, z: adsk.core.Point3D.create(x / 10, y / 10, z / 10)
AXES = {0: (1, 2), 1: (0, 2), 2: (0, 1)}      # extrusion axis -> the two cross-section axes

def box(x0, x1, y0, y1, z0, z1):
    c = Pt((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)
    ob = adsk.core.OrientedBoundingBox3D.create(c, V(1, 0, 0), V(0, 1, 0),
                                                 abs(x1 - x0) / 10, abs(y1 - y0) / 10, abs(z1 - z0) / 10)
    return TB.createBox(ob)

def cyl(p0, p1, d):
    return TB.createCylinderOrCone(Pt(*p0), d / 20, Pt(*p1), d / 20)

def halfspace(point, normal, size=400.0):
    """Everything on the `normal` side of the plane through `point` (mm), as a solid to cut."""
    n = V(*normal); n.normalize()
    w = V(0, 1, 0) if abs(n.y) < 0.9 else V(1, 0, 0)
    w = n.crossProduct(w); w.normalize()
    c = Pt(point[0] + n.x * size / 2, point[1] + n.y * size / 2, point[2] + n.z * size / 2)
    return TB.createBox(adsk.core.OrientedBoundingBox3D.create(c, n, w, size / 10, size / 10, size / 10))

def _span(axis, p0, p1, a0, a1, b0, b1):
    """(extrusion span, cross-section rectangle) -> (x0,x1,y0,y1,z0,z1)"""
    v = [0.0] * 6
    a, b = AXES[axis]
    v[2 * axis], v[2 * axis + 1] = p0, p1
    v[2 * a], v[2 * a + 1] = a0, a1
    v[2 * b], v[2 * b + 1] = b0, b1
    return v

def _pt(axis, p, a, b):
    c = [0.0, 0.0, 0.0]
    a_, b_ = AXES[axis]
    c[axis], c[a_], c[b_] = p, a, b
    return c

U, C = adsk.fusion.BooleanTypes.UnionBooleanType, adsk.fusion.BooleanTypes.DifferenceBooleanType
def union(a, *bs):
    for b in bs: TB.booleanOperation(a, b, U)
    return a
def cut(a, *bs):
    for b in bs: TB.booleanOperation(a, b, C)
    return a

def rprism(axis, p0, p1, a0, a1, b0, b1, r):
    """Rectangle [a0,a1]x[b0,b1] extruded along `axis` from p0 to p1, corners rounded.
    r is one radius or four, in the order (a0b0, a1b0, a0b1, a1b1)."""
    rs = [r] * 4 if isinstance(r, (int, float)) else list(r)
    s = box(*_span(axis, p0, p1, a0, a1, b0, b1))
    corners = ((a0, b0, 1, 1), (a1, b0, -1, 1), (a0, b1, 1, -1), (a1, b1, -1, -1))
    for (ca, cb, sa, sb), rr in zip(corners, rs):
        if rr <= 0:
            continue
        qa, qb = sorted((ca, ca + sa * rr)), sorted((cb, cb + sb * rr))
        cut(s, box(*_span(axis, p0 - 1.0, p1 + 1.0, qa[0], qa[1], qb[0], qb[1])))
        union(s, cyl(_pt(axis, p0, ca + sa * rr, cb + sb * rr),
                     _pt(axis, p1, ca + sa * rr, cb + sb * rr), 2 * rr))
    return s

def slot(axis, c, d, travel, length):
    """Stadium slot: hole of dia d along `axis` (0=x,1=y,2=z), elongated +/-travel in z
    (or in y when axis is z). Returns a solid to subtract."""
    a = [0, 0, 0]; a[axis] = length / 2
    s = None
    elong = 2 if axis != 2 else 1
    for t in (-travel, travel):
        cc = list(c); cc[elong] += t
        b = cyl([cc[i] - a[i] for i in range(3)], [cc[i] + a[i] for i in range(3)], d)
        if s is None:
            s = b
        else:
            TB.booleanOperation(s, b, U)
    r = d / 2
    if axis == 0:
        f = box(c[0] - length / 2, c[0] + length / 2, c[1] - r, c[1] + r, c[2] - travel, c[2] + travel)
    elif axis == 1:
        f = box(c[0] - r, c[0] + r, c[1] - length / 2, c[1] + length / 2, c[2] - travel, c[2] + travel)
    else:
        f = box(c[0] - r, c[0] + r, c[1] - travel, c[1] + travel, c[2] - length / 2, c[2] + length / 2)
    TB.booleanOperation(s, f, U)
    return s

def teardrop(axis, p0, p1, d, tip):
    """Horizontal hole with a 45-degree roof so it prints without support.
    tip = unit direction (dx, dy, dz) of print 'up' in model space, perpendicular to the axis."""
    h = cyl(p0, p1, d)
    r = d / 2
    s = r * math.sqrt(2) / 2
    mid = [(p0[i] + p1[i]) / 2 for i in range(3)]
    L = math.dist(p0, p1)
    c = [mid[i] + tip[i] * s for i in range(3)]
    ax = [0, 0, 0]; ax[axis] = 1
    u = V(*tip); w = V(*ax); v = w.crossProduct(u)
    u2 = V((u.x + v.x) / math.sqrt(2), (u.y + v.y) / math.sqrt(2), (u.z + v.z) / math.sqrt(2))
    v2 = w.crossProduct(u2)
    side = r / 10
    ob = adsk.core.OrientedBoundingBox3D.create(Pt(*c), u2, v2, side, side, L / 10)
    sq = TB.createBox(ob)
    TB.booleanOperation(h, sq, U)
    return h

def mirror_x(body, cx):
    m = adsk.core.Matrix3D.create()
    m.setWithArray([-1, 0, 0, 2 * cx / 10, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1])
    b = TB.copy(body); TB.transform(b, m)
    return b

# ---------------------------------------------------------------- parts (left side, model frame)
def insert_ys(d):
    return (d['flange_y0'] + 5.0, d['flange_y1'] - 5.0)

def bracket_left(d):
    """Plate on the Y extrusion + arm reaching forward and down to the bar, as one solid.
    Prints top-face-down, so model -z is print 'up': the z = arm_z1 plane is the bed and
    stays flat, every styling cut hangs below it."""
    y0, y1 = d['plate_y0'], d['plate_y1']
    zt, zp = d['yext_top'], d['arm_z1']
    xo, xi = d['yext_outer'] + 1.0, d['arm_x1']
    # top plate: rounded tab, square where the arm grows out of it (x = arm_x1, y = plate_y0)
    plate = rprism(2, zt, zp, xo, xi, y0, y1,
                   (d['plate_r_out'], 0.0, d['plate_r_out'], d['plate_r_in']))
    key = box(d['yext_slot_x'] - d['key_w'] / 2, d['yext_slot_x'] + d['key_w'] / 2,
              y0, y1, zt - d['key_h'], zt)
    # arm: rounded nose at the front, underside sweeping up to the plate behind the socket
    arm = rprism(0, d['arm_x0'], d['arm_x1'], d['arm_y0'], d['flange_y1'], d['arm_z0'], zp,
                 (d['arm_nose_r'], d['arm_sweep_r'], 0.0, 0.0))
    arm2 = box(d['arm_x0'], d['arm_x1'], d['flange_y1'], y0, zt, zp)
    b = union(plate, key, arm, arm2)
    # two M3 through the plate and key, into a drop-in T-nut in the 2020 top slot
    for yy in ((y0 + y1) / 2 - d['plate_pitch'] / 2, (y0 + y1) / 2 + d['plate_pitch'] / 2):
        cut(b, cyl((d['yext_slot_x'], yy, zt - d['key_h'] - 1), (d['yext_slot_x'], yy, zp + 1), d['m3_clear']))
        # Notch the key around each screw: it keeps thin slivers of key off the hole, and it
        # gives room to any drop-in T-nut whose body stands proud of the slot lips.
        n0, n1 = yy - d['key_relief'] / 2, yy + d['key_relief'] / 2
        if n0 - y0 < d['key_stub_min']:      # no slivers at the plate ends either
            n0 = y0 - 1
        if y1 - n1 < d['key_stub_min']:
            n1 = y1 + 1
        cut(b, box(d['yext_slot_x'] - d['key_w'], d['yext_slot_x'] + d['key_w'], n0, n1,
                   zt - d['key_h'] - 1, zt))
    # two heat-set inserts in the arm's inboard face for the socket screws (teardrop, prints
    # top-face-down so print 'up' is -z)
    for yy in insert_ys(d):
        cut(b, teardrop(0, (d['arm_x1'] - d['insert_depth'], yy, d['bar_zc']), (d['arm_x1'] + 0.5, yy, d['bar_zc']),
                        d['insert_d'], (0, 0, -1)))
    return b

def clamp_xs(d):
    """x of the two bar clamp screws, spread along the engaged length."""
    return [d['bar_end_x'] + d['clamp_inset'],
            d['bar_end_x'] + d['tube_len'] - d['clamp_inset']]

def socket_left(d):
    """Flange, extension, bar tube. Prints flange-face-down, so model +x is print 'up'.

    With a bar shorter than the bracket-to-bracket span the tube section simply starts at the
    flange and stays solid until the bar's end face: the pocket is cut from `bar_end_x` instead
    of from the flange. Printed flange-down that extension is a solid column and the pocket is a
    blind hole opening upwards, so nothing overhangs either way.
    """
    x0 = d['arm_x1']; x1 = d['flange_x1']
    xb = d['bar_end_x']                      # bar end face (== x1 when the bar needs no extension)
    x2 = xb + d['tube_len']
    zc, h = d['bar_zc'], d['tube_h']
    by0 = d['bar_front'] - d['tube_wall'] - d['bar_fit'] / 2
    by1 = d['bar_front'] + d['bar'] + d['tube_wall'] + d['bar_fit'] / 2
    flange = rprism(0, x0, x1, d['flange_y0'], d['flange_y1'], d['flange_z0'], d['flange_z1'], d['flange_r'])
    tube = rprism(0, x1 - 0.01, x2, by0, by1, zc - h / 2, zc + h / 2, d['tube_r'])
    s = union(flange, tube)
    # 45-degree taper on the open end, on all four sides: done here rather than as a chamfer
    # feature because the feature cannot run past the tube's corner radii
    ch = d['tube_end_ch']
    bc0 = d['bar_front'] + d['bar'] / 2
    for n in ((0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)):
        side_y = by1 if n[1] > 0 else by0
        side_z = zc + h / 2 if n[2] > 0 else zc - h / 2
        cut(s, halfspace((x2 - ch, side_y if n[1] else bc0, side_z if n[2] else zc),
                         (1.0, float(n[1]), float(n[2]))))
    pk = d['pocket']; bc = d['bar_front'] + d['bar'] / 2
    cut(s, box(xb - d['bar_end_relief'], x2 + 1,
               bc - pk / 2, bc + pk / 2, zc - pk / 2, zc + pk / 2))
    # vertical slots for the M3 socket screws (into the arm inserts)
    for yy in insert_ys(d):
        cut(s, slot(0, (x0 + d['flange_t'] / 2, yy, zc), d['m3_clear'], d['slot_travel'], d['flange_t'] + 2))
    # M3 through the tube's top wall and front wall into the bar's T-slots. The socket prints
    # flange face down, so print 'up' is +x and the teardrop roofs point that way.
    for xm in clamp_xs(d):
        cut(s, teardrop(2, (xm, bc, zc), (xm, bc, zc + h / 2 + 1), d['m3_clear'], (1, 0, 0)))
        cut(s, teardrop(1, (xm, by0 - 1, zc), (xm, bc, zc), d['m3_clear'], (1, 0, 0)))
    return s

# ---------------------------------------------------------------- finishing (real Fusion features)
def near(a, b, tol=0.35):
    return abs(a - b) < tol

def _normal(f, pt):
    ok, par = f.evaluator.getParameterAtPoint(pt)
    ok2, n = f.evaluator.getNormalAtParameter(par)
    if f.isParamReversed:
        n.scaleBy(-1.0)
    return n

def _convex(body, e, pt):
    """True/False for a sharp edge, None for a tangent (already blended) one."""
    fs = e.faces
    if fs.count != 2:
        return None
    n1, n2 = _normal(fs.item(0), pt), _normal(fs.item(1), pt)
    if n1.dotProduct(n2) > 0.999:
        return None
    v = V(n1.x + n2.x, n1.y + n2.y, n1.z + n2.z)
    if v.length < 1e-9:
        return None
    v.normalize()
    eps = 0.004                                   # 40 um off the edge, along the normal bisector
    p = adsk.core.Point3D.create(pt.x + v.x * eps, pt.y + v.y * eps, pt.z + v.z * eps)
    return body.pointContainment(p) == adsk.fusion.PointContainment.PointOutsidePointContainment

def _dir(e):
    """Unit chord direction of an edge, or None for a closed one. Survives a chamfer that
    only shortens the edge, so it is a good key for finding an edge again."""
    sv, ev = e.startVertex, e.endVertex
    if not sv or not ev:
        return None
    a, b = sv.geometry, ev.geometry
    v = V(b.x - a.x, b.y - a.y, b.z - a.z)
    if v.length < 1e-9:
        return None
    v.normalize()
    return v

def edges_basic(body):
    """[(edge, midpoint mm, geometry name, length mm, point)] - cheap, no convexity test."""
    out = []
    for e in body.edges:
        ev = e.evaluator
        ok, t0, t1 = ev.getParameterExtents()
        ok2, pm = ev.getPointAtParameter((t0 + t1) / 2.0)
        out.append((e, (pm.x * 10, pm.y * 10, pm.z * 10), type(e.geometry).__name__,
                    e.length * 10, pm))
    return out

def edges_of(body):
    """[(edge, midpoint mm, geometry name, length mm, convex?, direction)] as the body is now.
    The convexity test is a point-containment call per edge, so this is the slow one."""
    return [(e, m, k, L, _convex(body, e, pm), _dir(e)) for (e, m, k, L, pm) in edges_basic(body)]

def _match(info, key, tol=1.2):
    """Index in `info` of the edge that best matches (midpoint, direction), or -1.
    The tolerance is loose because a chamfer on a neighbour shifts an edge's midpoint."""
    m, v = key
    best, bd = -1, tol
    for i, (e, mm, k, L, pm) in enumerate(info):
        vv = _dir(e)
        if (v is None) != (vv is None):
            continue
        if v is not None and abs(v.dotProduct(vv)) < 0.9:
            continue
        dd = max(abs(mm[j] - m[j]) for j in range(3))
        if dd < bd:
            best, bd = i, dd
    return best

def _pick(body, keys):
    info = edges_basic(body)
    used, found = set(), []
    for key in keys:
        i = _match(info, key)
        if i >= 0 and i not in used:
            used.add(i)
            found.append(info[i][0])
        else:
            found.append(None)
    return found

def _apply(comp, edges, size, op, tangent=False):
    col = adsk.core.ObjectCollection.create()
    for e in edges:
        col.add(e)
    v = adsk.core.ValueInput.createByReal(size / 10.0)
    if op == 'fillet':
        fs = comp.features.filletFeatures
        inp = fs.createInput()
        inp.isRollingBallCorner = True
        inp.addConstantRadiusEdgeSet(col, v, tangent)
        fs.add(inp)
    else:
        cs = comp.features.chamferFeatures
        inp = cs.createInput2()
        inp.chamferEdgeSets.addEqualDistanceChamferEdgeSet(col, v, tangent)
        cs.add(inp)

def _apply_group(comp, body, keys, size, op, tangent=False):
    """One feature for the whole group so that Fusion blends the shared vertices properly;
    on failure, split and retry, so a single edge that cannot take it costs only itself."""
    if not keys:
        return 0, []
    es = [e for e in _pick(body, keys) if e is not None]
    if len(es) == len(keys):
        try:
            _apply(comp, es, size, op, tangent)
            return len(es), []
        except Exception:
            pass
    if len(keys) == 1:
        return 0, list(keys)
    h = len(keys) // 2
    o1, b1 = _apply_group(comp, body, keys[:h], size, op, tangent)
    o2, b2 = _apply_group(comp, body, keys[h:], size, op, tangent)
    return o1 + o2, b1 + b2

def finish(comp, body, d, rules):
    """rules: (name, 'fillet'|'chamfer', size, predicate(mid, kind, length, convex))"""
    for name, op, size, pred in rules:
        keys = [(m, v) for (e, m, k, L, cv, v) in edges_of(body) if pred(m, k, L, cv)]
        ok, bad = _apply_group(comp, body, keys, size, op)
        print('    %-13s %-7s %4.1f  %2d edge(s)%s'
              % (name, op, size, ok, '  %d FAILED' % len(bad) if bad else ''))
    # Everything still sharp and sticking out gets the same small chamfer. A rounded corner
    # and the two faces it joins are one tangent chain: take one edge of each chain and let
    # Fusion run the chamfer along it, or the corners fail.
    keys, seen = [], set()
    for (e, m, k, L, cv, v) in edges_of(body):
        if not cv or L < 1.2:
            continue
        chain = [x.tempId for x in e.tangentiallyConnectedEdges] + [e.tempId]
        if any(t in seen for t in chain):
            continue
        seen.update(chain)
        keys.append((m, v))
    ok, bad = _apply_group(comp, body, keys, d['edge_ch'], 'chamfer', True)
    print('    %-13s %-7s %4.1f  %2d edge(s)%s'
          % ('edge break', 'chamfer', d['edge_ch'], ok, '  %d FAILED' % len(bad) if bad else ''))
    for m, v in bad:
        print('        no chamfer at %7.2f %7.2f %7.2f' % m)

def bracket_rules(d):
    return [
        ('nose taper', 'chamfer', d['arm_nose_ch'],
         lambda m, k, L, cv: near(m[1], d['arm_y0']) and near(m[2], d['arm_z1']) and L > 4.0),
        ('step blend', 'fillet', d['blend_r'],
         lambda m, k, L, cv: near(m[1], d['flange_y1']) and near(m[2], d['yext_top']) and L > 4.0),
        ('plate gusset', 'fillet', d['blend_r'],
         lambda m, k, L, cv: near(m[0], d['arm_x0']) and near(m[1], d['plate_y0'])
                             and m[2] > d['yext_top'] and cv is False),
    ]

def socket_rules(d):
    x1 = d['flange_x1']
    x2 = d['bar_end_x'] + d['tube_len']
    bc = d['bar_front'] + d['bar'] / 2
    pk = d['pocket']
    off = lambda m: max(abs(m[1] - bc), abs(m[2] - d['bar_zc']))
    return [
        ('bar lead-in', 'chamfer', d['lead_in'],
         lambda m, k, L, cv: near(m[0], x2) and off(m) < pk / 2 + 0.6),
        ('tube root', 'fillet', d['tube_root_r'],
         lambda m, k, L, cv: near(m[0], x1) and cv is False and off(m) > pk / 2 + 0.5),
    ]

# ---------------------------------------------------------------- part labels
def face_at(body, point, normal):
    """The planar face of `body` through `point` (mm) whose outward normal is `normal`."""
    want = normal.copy(); want.normalize()
    pt = Pt(*point)
    best, ba = None, 0.0
    for f in body.faces:
        pl = adsk.core.Plane.cast(f.geometry)
        if not pl:
            continue
        n = pl.normal.copy()
        if f.isParamReversed:
            n.scaleBy(-1.0)
        if n.dotProduct(want) < 0.999:
            continue
        o = pl.origin
        if abs((pt.x - o.x) * n.x + (pt.y - o.y) * n.y + (pt.z - o.z) * n.z) > 0.002:
            continue
        if f.area > ba:
            best, ba = f, f.area
    return best

def label(comp, body, text, origin, right, up, h, depth):
    """Deboss `text` into the face of `body` through `origin` (mm), reading along `right`.

    Sketch text always reads along its sketch's own x axis, which on a face sketch is whatever
    Fusion picked, so the glyphs are cut on the X-Y plane (where that axis is known) and the
    resulting solid is moved onto the face and subtracted."""
    n = V(*right).crossProduct(V(*up))             # face normal, toward the reader
    if face_at(body, origin, n) is None:
        raise RuntimeError('no face at %s' % (origin,))
    sk = comp.sketches.add(comp.xYConstructionPlane)
    sk.isLightBulbOn = False
    ts = sk.sketchTexts
    ti = ts.createInput2(text, h / 10.0)
    # The box has to hold the whole string or Fusion wraps it; it is centred on the origin, so
    # making it generous does not move a single-character label.
    bw = max(h, 0.75 * h * len(text))
    bh = 1.6 * h
    ti.setAsMultiLine(adsk.core.Point3D.create(-bw / 20.0, -bh / 20.0, 0),
                      adsk.core.Point3D.create(bw / 20.0, bh / 20.0, 0),
                      adsk.core.HorizontalAlignments.CenterHorizontalAlignment,
                      adsk.core.VerticalAlignments.MiddleVerticalAlignment, 0.0)
    txt = ts.add(ti)
    ex = comp.features.extrudeFeatures
    ei = ex.createInput(txt, adsk.fusion.FeatureOperations.NewBodyFeatureOperation)
    ei.setDistanceExtent(False, adsk.core.ValueInput.createByReal(-depth / 10.0))
    made = ex.add(ei)
    # Each glyph can come out as its own body, so take all of them, not just the first.
    # sketch x -> right, y -> up, z -> out of the face; 0.1 mm proud so the cut is clean
    m = adsk.core.Matrix3D.create()
    m.setWithCoordinateSystem(Pt(origin[0] + n.x * 0.1, origin[1] + n.y * 0.1, origin[2] + n.z * 0.1),
                              V(*right), V(*up), n)
    glyphs = []
    for i in range(made.bodies.count):
        tmp = TB.copy(made.bodies.item(i))
        TB.transform(tmp, m)
        glyphs.append(tmp)
    for i in range(made.bodies.count - 1, -1, -1):
        made.bodies.item(i).deleteMe()
    col = adsk.core.ObjectCollection.create()
    for g in glyphs:
        tool = comp.bRepBodies.add(g)
        tool.name = 'label tool'
        col.add(tool)
    cf = comp.features.combineFeatures
    ci = cf.createInput(body, col)
    ci.operation = adsk.fusion.FeatureOperations.CutFeatureOperation
    ci.isKeepToolBodies = False
    cf.add(ci)
    sk.deleteMe()

def label_all(comp, d, cx):
    """L / R on each part, on a face that is a vertical wall in its own print orientation."""
    ay = (d['arm_y0'] + d['flange_y1']) / 2
    az = (d['arm_z0'] + d['arm_z1']) / 2
    sy = (d['bar_front'] + d['bar'] + d['tube_wall'] + d['bar_fit'] / 2) - 6.0
    sx = d['flange_x1'] + 4.5
    sz = d['bar_zc'] + d['tube_h'] / 2
    jobs = [
        # body,        text, origin,                 right,      up,        height
        ('Bracket L', 'L', (d['arm_x0'], ay, az),    (0, -1, 0), (0, 0, 1), d['label_h']),
        ('Bracket R', 'R', (2 * cx - d['arm_x0'], ay, az), (0, 1, 0), (0, 0, 1), d['label_h']),
        ('Socket L',  'L', (sx, sy, sz),             (1, 0, 0),  (0, 1, 0), d['label_h_s']),
        ('Socket R',  'R', (2 * cx - sx, sy, sz),    (1, 0, 0),  (0, 1, 0), d['label_h_s']),
    ]
    for name, text, origin, right, up, h in jobs:
        body = [b for b in comp.bRepBodies if b.name == name]
        if not body:
            continue
        try:
            label(comp, body[0], text, origin, right, up, h, d['label_depth'])
            print('    label %-10s "%s"' % (name, text))
        except Exception:
            print('    label %-10s FAILED:\n%s' % (name, traceback.format_exc()))

# ---------------------------------------------------------------- build
def run(_context: str):
    app = adsk.core.Application.get()
    des = adsk.fusion.Design.cast(app.activeProduct)
    root = des.rootComponent
    host = [o for o in root.occurrences if o.component.name == 'INDX Front Dock']
    host = host[0].component if host else root
    for o in list(host.occurrences):
        if o.component.name == 'Front dock brackets':
            o.deleteMe()
    occ = host.occurrences.addNewComponent(adsk.core.Matrix3D.create())
    comp = occ.component
    comp.name = 'Front dock brackets'
    d = D
    cx = d['gantry_cx']

    # left-hand parts, shaped and finished, then mirrored so both sides are identical
    left = {'Bracket L': (bracket_left(d), bracket_rules(d)),
            'Socket L': (socket_left(d), socket_rules(d))}
    for name, (temp, rules) in left.items():
        b = comp.bRepBodies.add(temp)
        b.name = name
        print('  %s' % name)
        finish(comp, b, d, rules)
    for name, mirrored in (('Bracket R', 'Bracket L'), ('Socket R', 'Socket L')):
        src = [b for b in comp.bRepBodies if b.name == mirrored][0]
        b = comp.bRepBodies.add(mirror_x(src, cx))
        b.name = name
    label_all(comp, d, cx)

    x_l = d['bar_end_x']; x_r = 2 * cx - x_l
    bar = comp.bRepBodies.add(box(x_l, x_r, d['bar_front'], d['bar_front'] + d['bar'],
                                  d['bar_zc'] - d['bar'] / 2, d['bar_zc'] + d['bar'] / 2))
    bar.name = '1515 bar (reference, buy)'
    # Bondtech dock copies at the dock pitch (reference geometry, GPL-3.0)
    dk = [o for o in root.allOccurrences if o.name.startswith('INDX Tool Dock 1515 Makerbeam')]
    if dk:
        src = dk[0]
        # the reference dock holds a tool centred on the X-carriage block (x = 127, bar front 87.39)
        dy = d['bar_front'] - 87.39
        for i in range(d['docks']):
            dx = (i - (d['docks'] - 1) / 2) * d['dock_pitch'] + (cx - 127.0)
            for body in src.component.bRepBodies:
                b = TB.copy(body); TB.transform(b, src.transform2)
                m = adsk.core.Matrix3D.create(); m.translation = V(dx / 10, dy / 10, 0)
                TB.transform(b, m)
                nb = comp.bRepBodies.add(b)
                nb.name = 'Dock %d (Bondtech, reference)' % i

    for k in ('plate_y0', 'plate_y1', 'bar_front', 'bar_len', 'span', 'reach', 'tube_len',
              'arm_x0', 'arm_x1', 'arm_z0', 'bar_end_x', 'nozzle_min_y'):
        print('%-14s %8.2f' % (k, d[k]))
    import os
    # Repo's scripts/ folder. When Fusion runs this through an exec/console that does not
    # set __file__, point INDX_REPO_SCRIPTS at it instead.
    here = os.path.dirname(os.path.abspath(__file__)) if '__file__' in globals() \
        else os.environ.get('INDX_REPO_SCRIPTS', os.getcwd())
    out = os.path.join(here, '..', 'stl')
    out = os.path.normpath(out); os.makedirs(out, exist_ok=True)
    em = des.exportManager
    for b in comp.bRepBodies:
        if 'reference' in b.name:
            continue
        o = em.createSTLExportOptions(b, os.path.join(out, 'indx_front_dock_' + b.name.lower().replace(' ', '_') + '.stl'))
        o.meshRefinement = adsk.fusion.MeshRefinementSettings.MeshRefinementHigh
        em.execute(o)
    step = os.path.normpath(os.path.join(out, '..', 'cad', 'indx_front_dock_brackets.step'))
    em.execute(em.createSTEPExportOptions(step, comp))
    print('exported to', out, 'and', step)
    for b in comp.bRepBodies:
        bb = b.boundingBox
        print('%-32s vol %8.1f cm3  bbox %.1f %.1f %.1f -> %.1f %.1f %.1f' % (
            b.name, b.volume, bb.minPoint.x * 10, bb.minPoint.y * 10, bb.minPoint.z * 10,
            bb.maxPoint.x * 10, bb.maxPoint.y * 10, bb.maxPoint.z * 10))
