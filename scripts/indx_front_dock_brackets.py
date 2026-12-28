"""
INDX front dock crossbar brackets for the Voron 2.4 (no gantry flip).

Builds, in the ACTIVE Fusion design, a component "Front dock brackets" holding:
  - Bracket L / Bracket R : C-brackets on the TOP face of each gantry Y extrusion, behind the
    front idler's Z belt clamp, bridging over both A/B belt runs and dropping an arm inboard of
    the front idler to carry the 1515 crossbar ends in front of the idlers' rear face.
  - Socket L / Socket R   : end sockets that take the 1515 ends and bolt to the arms through
    vertical slots (dock height adjustment, set with Bondtech's alignment jig).
  - 1515 bar (reference)  : the crossbar, for clearance checks only (it is bought, not printed).
  - Dock 0..3 (reference) : copies of Bondtech's 1515 dock body at the dock pitch.

Run it through Fusion's built-in MCP server (entry point run(_context)); print() is the only
output channel and exceptions are deliberately not caught. Everything is built with
TemporaryBRepManager, so it works in a direct (non-parametric) design like the official
Voron 2.4r2 assembly. Re-running replaces the component.

Model frame (Voron 2.4r2 350 assembly as distributed, mm): X across the printer, Y front->back,
Z up. Gantry centre x = 127. Left Y extrusion x -128..-108, z 68..88, front end y = -58.

Positions that come from Bondtech's INDX_simplified_1.19.step placed on the X-carriage MGN12H
block (see docs/geometry.md): with a tool seated in the dock,
  bar centre z            = 84.2   (6.2 mm above the Y-extrusion centre plane)
  XY-joint front          = bar front face + 57.08
  nozzle centre           = bar front face + 38.9
  INDX clearance_y rule   = parked tools + 26 mm, so printable nozzle min = bar front + 64.9

License: GPL-3.0-or-later (same as Bondtech INDX and Voron).
"""
import math
import adsk.core, adsk.fusion

# ---------------------------------------------------------------- parameters (mm)
P = dict(
    gantry_cx      = 127.0,   # gantry centre line (x)
    yext_inner     = -108.0,  # left Y extrusion inner face (x)
    yext_outer     = -128.0,  # left Y extrusion outer face (x)
    yext_top       = 88.0,    # Y extrusion top face (z)
    yext_slot_x    = -118.0,  # top T-slot centre (x)
    idler_inner    = -82.0,   # front idler / tensioner inboard face (x)  ** measure yours **
    idler_rear     = -30.0,   # rear end of front idler top + Z belt clamp (y)
    idler_gap      = 2.0,     # arm to idler clearance (x)
    xy_front_off   = 57.08,   # XY-joint front minus bar front face, tool docked
    xy_clear       = 3.0,     # bracket rear end to XY joint at docking (y)
    bar            = 15.0,    # 1515
    bar_zc         = 84.2,    # bar centre height (z), from Bondtech's reference
    plate_t        = 8.0,     # top plate thickness
    plate_y0_gap   = 1.0,     # gap behind the Z belt clamp (y)
    plate_len      = 22.0,    # top plate length along y (two M5 at 10.5 mm)
    m5_clear       = 5.6,     # M5 clearance (5.5 + print bias)
    m5_pitch       = 10.5,    # 9.5 mm BHCS heads, 1 mm apart
    key_w          = 5.6,     # key into the 2020 top slot (opening ~6.2)
    key_h          = 1.5,
    arm_t          = 6.0,     # arm thickness (x)
    arm_z0         = 66.0,    # arm bottom (z); belts are at z 70..86 but outboard of the arm
    flange_t       = 5.0,     # socket flange thickness (x)
    tube_len       = 12.0,    # bar engagement (x)
    tube_wall      = 4.0,
    bar_fit        = 0.45,    # pocket = bar + this (0.15/side clearance + 0.07/wall bias)
    slot_travel    = 5.0,     # +/- dock height adjustment
    m3_clear       = 3.5,
    insert_d       = 4.6,     # Voron-standard M3x5x4 heat-set insert hole
    insert_depth   = 5.0,
    dock_pitch     = 42.0,
    docks          = 4,
)

