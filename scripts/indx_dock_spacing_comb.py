"""
INDX dock spacing comb - a printed gauge that sets the dock pitch on the 1515 crossbar.

Builds, in the ACTIVE Fusion design, a component "Dock spacing comb" holding one body: a comb
whose teeth drop over the 1515 between neighbouring docks. Push each dock up against a tooth,
tighten it, lift the comb off. The teeth are (pitch - dock width) wide, so the docks come out
at `pitch` centres, and the sight slot in the middle tooth lines the row up on a centre mark.

Why the pitch is what it is (all measured off Bondtech's INDX_simplified_1.19.step, placed on
the Voron X carriage - see docs/geometry.md):

  * A tool parked in a neighbouring dock sits in the same Y and Z band as the head when the head
    is docking. Tool changes are XY moves at a safe Y, so the only case that matters is the head
    standing at one dock with tools parked either side of it.
  * Head body and front covers: 50.0 mm wide, so 25.0 mm each side of the tool axis.
  * A parked tool: 20.0 mm wide at its front flange, 16.0 mm behind that.
  * Part cooling is what really sets the number:
        none                       25.00 + 10.00 = 35.00 mm  (Bondtech's own CAD draws two docks
                                                               at exactly 35.00 mm, i.e. touching)
        CPAP ducts                 31.22 +  9.75 = 40.97 mm
        Radial (dual 4010) ducts   37.17 +  9.75 = 46.92 mm
    Those are hard floors - metal touching metal, zero clearance.

The default here is 50 mm with the dual-4010 ducts fitted: about 3 mm of air to the tool parked
either side, and on a 350 it puts the four docks near X = 100 / 150 / 200 / 250.

The pitch does NOT have to be accurate. INDX measures each dock's real X itself
(CALIBRATE_DOCK_X TOOL=n) and stores it, so the comb only has to get every dock inside the
clearance envelope and the row roughly centred. Half a millimetre out is nothing.

`dock_w` is the one number to check against your own parts: the dock's widest dimension along
the bar. Bondtech's CAD says 26.9 mm. Measure yours with calipers and re-run if it differs.

Run it through Fusion's built-in MCP server (entry point run(_context)); print() is the only
output channel. It reuses the helpers in indx_front_dock_brackets.py, which lives beside it.

License: GPL-3.0-or-later (same as Bondtech INDX and Voron).
"""
import os
import sys

import adsk.core, adsk.fusion

HERE = os.path.dirname(os.path.abspath(__file__)) if '__file__' in globals() \
    else os.environ.get('INDX_REPO_SCRIPTS', os.getcwd())
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import importlib                                # noqa: E402
import indx_front_dock_brackets as fdb          # noqa: E402  (box/cut/finish/label helpers)
importlib.reload(fdb)                           # Fusion keeps modules loaded between runs

# ---------------------------------------------------------------- parameters (mm)
# Zero-clearance floors from Bondtech's CAD: head half width + parked tool half width.
FLOOR = {'none': 35.00, 'cpap': 40.97, 'radial4010': 46.92}

P = dict(
    # ---- interface: measured off the parts ----
    cooling        = 'radial4010',  # 'none' | 'cpap' | 'radial4010' (the Radial Part Cooling S)
    pitch          = 50.0,    # dock centre to centre along the bar
    dock_w         = 26.9,    # dock's widest dimension along the bar  ** measure yours **
    docks          = 4,
    bar            = 15.0,    # 1515 crossbar
    bar_fit        = 0.4,     # notch = bar + this, so the comb drops on without forcing
    notch_d        = 10.0,    # how far the teeth reach down the bar's sides
    top_t          = 8.0,     # tooth material above the bar's top face: this is the band that
                              # touches the docks, and it covers their widest part
    leg_t          = 3.0,     # front leg thickness
    spine_gap      = 6.0,     # clear air behind the bar's tool-side face, for the docks' clamp
                              # screw heads; the spine starts here
    spine_t        = 5.0,
    bar_free       = None,    # bar length between the sockets. None = take it from the bracket
                              # script, which knows the bar length and the socket engagement.
    # ---- styling ----
    spine_ext      = 8.0,     # spine past the outer teeth, for stiffness and a grip
    sight_w        = 3.0,     # slot through the middle tooth, to see the bar's centre mark
    centre_w       = 2.0,     # centre groove down the spine's back
    centre_d       = 1.0,
    mouth_ch       = 1.0,     # lead-in where the teeth drop over the bar
    edge_ch        = 0.5,
    label_h        = 6.0,
    label_depth    = 0.5,
)


