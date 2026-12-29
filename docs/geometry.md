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
| Bar length | 392 |
| Arm | x -80..-74 |
| Printable nozzle min | y 3.8 |

Clearance check (Fusion minimum distance, every gantry body within 12 mm): Z belt clamp 1.02, front idler top 1.00,
tensioner 2.00, belt 2.00, side panel 4.0, XY joints translated to the docking position 3.16.

Arm strength: a 20 N lateral docking load at the bar end (68 mm lever, 6×30 mm section) gives about 7.6 MPa, under
the 15 MPa design limit used for printed ABS/ASA. The bar ties both arms together, which shares that load.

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
