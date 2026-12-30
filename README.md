# Bondtech INDX front docks for the Voron 2.4 (no gantry flip)

Mount the four Bondtech INDX tool docks on a **1515 crossbar across the front of a Voron 2.4 gantry**, so the
tool changer works without flipping the gantry to put the docks at the back.

The crossbar rides on the gantry (it moves in Z with the gantry). Tool changes are pure XY moves at any Z height,
which is what the INDX firmware expects.

![Overview](docs/img/overview.png)

> Status: **designed and clearance-checked in CAD, not yet printed or tested.** Built for a Voron 2.4r2 350 with
> stock front idlers geometry (ChaoticLab machined tensioners on the author's machine). Check the clearances on
> your own printer before printing (see "Before you print").

## How it works

```
 top view, left front corner (right side is a mirror image)

   Y extrusion (2020)    front idler / tensioner
   ┌──────────────────┐┌───────┐
   │  ░░ top plate ░░ ││       │   top plate: 2x M3 into the Y extrusion top slot,
   │  ░░ (bracket) ░░ ││       │   just behind the Z belt clamp
   └──────────────────┘└───────┘
                          ║ arm (bracket), runs forward inboard of the idler, 2 mm gap
                          ║
                    socket╠══════════════ 1515 crossbar ══════════════  docks hang on the bar
```

* **Bracket (L/R):** a C-shaped part. Its top plate sits on the top face of the gantry Y extrusion, behind the
  front idler's Z belt clamp, and bridges over both belt runs. An arm drops down inboard of the front idler and runs
  forward, so the bar ends land in front of the idlers at the same height as the Y extrusions (no 20 mm step).
* **Socket (L/R):** takes the bar end, and bolts to the arm through two **vertical slots (±5 mm)** so you can set
  the dock height with Bondtech's alignment jig.
* **1515 crossbar:** bought extrusion, cut to length. Bondtech's "INDX Tool Dock 1515" (MakerBeam XL 15×15
  profile, standard 1515 fits) clamp onto it at 42 mm pitch.

![The two printed parts](docs/img/parts.png)

Both parts are shaped the way Voron and Bondtech parts are: every outside edge is broken by 0.5 mm, the load path
from the plate into the arm is one large fillet, the arm's underside sweeps up to the plate instead of stepping, the
arm's nose is rounded below and tapered at 45 degrees on top, and the socket is a rounded plate wrapped around the
bar tube with a tapered open end. Each part carries a debossed **L** or **R** so the mirrored pairs cannot be
swapped. None of that touches the fit: the seat on the Y extrusion, the M3 pattern, the T-slot key, the arm position
inboard of the idler, the bar pocket and the screw positions all come from the `interface` parameters at the top of
the script, and the `styling` ones below them only change shape. See [docs/geometry.md](docs/geometry.md).

The bar position comes from Bondtech's own reference model (`INDX_simplified_1.19.step`) mounted on the Voron
X carriage with Bondtech's MGN12 X-carriage adapter: with a tool seated in a dock, the bar centre sits 6.2 mm above
the Y-extrusion centre plane.

## Bill of materials (per printer)

| Qty | Part | Notes |
|---|---|---|
| 1 | Bracket L, Bracket R (printed) | `stl/indx_front_dock_bracket_l.stl`, `_r.stl` |
| 1 | Socket L, Socket R (printed) | `stl/indx_front_dock_socket_l.stl`, `_r.stl` |
| 1 | 1515 extrusion, **392 mm** (350 printer) | 300 printer: 342 mm; 250: 292 mm. Measure between your sockets. |
| 4 | Bondtech INDX Tool Dock 1515 | Bondtech part ACC01STS41816 |
| 4 | M3×16 BHCS + 2020 M3 drop-in T-nut | top plates into the Y-extrusion top slot (2 per side) |
| 4 | M3×10 SHCS + M3 washer | socket to bracket arm (2 per side, through the slots) |
| 4 | M3 heat-set insert, Voron standard (M3×5×4) | in the bracket arms |
| 4 | M3×8 SHCS + 1515 T-nut (M3) | socket clamps the bar (top and front wall, per side) |