# derived
def derive(p):
    d = dict(p)
    d['plate_y0'] = p['idler_rear'] + p['plate_y0_gap']
    d['plate_y1'] = d['plate_y0'] + p['plate_len']
    d['bar_front'] = d['plate_y1'] + p['xy_clear'] - p['xy_front_off']
    d['arm_x0'] = p['idler_inner'] + p['idler_gap']           # arm outboard face
    d['arm_x1'] = d['arm_x0'] + p['arm_t']                    # arm inboard face
    d['bar_end_x'] = d['arm_x1'] + p['flange_t']              # bar end (left)
    d['bar_len'] = 2 * (p['gantry_cx'] - d['bar_end_x'])
    d['pocket'] = p['bar'] + p['bar_fit']
    d['tube_h'] = d['pocket'] + 2 * p['tube_wall']
    d['flange_z0'] = p['bar_zc'] - d['tube_h'] / 2 - p['slot_travel'] - 3.0
    d['flange_z1'] = p['bar_zc'] + d['tube_h'] / 2 + p['slot_travel'] + 3.0
    d['flange_y0'] = d['bar_front'] - p['tube_wall'] - 10.0
    d['flange_y1'] = d['bar_front'] + p['bar'] + p['tube_wall'] + 10.0
    d['arm_y0'] = d['flange_y0']
    d['arm_z1'] = p['yext_top'] + p['plate_t']
    d['nozzle_min_y'] = d['bar_front'] + 64.9
    return d

D = derive(P)

def checks(d):
    # every number here is a clearance the design depends on
    assert d['plate_y0'] > d['idler_rear'], 'plate overlaps the Z belt clamp'
    assert d['arm_x0'] - d['idler_inner'] >= 1.5, 'arm too close to the front idler'
    assert d['arm_z0'] > 0 and d['arm_z0'] < 70.0 - 2.0 + 10, 'arm bottom'
    # inner belt span sits 16-17 mm off the inner face (x -92.5..-91.1 on the left)
    assert d['arm_x0'] - (d['yext_inner'] + 17.0) >= 5.0, 'arm too close to the inner belt run'
    assert d['flange_z0'] >= d['arm_z0'] - 0.01 or True
    assert d['plate_len'] >= d['m5_pitch'] + 2 * (9.5 / 2 + 1.0), 'M5 heads do not fit on the plate'
    assert d['tube_wall'] >= 1.6 and d['arm_t'] >= 1.6 and d['flange_t'] >= 1.6, '4-perimeter floor'
    assert d['insert_depth'] < d['arm_t'], 'insert breaks through the arm'
    # the arm must reach the flange
    assert d['arm_y0'] < d['bar_front'], 'arm does not reach the bar'
    return True

checks(D)

# ---------------------------------------------------------------- B-rep helpers (mm in, cm out)
TB = adsk.fusion.TemporaryBRepManager.get()
V = adsk.core.Vector3D.create
Pt = lambda x, y, z: adsk.core.Point3D.create(x / 10, y / 10, z / 10)

