"""
Re-render the images in docs/img from the Fusion assembly.

Run it the same way as indx_front_dock_brackets.py (Fusion's script editor or its MCP server).
It switches parts of the assembly on and off for the shots and turns everything back on at the
end, so it leaves the document as it found it.

License: GPL-3.0-or-later.
"""
import os
import adsk.core, adsk.fusion

OUT = None          # set from __file__, or INDX_REPO_SCRIPTS
W, H = 1600, 1100


def _comp(root, name):
    for o in root.allOccurrences:
        if o.component.name == name:
            return o
    return None


def show_all(root, on=True):
    for o in root.occurrences:
        o.isLightBulbOn = on
        for s in o.component.occurrences:
            s.isLightBulbOn = on


def only(root, names):
    """Leave only the named root occurrences (and all of their children) visible."""
    for o in root.occurrences:
        o.isLightBulbOn = o.name in names
        if o.isLightBulbOn:
            for s in o.component.occurrences:
                s.isLightBulbOn = True


def shot(app, path, target, eye, extents, fit=False, zoom=1.0):
    vp = app.activeViewport
    cam = vp.camera
    cam.target = adsk.core.Point3D.create(*[v / 10.0 for v in target])
    cam.eye = adsk.core.Point3D.create(*[v / 10.0 for v in eye])
    cam.upVector = adsk.core.Vector3D.create(0, 0, 1)
    cam.isSmoothTransition = False
    cam.viewExtents = extents / 10.0
    vp.camera = cam
    if fit:
        vp.fit()
    if zoom != 1.0:
        cam = vp.camera
        cam.viewExtents = cam.viewExtents * zoom
        cam.isSmoothTransition = False
        vp.camera = cam
    vp.refresh()
    ok = vp.saveAsImageFile(path, W, H)
    print('%-28s %s' % (os.path.basename(path), 'ok' if ok else 'FAILED'))


def run(_context: str):
    app = adsk.core.Application.get()
    des = adsk.fusion.Design.cast(app.activeProduct)
    root = des.rootComponent
    here = os.path.dirname(os.path.abspath(__file__)) if '__file__' in globals() \
        else os.environ.get('INDX_REPO_SCRIPTS', os.getcwd())
    out = os.path.normpath(os.path.join(here, '..', 'docs', 'img'))
    os.makedirs(out, exist_ok=True)
    fdb = _comp(root, 'Front dock brackets')
    bodies = {b.name: b for b in fdb.component.bRepBodies}

    # 1. the two printed parts on their own
    only(root, ('INDX Front Dock:1',))
    for name, b in bodies.items():
        b.isLightBulbOn = name in ('Bracket L', 'Socket L')
    ref = _comp(root, 'INDX reference (Bondtech, GPL-3.0)')
    if ref:
        ref.isLightBulbOn = False
    shot(app, os.path.join(out, 'parts.png'), (-95, -41, 83), (-230, -190, 170), 95)

    # 2. the left front corner, in the gantry
    only(root, ('Gantry:1', 'INDX Front Dock:1'))
    for name, b in bodies.items():
        b.isLightBulbOn = True
    if ref:
        ref.isLightBulbOn = False
    g = _comp(root, 'Gantry')
    for s in g.component.occurrences:
        if s.name in ('X Cable Chain:1', 'Y Cable Chain:1', 'Z_Chain_Guide:1'):
            s.isLightBulbOn = False
    shot(app, os.path.join(out, 'front_left.png'), (-60, -45, 84), (-230, -230, 190), 150)

    # 3. the whole printer
    show_all(root, True)
    if ref:
        ref.isLightBulbOn = False
    shot(app, os.path.join(out, 'overview.png'), (127, 175, 250), (-400, -800, 700), 600,
         fit=True, zoom=0.85)
    print('wrote to', out)