def derive(p):
    d = dict(p)
    if d['bar_free'] is None:
        d['bar_free'] = fdb.D['bar_len'] - 2 * fdb.D['tube_len']
    d['fingers'] = p['docks'] - 1
    d['gap'] = p['pitch'] - p['dock_w']           # tooth width = the air between two docks
    d['notch_w'] = p['bar'] + p['bar_fit']
    d['y_f'] = -(p['bar'] / 2 + p['leg_t'])       # front face (away from the toolhead)
    d['y_r'] = p['bar'] / 2 + p['spine_gap']      # tooth back = spine front
    d['y_s'] = d['y_r'] + p['spine_t']            # spine back
    d['z_b'] = p['bar'] / 2 - p['notch_d']        # bottom of the legs
    d['z_t'] = p['bar'] / 2 + p['top_t']          # top of the comb
    d['len'] = (d['fingers'] - 1) * p['pitch'] + d['gap'] + 2 * p['spine_ext']
    d['row_span'] = (p['docks'] - 1) * p['pitch'] + p['dock_w']
    d['margin'] = p['pitch'] - FLOOR[p['cooling']]
    # where to mark the bar: the comb's sight slot lines up with the bar's mid-length
    d['bar_mid'] = fdb.D['bar_len'] / 2.0
    return d


D = derive(P)


def checks(d):
    assert d['cooling'] in FLOOR, 'unknown part cooling'
    assert d['pitch'] >= FLOOR[d['cooling']], \
        'pitch %.1f is below the %.2f mm floor for %s: the head would hit a parked tool' \
        % (d['pitch'], FLOOR[d['cooling']], d['cooling'])
    assert d['gap'] >= 8.0, 'tooth thinner than 8 mm: widen the pitch or check dock_w'
    assert d['notch_d'] <= 13.0, \
        'teeth reach below the docks full-width band (the dock arm slopes away lower down)'
    assert d['leg_t'] >= 1.6 and d['spine_t'] >= 1.6, '4-perimeter floor'
    assert d['row_span'] <= d['bar_free'], \
        'the row (%.1f mm) does not fit the bar between the sockets (%.1f mm)' \
        % (d['row_span'], d['bar_free'])
    assert d['sight_w'] < d['gap'] - 4.0, 'sight slot too wide for the tooth'
    assert d['mouth_ch'] < d['leg_t'], 'lead-in eats the leg'
    assert d['fingers'] >= 1, 'need at least two docks'
    return True


checks(D)

box, cut, union = fdb.box, fdb.cut, fdb.union
near = fdb.near


# ---------------------------------------------------------------- geometry
def finger_x(d, i):
    """Centre of tooth i along the bar; the row is centred on x = 0."""
    return (i - (d['fingers'] - 1) / 2.0) * d['pitch']


def comb(d):
    """One solid. Printed top-face-down (model -z is print 'up'), which leaves every tooth
    face that sets the pitch as a vertical wall and needs no bridge over the bar notch."""
    body = box(-d['len'] / 2, d['len'] / 2, d['y_r'], d['y_s'], d['z_b'], d['z_t'])  # spine
    for i in range(d['fingers']):
        xc = finger_x(d, i)
        a, b = xc - d['gap'] / 2, xc + d['gap'] / 2
        tooth = box(a, b, d['y_f'], d['y_r'], d['z_b'], d['z_t'])
        cut(tooth, box(a - 1, b + 1, -d['notch_w'] / 2, d['notch_w'] / 2,
                       d['z_b'] - 1, d['bar'] / 2))        # the notch sits on the bar's top face
        union(body, tooth)
    # Sight slot through the middle tooth: with an even number of docks a tooth lands on the
    # row's centre, so the bar's own centre mark shows through it.
    if d['fingers'] % 2 == 1:
        cut(body, box(-d['sight_w'] / 2, d['sight_w'] / 2,
                      -d['notch_w'] / 2, d['notch_w'] / 2, d['bar'] / 2, d['z_t'] + 1))
    # and a groove down the spine's back on the same centre line
    cut(body, box(-d['centre_w'] / 2, d['centre_w'] / 2,
                  d['y_s'] - d['centre_d'], d['y_s'] + 1, d['z_b'], d['z_t']))
    return body