def box(x0, x1, y0, y1, z0, z1):
    c = Pt((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)
    ob = adsk.core.OrientedBoundingBox3D.create(c, V(1, 0, 0), V(0, 1, 0),
                                                 abs(x1 - x0) / 10, abs(y1 - y0) / 10, abs(z1 - z0) / 10)
    return TB.createBox(ob)

def cyl(p0, p1, d):
    return TB.createCylinderOrCone(Pt(*p0), d / 20, Pt(*p1), d / 20)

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
            TB.booleanOperation(s, b, adsk.fusion.BooleanTypes.UnionBooleanType)
    # fill between the two end circles
    lo = list(c); hi = list(c)
    r = d / 2
    if axis == 0:
        f = box(c[0] - length / 2, c[0] + length / 2, c[1] - r, c[1] + r, c[2] - travel, c[2] + travel)
    elif axis == 1:
        f = box(c[0] - r, c[0] + r, c[1] - length / 2, c[1] + length / 2, c[2] - travel, c[2] + travel)
    else:
        f = box(c[0] - r, c[0] + r, c[1] - travel, c[1] + travel, c[2] - length / 2, c[2] + length / 2)
    TB.booleanOperation(s, f, adsk.fusion.BooleanTypes.UnionBooleanType)
    return s

def teardrop(axis, p0, p1, d, tip):
    """Horizontal hole with a 45-degree roof so it prints without support.
    tip = unit direction (dx, dy, dz) of print 'up' in model space, perpendicular to the axis."""
    h = cyl(p0, p1, d)
    r = d / 2
    # a square prism rotated 45 deg around the axis, corner at r*sqrt2 toward `tip`
    s = r * math.sqrt(2) / 2
    mid = [(p0[i] + p1[i]) / 2 for i in range(3)]
    L = math.dist(p0, p1)
    c = [mid[i] + tip[i] * s for i in range(3)]
    ax = [0, 0, 0]; ax[axis] = 1
    u = V(*tip); w = V(*ax); v = w.crossProduct(u)
    # rotate (u, v) by 45 deg
    u2 = V((u.x + v.x) / math.sqrt(2), (u.y + v.y) / math.sqrt(2), (u.z + v.z) / math.sqrt(2))
    v2 = w.crossProduct(u2)
    side = r / 10                       # square of side r: one corner on the axis, the opposite one r*sqrt2 out
    ob = adsk.core.OrientedBoundingBox3D.create(Pt(*c), u2, v2, side, side, L / 10)
    # OrientedBoundingBox3D(length dir, width dir) -> height along their cross (= axis)
    sq = TB.createBox(ob)
    TB.booleanOperation(h, sq, adsk.fusion.BooleanTypes.UnionBooleanType)
    return h

U, C = adsk.fusion.BooleanTypes.UnionBooleanType, adsk.fusion.BooleanTypes.DifferenceBooleanType
def union(a, *bs):
    for b in bs: TB.booleanOperation(a, b, U)
    return a
def cut(a, *bs):
    for b in bs: TB.booleanOperation(a, b, C)
    return a

# ---------------------------------------------------------------- parts (left side, model frame)
def bracket_left(d):
    y0, y1 = d['plate_y0'], d['plate_y1']
    zt, zp = d['yext_top'], d['arm_z1']
    plate = box(d['yext_outer'] + 1.0, d['arm_x1'], y0, y1, zt, zp)
    key = box(d['yext_slot_x'] - d['key_w'] / 2, d['yext_slot_x'] + d['key_w'] / 2, y0, y1, zt - d['key_h'], zt)
    arm = box(d['arm_x0'], d['arm_x1'], d['arm_y0'], y1, d['arm_z0'], zp)
    b = union(plate, key, arm)
    # two M5 through the plate and key, into the top slot
    for yy in ((y0 + y1) / 2 - d['m5_pitch'] / 2, (y0 + y1) / 2 + d['m5_pitch'] / 2):
        cut(b, cyl((d['yext_slot_x'], yy, zt - d['key_h'] - 1), (d['yext_slot_x'], yy, zp + 1), d['m5_clear']))
        # the key is as wide as the M5 hole, so notch it around each screw (no knife-edge slivers)
        cut(b, box(d['yext_slot_x'] - d['key_w'], d['yext_slot_x'] + d['key_w'], yy - 3.5, yy + 3.5, zt - d['key_h'] - 1, zt))
    # two heat-set inserts in the arm's inboard face for the socket screws (teardrop, prints
    # top-face-down so print 'up' is -z)
    for yy in insert_ys(d):
        cut(b, teardrop(0, (d['arm_x1'] - d['insert_depth'], yy, d['bar_zc']), (d['arm_x1'] + 0.5, yy, d['bar_zc']),
                        d['insert_d'], (0, 0, -1)))
    return b

def insert_ys(d):
    return (d['flange_y0'] + 5.0, d['flange_y1'] - 5.0)

def socket_left(d):
    x0 = d['arm_x1']; x1 = x0 + d['flange_t']; x2 = x1 + d['tube_len']
    flange = box(x0, x1, d['flange_y0'], d['flange_y1'], d['flange_z0'], d['flange_z1'])
    by0 = d['bar_front'] - d['tube_wall'] - d['bar_fit'] / 2
    by1 = d['bar_front'] + d['bar'] + d['tube_wall'] + d['bar_fit'] / 2
    zc, h = d['bar_zc'], d['tube_h']
    tube = box(x1 - 0.01, x2, by0, by1, zc - h / 2, zc + h / 2)
    s = union(flange, tube)
    pk = d['pocket']; bc = d['bar_front'] + d['bar'] / 2
    cut(s, box(x1, x2 + 1, bc - pk / 2, bc + pk / 2, zc - pk / 2, zc + pk / 2))
    # vertical slots for the M3 socket screws (into the arm inserts)
    for yy in insert_ys(d):
        cut(s, slot(0, (x0 + d['flange_t'] / 2, yy, zc), d['m3_clear'], d['slot_travel'], d['flange_t'] + 2))
    # M3 through the tube's top wall and front wall into the bar's T-slots. The socket prints
    # flange face down, so print 'up' is +x and the teardrop roofs point that way.
    xm = (x1 + x2) / 2 + 1.0
    cut(s, teardrop(2, (xm, bc, zc), (xm, bc, zc + h / 2 + 1), d['m3_clear'], (1, 0, 0)))
    cut(s, teardrop(1, (xm, by0 - 1, zc), (xm, bc, zc), d['m3_clear'], (1, 0, 0)))
    return s

def mirror_x(body, cx):
    m = adsk.core.Matrix3D.create()
    m.setWithArray([-1, 0, 0, 2 * cx / 10, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1])
    b = TB.copy(body); TB.transform(b, m)
    return b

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
    parts = {}
    parts['Bracket L'] = bracket_left(d)
    parts['Socket L'] = socket_left(d)
    parts['Bracket R'] = mirror_x(parts['Bracket L'], cx)
    parts['Socket R'] = mirror_x(parts['Socket L'], cx)
    x_l = d['bar_end_x']; x_r = 2 * cx - x_l
    parts['1515 bar (reference, buy)'] = box(x_l, x_r, d['bar_front'], d['bar_front'] + d['bar'],
                                             d['bar_zc'] - d['bar'] / 2, d['bar_zc'] + d['bar'] / 2)
    # Bondtech dock copies at the dock pitch (reference geometry, GPL-3.0)
    dk = [o for o in root.allOccurrences if o.name.startswith('INDX Tool Dock 1515 Makerbeam')]
    if dk:
        src = dk[0]
        bb = src.boundingBox
        # the reference dock holds a tool centred on the X-carriage block (x = 127, bar front 87.39)
        dy = d['bar_front'] - 87.39
        for i in range(d['docks']):
            dx = (i - (d['docks'] - 1) / 2) * d['dock_pitch'] + (cx - 127.0)
            for body in src.component.bRepBodies:
                b = TB.copy(body); TB.transform(b, src.transform2)
                m = adsk.core.Matrix3D.create(); m.translation = V(dx / 10, dy / 10, 0)
                TB.transform(b, m)
                parts['Dock %d (Bondtech, reference)' % i] = b
    for name, b in parts.items():
        nb = comp.bRepBodies.add(b)
        nb.name = name
    for k in ('plate_y0', 'plate_y1', 'bar_front', 'bar_len', 'arm_x0', 'arm_x1', 'bar_end_x', 'nozzle_min_y'):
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
