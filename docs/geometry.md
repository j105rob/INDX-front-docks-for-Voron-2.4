# Geometry and how the numbers were found

All coordinates are in the Voron 2.4r2 350 Fusion assembly frame, mm: X across the printer, Y front to back, Z up.
Gantry centre x = 127. Left gantry Y extrusion x -128..-108, z 68..88, front end y = -58.

## INDX reference placement

Bondtech's `INDX_simplified_1.19.step` (+Y up, +Z toward the docks) was placed on the X-carriage MGN12H block
(block centre x 127.0, z 77.7, front face y 159.99) with the adapter's 20×20 hole pattern on the block and its back
face on the block face. Dock local frame to STEP frame: (-x, y+44, -z+28).

With a tool seated in the reference dock:

| Item | Value |
|---|---|
| Bar (1515) z range | 76.70..91.70 (centre 84.2, 6.2 above the Y-extrusion centre plane) |
| Bar front (spine side) to rear (tool side) | 15 mm, tool on the rear side |
| XY-joint front (GT2 idler) | bar front + 57.08 |
| Nozzle centre | bar front + 38.9 |
| Printable nozzle min | bar front + 64.9 (INDX `clearance_y` = parked tools + 26) |

## Dock spacing

The dock pitch is set by the toolhead, not by the dock body (26.9 mm wide, so docks could sit 26.9 mm apart and
touch). A tool change ends with the head standing at one dock, and the tools parked in the neighbouring docks are
in the same Y and Z band as the head, so the pitch has to clear the widest thing on the head.

Measured in the reference placement, as the distance from the tool axis to the outermost surface:

| Fitted to the head | Reach from the tool axis | Floor (that + the parked tool) |
|---|---|---|
| Head body and front covers | 25.00 | 35.00 |
| CPAP ducts | 31.22 | 40.97 |
| Radial part cooling, dual 4010 | 37.17 | 46.92 |

The parked tool reaches 10.00 mm from its own axis at the front flange (y 111.3..116.1) and 8.00 mm behind that,
and the ducts start at y 116.06, so the 10.00 mm figure is the one that counts. The dock bodies themselves never
come into it: they sit at y 78.3..103.3, entirely in front of the head, which reaches y 111.3 at the docking
position.

Bondtech's simplified assembly places its two docks (the MakerBeam XL and the standard-1515 variants) exactly
35.00 mm apart, which is the bare head's floor to the hundredth of a millimetre — that is a packing limit, not a
recommended spacing.

The default in this repo is **50 mm**, for a head with the Radial Part Cooling: 3.08 mm of air to each neighbour.
`scripts/indx_dock_spacing_comb.py` holds the floors and asserts against them, and builds the comb that sets the
pitch during assembly.

## Bar length and the socket extension

The span between the sockets is not a choice. The arm has to clear the front idler (`idler_inner` -82, plus 2 mm),
the arm is 6 mm thick and the socket flange 5, so the bar's end face lands at x -69 and the span is
2 × (127 − (−69)) = **392**. Anything shorter has to be made up in printed material.

That material goes in the socket rather than the bracket, for three reasons.

* **Clearance.** Reaching inboard with the *bracket* means bridging from the Y extrusion at the plate's y
  (-29..-7), and at the docking position the XY joint front sits at y -4.0 — a 3 mm gap, held across the whole
  width instead of over the 6 mm of arm that needs it today. Reaching inboard with the *socket* stays on the bar's
  own line, where there is nothing at all: sampling the gantry on a 2 mm grid over x -69..-23, y -65.5..-41.5,
  z 72..96.5 put zero points inside any body, and the nearest thing is the inner belt run at x -106..-92.
* **Bending moment.** Bar plus sockets is one beam supported at the two brackets. The moment is zero at a support
  and greatest at mid-span, so printed material at the ends carries the least load. At 46 mm of extension a 20 N
  docking push gives about 0.4 MPa in the 23.45 mm square section (W = 2149 mm³) and 0.014 mm of tip deflection —
  a factor of 50 under the 15 MPa limit used for the arm, and the aluminium takes the mid-span moment.
* **Nothing already printed is wasted.** The brackets are untouched: rebuilt at `bar_len` 300 they come out with
  an identical bounding box and a volume within 0.003 % (tessellation noise), so an already-printed bracket still
  fits.

The limit is `reach <= 60`, i.e. **bar_len >= 272** on a 350. Beyond that the engagement rule (`tube_len >=
reach/2`, 30 mm of bar inside each socket) and the dock row (`bar_len - 60 >= 180`) stop being comfortable.

Printed flange-down the extension is a solid column with the bar pocket as a blind hole opening upward, so nothing
overhangs; the layer lines run across the cantilever, which is the weak direction for FDM, and is why the 50×
stress margin above matters more than it looks.

## Gantry parts the brackets clear

| Part | Extent (left side) |
|---|---|
| Front idler B + tensioner | x -128..-82, y -86..-30, top z 96.1 |
| Z belt clamp upper | x -128..-108, y -58..-30, z 93.2..98.4 |
| Belts | outer span 1-2.5 mm off the Y-extrusion outer face; inner span 16-17 mm off the inner face, z 70..86 |
| XY joint | reaches 52 mm inboard of the outer face, z 40..97 |

## Default results