def comb_rules(d):
    return [
        ('bar lead-in', 'chamfer', d['mouth_ch'],
         lambda m, k, L, cv: near(m[2], d['z_b']) and near(abs(m[1]), d['notch_w'] / 2)),
    ]


# ---------------------------------------------------------------- build
def run(_context: str):
    app = adsk.core.Application.get()
    des = adsk.fusion.Design.cast(app.activeProduct)
    root = des.rootComponent
    for o in list(root.occurrences):
        if o.component.name == 'Dock spacing comb':
            o.deleteMe()
    m = adsk.core.Matrix3D.create()
    # parked clear of the printer, in front of it. Fusion's internal unit is cm.
    m.translation = adsk.core.Vector3D.create(127 / 10.0, -220 / 10.0, 100 / 10.0)
    occ = root.occurrences.addNewComponent(m)
    comp = occ.component
    comp.name = 'Dock spacing comb'
    d = D

    b = comp.bRepBodies.add(comb(d))
    b.name = 'Dock spacing comb'
    print('  Dock spacing comb')
    fdb.finish(comp, b, d, comb_rules(d))
    try:
        # on the spine's back face: a reader standing on the toolhead side looks along -y,
        # so their "right" is -x
        fdb.label(comp, b, 'INDX %.1f' % d['pitch'],
                  (-d['len'] / 4, d['y_s'], (d['z_b'] + d['z_t']) / 2),
                  (-1, 0, 0), (0, 0, 1), d['label_h'], d['label_depth'])
        print('    label        "INDX %.1f"' % d['pitch'])
    except Exception:
        import traceback
        print('    label FAILED:\n%s' % traceback.format_exc())

    out = os.path.normpath(os.path.join(HERE, '..', 'stl'))
    os.makedirs(out, exist_ok=True)
    em = des.exportManager
    o = em.createSTLExportOptions(b, os.path.join(out, 'indx_dock_spacing_comb.stl'))
    o.meshRefinement = adsk.fusion.MeshRefinementSettings.MeshRefinementHigh
    em.execute(o)
    step = os.path.normpath(os.path.join(HERE, '..', 'cad', 'indx_dock_spacing_comb.step'))
    em.execute(em.createSTEPExportOptions(step, comp))

    bb = b.boundingBox
    print('%-22s %8.2f' % ('pitch', d['pitch']))
    print('%-22s %8.2f  (%s floor %.2f, margin %.2f per side)'
          % ('tooth width', d['gap'], d['cooling'], FLOOR[d['cooling']], d['margin']))
    print('%-22s %8.2f' % ('row span', d['row_span']))
    print('%-22s %8.2f' % ('bar free between sockets', d['bar_free']))
    print('%-22s %8.2f' % ('mark the bar at', d['bar_mid']))
    print('%-22s %8.2f' % ('comb length', d['len']))
    print('dock centres from the bar centre: %s'
          % ', '.join('%+.1f' % ((i - (d['docks'] - 1) / 2.0) * d['pitch']) for i in range(d['docks'])))
    print('on a 350 (bed centre X 175): %s'
          % ', '.join('%.0f' % (175.0 + (i - (d['docks'] - 1) / 2.0) * d['pitch']) for i in range(d['docks'])))
    print('%-22s vol %6.2f cm3  bbox %.1f %.1f %.1f -> %.1f %.1f %.1f'
          % (b.name, b.volume, bb.minPoint.x * 10, bb.minPoint.y * 10, bb.minPoint.z * 10,
             bb.maxPoint.x * 10, bb.maxPoint.y * 10, bb.maxPoint.z * 10))
    print('exported to', out, 'and', step)