The docks come with their own hardware from Bondtech.

> **Why M3 at the Y extrusion.** M3 drop-in T-nuts go into a 2020 slot from the face, so the brackets can go on
> without stripping the gantry down. The screw has 9.5 mm of bracket to get through (8 mm plate + the 1.5 mm
> T-slot key) before it reaches the nut, so **M3×16** is the size to use — M3×12 only catches about two threads.
> To offset the smaller fastener the two screws sit 14 mm apart rather than 10.5, which is what carries the
> bracket's forward overhang, and nothing else about the fit moved.

## Printing

Voron standard settings: 0.4 nozzle, 0.2 layer, 4 walls, 5 top/bottom, 40 % infill, ABS or ASA. No supports:
horizontal holes are teardrops.

| Part | Orientation |
|---|---|
| Bracket L/R | top face of the plate down on the bed (the key that goes into the extrusion slot points up) |
| Socket L/R | flange face (the face that touches the bracket arm) down on the bed |

Both shapes are built for those orientations: in each one every overhang is 45 degrees or steeper, the rounded
corners lie in planes that print as vertical walls, and the horizontal holes are teardrops. The L/R mark is on the
arm's outboard face (bracket) and on the tube's top face (socket), both vertical walls as printed.

The STLs are exported in the printer's coordinate frame, so rotate them in the slicer.

## Assembly

![The left front corner, bracket on the Y extrusion](docs/img/front_left.png)

1. Heat-set the four M3 inserts into the inboard faces of the bracket arms.
2. Drop two M3 T-nuts into the top slot of each gantry Y extrusion, behind the Z belt clamp at the front. Drop-in
   nuts go in from the face, so the gantry does not have to come apart.
3. Set each bracket on the Y extrusion (key in the slot), slide it forward until it is about 1 mm behind the Z
   belt clamp, and tighten the M3 screws — firm, not hard: M3 in a drop-in T-nut strips long before the joint
   needs it, so roughly 1 N·m. The arm must not touch the front idler or tensioner (2 mm gap by design).