| Parameter | Value |
|---|---|
| Top plate | y -29..-7 |
| Bar front | y -61.08 |
| Bracket-to-bracket span | 392 |
| Bar length (this build) | 300, so 46 mm of socket extension per side |
| Arm | x -80..-74 |
| Printable nozzle min | y 3.8 |

Clearance check (Fusion minimum distance, every gantry body within 12 mm): Z belt clamp 1.02, front idler top 1.00,
tensioner 2.00, belt 2.00, side panel 4.0, XY joints translated to the docking position 3.16.

Arm strength: a 20 N lateral docking load at the bar end (68 mm lever, 6×30 mm section) gives about 7.6 MPa, under
the 15 MPa design limit used for printed ABS/ASA. The bar ties both arms together, which shares that load.

## What the head can reach without hitting anything

The clearance table above is the brackets against the **gantry** — parts that never move relative to them. It says
nothing about the **head**, which does move, and which grew a new neighbour when the sockets extended 46 mm inboard
to take a 300 mm bar. So the whole travel envelope was re-checked by true solid intersection (temporary BRep copies
of the head at each position, boolean-intersected with each bracket body — not bounding boxes, which are far too
coarse here and wrongly report contact at four separate places).

The head used is Bondtech's `INDX_simplified_1.19` with a tool seated and the **dual 4010 ducts** fitted, which are
wider than the CPAP adapter: 37.2 mm each side of the nozzle axis, against 25 mm for the bare head.

| Where | Result |
|---|---|
| Travelling at `clearance_y` (3.82), nozzle X 0 → 350 | **Clear of everything**, every 10 mm |
| Pushing into each dock (X 100/150/200/250, Y down to -22.18) | **Clear**; closest approach is Bondtech's own dock body at 2.97 mm |
| Bar, at full dock depth | 8.41 mm |
| Socket end, at full dock depth | 8.02 mm in X |

**The one contact in the envelope** is the part-cooling duct against a bracket's top plate, and it needs two things
at once: the nozzle in the last ~4 mm of X travel (X ≤ 0 or ≥ 350) **and** Y below 0. At `clearance_y` the head
clears by 4.07 mm; first contact is at nozzle Y -0.25. At X 4 — four millimetres in from the end — it is clear at
any Y the head can reach. So:

* **Keep `clearance_y` at or above 4.** Bondtech's `highest dock_y + 26` gives 3.82 here, which is fine. It is a
  problem only if a mis-measured `dock_y` drags it below zero.
* **Never jog Y below `clearance_y` except in a dock column.** INDX's own kinematics never do; a hand jog can.

**Keep the dock row inside nozzle X 92–258.** Outboard of that the ducts start to pass over a socket, and there is
then only about 0.3 mm of Y between them. The planned row (100/150/200/250, centred on the bed) sits 8 mm inside
each limit, and because the row spans 150 mm inside a 166 mm safe band, centring it on the bed is what maximises
that margin — there is 8 mm to give at each end and no more. After `CALIBRATE_DOCK_X`, check every measured
`tN_x` against those two numbers before setting `docks_calibrated: True`.

## Shape parameters

The parameters in the script are in two blocks. The `interface` block holds everything that touches the printer or
Bondtech's parts, and is what you measure and change for your machine. The `styling` block below it only changes
how the parts look; the script asserts that each of those values still fits in the material it is cut from, so a
radius cannot quietly eat a screw boss or a wall.

| Parameter | Default | What it shapes |
|---|---|---|
| `plate_r_out` / `plate_r_in` | 6 / 4 | top plate corners in plan view; the corner where the arm leaves the plate stays square |
| `arm_nose_r` | 8 | arm front-bottom radius |
| `arm_nose_ch` | 5 | 45 degree taper on the arm's front top (that corner is on the bed, so a round would be an overhang) |
| `arm_sweep_r` | 12 | the arm's underside sweeping up to the plate behind the socket |
| `flange_r` | 7 | socket flange corners |
| `tube_r` | 1.6 | socket tube corners, bounded by the 4 mm wall against the square bar pocket |
| `tube_end_ch` | 2.5 | taper on the tube's open end, cut into the solid because a chamfer feature cannot run past `tube_r` |
| `lead_in` | 1.0 | bar lead-in at the pocket mouth |
| `blend_r` | 3.0 | fillet at the plate-to-arm junctions |
| `tube_root_r` | 1.5 | fillet where the tube grows out of the flange |
| `edge_ch` | 0.5 | break on every remaining sharp outside edge |
| `label_h`, `label_h_s`, `label_depth` | 8, 5, 0.5 | the L/R marks |

The edge break is applied by classifying every edge of the finished solid as convex or concave (two face normals and
a point-containment test), taking one edge per tangent chain, and chamfering them in one feature so Fusion blends
the shared vertices. Thirteen edges on the socket's flange shoulder, where the slot mouths and the tube root fillet
crowd together, refuse a 0.5 mm chamfer and are left sharp; the script lists them when it runs. They are on an
inboard face and do not affect the fit.

### Print orientation and what it allows

The bracket prints with the top face of its plate on the bed, so model -Z is print "up"; the socket prints on its
flange face, so model +X is print "up". Every styling cut is chosen against that: the bed-side plane of each part is
left flat and sharp, rounds go on the faces pointing away from the bed, and anything that has to come off a bed-side
corner is a 45 degree chamfer. The heat-set insert holes and the bar screw holes are teardrops aimed at each part's
own print "up".
