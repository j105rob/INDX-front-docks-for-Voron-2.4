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