4. Put two M3 T-nuts in the top and front slots of each end of the 1515, push the sockets on, tighten lightly.
5. Bolt the sockets to the arms (M3×10 through the slots) at mid-slot.
6. Clamp the docks onto the bar, roughly 42 mm apart and centred on the gantry.
7. Follow Bondtech's dock calibration: with a tool in the head and the alignment jig
   (`INDX_Dock_calibration_tool.stl` in Bondtech's repo), set the bar height with the socket slots and the dock
   X positions on the bar, then run `CAL_SET_DOCK_Y` and `CALIBRATE_DOCK_X TOOL=n`.

## Bed position and lost Y travel

Front docks cost Y travel. With the defaults (350 printer):

* The front of the bar sits at y = -61 mm in the stock CAD frame, and the head stops 3 mm short of the bracket top
  plate when it docks.
* INDX keeps the printing nozzle at least 26 mm behind the parked tools (`clearance_y`), so the **first printable
  nozzle position is about 65 mm behind the bar front face**.
* The INDX nozzle sits about 5 mm further forward on the carriage than a Stealthburner, which costs about 5 mm at
  the back.
* Net result on a 350: about **290 mm of usable Y** (stock about 343 mm).

Moving the bed does not get the travel back: the head's rear limit is set by the XY joints at the A/B drives. What
moving the bed does fix is where that travel lands. **Shift the bed back about 50 mm** so the printable band sits on
the plate and the parked tools (which hang 2 mm above nozzle height) are not over the bed's front edge.

## Before you print

The CAD checks used the stock Voron 2.4r2 350 assembly. Check these on your printer:

* **Front idler inboard face.** The arm runs 2 mm inboard of the front idler/tensioner (stock geometry: idler inner
  face 26 mm inboard of the Y-extrusion inner face). Aftermarket tensioners (ChaoticLab etc.) may be wider: measure
  and set `idler_inner` in the script.
* **Z belt clamp length.** The top plate starts 1 mm behind it (`idler_rear`).
* **Height range.** ±5 mm of slot travel covers the usual tolerance stack. If your dock height is off by more,
  change `bar_zc`.

Clearances measured in CAD (350, defaults): bracket to Z belt clamp 1.0 mm, to front idler top 1.0 mm, to tensioner
2.0 mm, to belts 2.0 mm, to the XY joints at the docking position 3.2 mm, to the side panels 4 mm. Docks to the top
front frame extrusion at Z max: about 30 mm.

## Firmware and Klipper

**[docs/klipper-setup.md](docs/klipper-setup.md) is the full walkthrough**: flashing the INDX toolhead board over
SSH, stripping the old CAN toolhead out of `printer.cfg`, the INDX config blocks, merging INDX's homing override
with Voron sensorless homing, and a bring-up test order that keeps the head away from the docks until the
coordinates are proven.

> Coming from a CAN toolhead? On Klipper and Kalico the Smart Head runs over **USB** — both mode switches go to
> USB, and the CAN position is for RepRapFirmware. Your printer's own CAN bus is a separate thing; the guide says
> what to keep and what to remove.

> **Do this first, on a different day.** On mainline, `indx_klipper` patches the Klipper source tree, so an old
> checkout will likely fail to apply it. Update Klipper, reflash your existing main board and toolboard to match,
> and print something ordinary to prove the machine still works — all while the old toolhead is still fitted.
> Doing it on conversion day leaves you unable to tell an update problem from a hardware one, with no working
> printer to fall back on. Step 1.2 and appendix A of the guide cover it, including how to tell whether your board
> has Katapult or a DFU bootloader, and why `0x08008000` matters.

The config files themselves are in **[config/](config/)**: `indx-toolhead.cfg` replaces your CAN toolboard include,
`indx-macros.cfg` replaces `PRINT_START`/`PRINT_END`.

Specific to front docks:

* `dock_dir: -1` (docks are at the front, toward Y min).
* `clearance_y` = highest `tN_dock_y` + 26 mm.
* Use a single `[homing_override]`: home Y first, then X at `clearance_y`, pick T0, then home Z with T0 (the INDX
  load cell replaces Voron Tap / the Z endstop). Keep your sensorless-homing current changes inside it.
* Set `[stepper_y] position_min` to a few mm beyond your deepest `dock_y` (it is negative with front docks, and
  Klipper defaults it to 0, so the head cannot otherwise reach them), and the slicer's bed shape to the printable
  band.

## Files

| Path | What |
|---|---|
| `scripts/indx_front_dock_brackets.py` | Fusion 360 script that builds everything. All dimensions are parameters at the top. |
| `scripts/render_docs_images.py` | Fusion 360 script that re-renders the images in `docs/img` |
| `stl/` | Printable parts |
| `cad/indx_front_dock_brackets.step` | Brackets, sockets, reference bar and docks, in the Voron CAD frame |
| `config/` | Ready-to-use Klipper config: `indx-toolhead.cfg` (replaces the CAN toolboard include) and `indx-macros.cfg` (`PRINT_START`/`PRINT_END`) |
| `docs/klipper-setup.md` | Flashing the INDX board, Klipper config, bring-up and testing |
| `docs/geometry.md` | Where every dimension comes from, and the shape parameters |
| `docs/img/` | Renders |

### Regenerating the parts

Open the Voron 2.4r2 assembly in Fusion 360 (direct design is fine), place Bondtech's
`INDX_simplified_1.19.step` on the X carriage in a component named `INDX Front Dock`, then run the script
(Utilities > Scripts and Add-Ins, or Fusion's MCP server). It rebuilds the component `Front dock brackets` and
exports the STLs and STEP next to the script.

## Credits and license

* Bondtech AB for INDX and the 1515 tool dock (<https://github.com/BondtechAB/INDX>, GPL-3.0). The dock geometry in
  the STEP file is Bondtech's.
* Voron Design for the Voron 2.4 (<https://github.com/VoronDesign/Voron-2>, GPL-3.0).

This project is licensed under **GPL-3.0-or-later**; see `LICENSE`.
