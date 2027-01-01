# Bondtech INDX front docks for the Voron 2.4 (no gantry flip)

Mount the four Bondtech INDX tool docks on a **1515 crossbar across the front of a Voron 2.4 gantry**, so the
tool changer works without flipping the gantry to put the docks at the back.

The crossbar rides on the gantry (it moves in Z with the gantry). Tool changes are pure XY moves at any Z height,
which is what the INDX firmware expects.

![Overview](docs/img/overview.png)

> Status, **hardware**: the brackets are clearance-checked in CAD and printed, but **not yet installed** — no
> machine has run on them. Built for a Voron 2.4r2 350 with stock front idler geometry (ChaoticLab machined
> tensioners on the author's machine). Check the clearances on your own printer before printing (see
> "Before you print").
>
> Status, **printer side**: further along. The author's Voron 2.4 350 has the INDX head fitted, flashed and
> configured, and **printed a single-tool ABS Benchy on 2027-01-01** with the load cell as its Z probe. Steps 1
> to 9 of [docs/klipper-setup.md](docs/klipper-setup.md) are written from that machine. Dock calibration and
> tool changes — which is where these brackets come in — are still ahead.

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
  the dock height with Bondtech's alignment jig. If your bar is shorter than the gantry span, the socket carries a
  solid extension that makes up the difference — see [Bar length](#bar-length).
* **1515 crossbar:** bought extrusion. Bondtech's "INDX Tool Dock 1515" (MakerBeam XL 15×15
  profile, standard 1515 fits) clamp onto it at **50 mm centres** — see [Dock spacing](#dock-spacing).

![The two printed parts](docs/img/parts.png)

## Bar length

The sockets have to sit just inboard of the front idlers, and the gantry's width does the rest, so the span from one
bracket to the other is fixed: **392 mm on a 350** (342 on a 300, 292 on a 250). That is the bar length that needs no
extension.

A shorter bar is fine. Set `bar_len` in `scripts/indx_front_dock_brackets.py` to the length you actually have, and the
socket grows a solid printed extension to bridge the gap — the brackets do not move and do not change. **272 to 392 mm**
works on a 350; below that the extension gets too long to stay stiff and the script refuses to build it.

The extension lands in the right place structurally. Bar plus sockets is one beam supported at the two brackets, so the
bending moment is zero at the supports and highest in the middle — the printed material sits at the ends, where the
load is lowest, and the aluminium carries the middle. At 46 mm of extension (a 300 mm bar) the worst-case docking push
works out to about 0.4 MPa in the printed section and under 0.02 mm of deflection.

| Your bar | Extension per side | Bar inside each socket | Socket length |
|---|---|---|---|
| 392 mm | 0 mm | 30 mm | 35 mm |
| 340 mm | 26 mm | 30 mm | 61 mm |
| **300 mm (this build)** | **46 mm** | **30 mm** | **81 mm** |
| 272 mm | 60 mm (limit) | 30 mm | 95 mm |

The extension occupies the bar's own line, 4 mm proud of it on each side, between the idlers. That space was checked
against the whole gantry in CAD and nothing is in it — the nearest thing is the inner belt run, 23 mm outboard.

What it does cost is room at the ends of the bar. On a 350 with a 300 mm bar the sockets reach inboard to about
**X 55 and X 295**, so the head's part-cooling ducts, which stick out 37 mm each side of the nozzle, run out of room
before the nozzle does. At dock depth the safe band for the nozzle is **X 92 to 258**; the docks at 100/150/200/250
sit 8 mm inside each end of it. That is only a constraint while the head is in front of `clearance_y`, which is to
say during a tool change — see [docs/geometry.md](docs/geometry.md#what-the-head-can-reach-without-hitting-anything)
for the measured envelope, and keep the dock row centred on the bed, which is what maximises the margin.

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
| 1 each | Bracket L, Bracket R (printed) | `stl/indx_front_dock_bracket_l.stl`, `_r.stl` |
| 1 each | Socket L, Socket R (printed) | `stl/indx_front_dock_socket_l.stl`, `_r.stl` |
| 1 | 1515 extrusion, **272–392 mm** | Measure it and set `bar_len`. This build uses 300 mm. See [Bar length](#bar-length). |
| 4 | Bondtech INDX Tool Dock 1515 | Bondtech part ACC01STS41816 |
| 4 | M3×16 BHCS + 2020 M3 drop-in T-nut | top plates into the Y-extrusion top slot (2 per side) |
| 4 | M3×10 SHCS + M3 washer | socket to bracket arm (2 per side, through the slots) |
| 4 | M3 heat-set insert, Voron standard (M3×5×4) | in the bracket arms |
| 8 | M3×10 + M3 square nut (DIN 562, 5.5×5.5×1.8) | socket clamps the bar: 2 on the top face, 2 on the front, per side |

The docks come with their own hardware from Bondtech: one **M3×10** screw and one **M3 square nut** each, which is
exactly what the sockets want too, so buy the same thing for them rather than hunting for 1515 T-nuts. Bondtech's Tool
Dock Activator needs another M3×10 and nut, and there are no spares in the box. Four docks therefore need 13 sets in
all, of which 4 arrive with the docks: **buy 9 more M3×10 and 9 M3 square nuts.**

> **Square nuts are end-feed.** A 5.5 mm square nut cannot turn inside a 15×15 channel and will not drop in through the
> slot, so every nut the sockets need has to be slid in from the end of the bar *before* the sockets go on. Once a
> socket is fitted you cannot add one. These will not work on the 2020 gantry extrusion either — its slot opening is
> 6.2 mm and the nut falls straight through, so the brackets keep their M3 drop-in T-nuts.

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
| Socket L/R | flange face (the face that touches the bracket arm) down on the bed — **use a brim**: with an extension fitted this is a 81 mm column on a 43 × 23 footprint |
| Spacing comb (tool) | top face down, teeth pointing up — then nothing overhangs and the faces that set the pitch print as vertical walls |

Each shape is built for its orientation: every overhang is 45 degrees or steeper, the rounded corners lie in
planes that print as vertical walls, and the horizontal holes are teardrops. The L/R mark is on the arm's outboard
face (bracket) and on the tube's top face (socket), and the comb's pitch is marked on its spine — all vertical
walls as printed.

The STLs are exported in the printer's coordinate frame, so rotate them in the slicer.

## Assembly

![The left front corner, bracket on the Y extrusion](docs/img/front_left.png)

1. Heat-set the four M3 inserts into the inboard faces of the bracket arms.
2. Drop two M3 T-nuts into the top slot of each gantry Y extrusion, behind the Z belt clamp at the front. Drop-in
   nuts go in from the face, so the gantry does not have to come apart.
3. Set each bracket on the Y extrusion (key in the slot), slide it forward until it is about 1 mm behind the Z
   belt clamp, and tighten the M3 screws — firm, not hard: M3 in a drop-in T-nut strips long before the joint
   needs it, so roughly 1 N·m. The arm must not touch the front idler or tensioner (2 mm gap by design).
4. Slide **eight** M3 square nuts into the 1515 before anything else goes on it — four per end, two in the top slot
   and two in the front slot. They only go in from the ends, and the sockets block them afterwards. Push a socket onto
   each end until the bar bottoms out inside it, and nip the four M3×10 up lightly.
5. Bolt the sockets to the arms (M3×10 through the slots) at mid-slot.
6. Clamp the docks onto the bar at 50 mm centres with the spacing comb (below), centred on the gantry — centred is
   not cosmetic, it is what leaves the head 8 mm of room at each end of the row (see [Bar length](#bar-length)).
7. Follow Bondtech's dock calibration: with a tool in the head and the alignment jig
   (`INDX_Dock_calibration_tool.stl` in Bondtech's repo), set the bar height with the socket slots and the dock
   X positions on the bar, then run `CAL_SET_DOCK_Y` and `CALIBRATE_DOCK_X TOOL=n`.

## Dock spacing

The docks go on the bar at **50 mm centres**. That number comes from the toolhead, not from the dock. A tool change
is an XY move at a safe Y followed by a straight push into one dock, so the case that sets the pitch is the head
standing at a dock with tools parked either side of it — those parked tools sit in the same Y and Z band as the
head, and the pitch has to clear whatever is widest on it.

Measured on Bondtech's own CAD (`INDX_simplified_1.19.step`, head placed on the Voron X carriage):

| Fitted to the head | Reaches out from the tool axis | Zero-clearance pitch |
|---|---|---|
| Head body and covers, no part cooling | 25.00 mm | **35.00 mm** |
| CPAP ducts | 31.22 mm | **40.97 mm** |
| Radial part cooling (dual 4010) | 37.17 mm | **46.92 mm** |

A parked tool is 10.00 mm wide each side of its own centre at the front flange and 8.00 mm behind that, so the
pitch is simply the two half widths added together. Those are *floors*: metal touching metal, no clearance at all.
Bondtech's simplified assembly happens to draw its two docks exactly 35.00 mm apart, which is the bare head's
floor — read that as the tightest packing that can exist, not as a recommendation.

**50 mm** is the default here, with the Radial Part Cooling fitted. It leaves about 3 mm of air to the tool parked
on each side, and it costs nothing: four docks at 50 mm span 177 mm, which fits inside the 240 mm of bar left free
between the sockets on a 300 mm bar (and inside any longer bar), and on a 350 the dock centres land near
X = 100 / 150 / 200 / 250. With CPAP ducts 45 mm is enough; with no part cooling at all, 40 mm.

> **The pitch does not have to be accurate.** INDX measures each dock's real X itself with
> `CALIBRATE_DOCK_X TOOL=n` and stores it, so the spacing only has to land every dock inside the clearance
> envelope above. Half a millimetre out is nothing.

### The spacing comb

![The dock spacing comb](docs/img/spacing_comb.png)

`stl/indx_dock_spacing_comb.stl` is a printed gauge that sets the pitch without a tape measure. Its three teeth are
exactly as wide as the air between two docks (pitch − dock width = 50 − 26.9 = **23.1 mm**), and it drops over the
1515 from above, so it works with the bar already bolted to the printer:

1. Mark the middle of the bar (**150 mm** from either end on a 300 mm bar — half whatever `bar_len` you set).
2. Slide all four docks onto the bar, loose, and drop the comb on between them.
3. Line the slot in the middle tooth up with your centre mark — look down through it at the bar.
4. Push each pair of docks up against the teeth and tighten them.
5. Lift the comb off and run Bondtech's dock calibration.

The one number to check against your own parts is the **dock's width along the bar**: Bondtech's CAD says 26.9 mm.
Measure yours with calipers, and if it differs, set `dock_w` in `scripts/indx_dock_spacing_comb.py` and re-run it —
the teeth resize and the pitch stays at 50. The same script takes `pitch`, `docks` and `cooling`, and it refuses to
build a comb whose pitch is below the floor for the part cooling you tell it you have.

The comb is also the gap gauge afterwards: if it still drops in freely between every pair, nothing moved while you
were tightening.

## Bed position and lost Y travel

Front docks cost Y travel. With the defaults (350 printer):

* The front of the bar sits at y = -61 mm in the stock CAD frame, and at the docking position the gantry's XY
  joints clear the bracket top plates by 3.2 mm.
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
* **Bar length.** Measure the 1515 you actually have and put it in `bar_len`. The socket is built around it, so this
  is the one parameter you must set before printing — a 1 mm error just costs engagement, but a bar longer than
  `bar_len` will not fit between the sockets.

Clearances measured in CAD (350, defaults). Brackets against the gantry, which does not move relative to them:
to the Z belt clamp 1.0 mm, to the front idler top 1.0 mm, to the tensioner 2.0 mm, to the belts 2.0 mm, to the XY
joints at the docking position 3.2 mm, to the side panels 4 mm. Docks to the top front frame extrusion at Z max:
about 30 mm.

The **head**, which does move, was checked separately and by solid intersection rather than bounding boxes: it is
clear of the brackets, sockets, bar and docks everywhere it can travel. Closest approaches are Bondtech's own dock
body at 3.0 mm with a tool fully seated, the bar at 8.4 mm, and a socket end at 8.0 mm. The one case that is not
clear needs the nozzle in the last few millimetres of X travel *and* a Y in front of `clearance_y`, which INDX
never commands — [the full envelope is in docs/geometry.md](docs/geometry.md#what-the-head-can-reach-without-hitting-anything).

## Firmware and Klipper

**[docs/klipper-setup.md](docs/klipper-setup.md) is the full walkthrough**: flashing the INDX toolhead board over
SSH, stripping the old CAN toolhead out of `printer.cfg`, the INDX config blocks, merging INDX's homing override
with Voron sensorless homing, and a bring-up test order that keeps the head away from the docks until the
coordinates are proven.

**[docs/orca-slicer.md](docs/orca-slicer.md) covers the slicer.** Mostly it is about stopping OrcaSlicer
heating the nozzle before `PRINT_START` has homed, levelled and meshed — every probe point is the nozzle
touching the bed, so a hot nozzle reads high and marks the plate. Also: why tool offsets belong in INDX and
not in the slicer, why a prime tower is the wrong answer here but a purge bucket is not, and how to verify the sliced file rather than
trusting the settings dialog.

> Coming from a CAN toolhead? On Klipper and Kalico the Smart Head runs over **USB** — both mode switches go to
> USB, and the CAN position is for RepRapFirmware. Your printer's own CAN bus is a separate thing; the guide says
> what to keep and what to remove.

> **Do this first, on a different day.** On mainline, `indx_klipper` builds the toolhead firmware by patching a
> copy of your Klipper tree, so a tree it was not written against fails to build. Update Klipper, reflash your
> existing main board and toolboard to match, and print something ordinary to prove the machine still works — all
> while the old toolhead is still fitted. Doing it on conversion day leaves you unable to tell an update problem
> from a hardware one, with no working printer to fall back on. Step 1.2 and appendix A of the guide cover it,
> including how to tell whether your board has Katapult or a DFU bootloader, and why `0x08008000` matters.

> **Then build the INDX firmware before you need it.** It needs no hardware attached, and on a current setup it
> fails twice: Bondtech's patch no longer applies to Klipper **v0.14**, and the firmware is C++20 so the
> `arm-none-eabi-gcc` on Raspberry Pi OS bullseye (8-2019-q3) cannot compile it. Both have fixes that touch
> nothing else on the machine — **[step 3.3c](docs/klipper-setup.md#33c-two-things-that-stop-the-mainline-build-dead)**.

> **Plan it in three phases, and keep the printer printing for two of them.** Almost everything — the Klipper
> update, the firmware build, flashing the INDX board and proving it connects, printing the parts, and bolting the
> crossbar and docks to the gantry — happens with the old toolhead still fitted. Only the swap itself and the
> bring-up tests need the machine down, and that is one sitting of three or four hours. After it you have a
> working **single-tool** printer, and dock calibration can wait for a free evening. The guide's
> [phase plan and risk table](docs/klipper-setup.md#plan-the-conversion-three-phases-one-of-them-with-the-printer-down)
> and its [back-out plan](docs/klipper-setup.md#appendix-b--backing-out) lay out what to keep, and what each
> failure costs you.

The config files themselves are in **[config/](config/)**: `indx-toolhead.cfg` replaces your CAN toolboard include,
`indx-macros.cfg` replaces `PRINT_START`/`PRINT_END` (both are written so they work before the docks are
calibrated, so the printer is usable the moment the load cell homes Z).

Specific to front docks:

* `dock_dir: -1` (docks are at the front, toward Y min).
* `clearance_y` = highest `tN_dock_y` + 26 mm, and never below 4 — that is the line the head travels along, and
  at the far ends of X travel it clears the brackets by 4 mm there and not at all below Y 0.
* Keep every calibrated dock centre inside **nozzle X 92–258** on a 350. The planned row (100/150/200/250) sits
  8 mm inside each end; outboard of that the part-cooling ducts begin to pass over a socket. The whole travel
  envelope is measured in [docs/geometry.md](docs/geometry.md#what-the-head-can-reach-without-hitting-anything).
* Use a single `[homing_override]`: home Y first, then X at `clearance_y`, pick T0, then home Z with T0 (the INDX
  load cell replaces Voron Tap / the Z endstop). Keep your sensorless-homing current changes inside it.
* Set `[stepper_y] position_min` to a few mm beyond your deepest `dock_y` (it is negative with front docks, and
  Klipper defaults it to 0, so the head cannot otherwise reach them), and the slicer's bed shape to the printable
  band.

## Files

| Path | What |
|---|---|
| `scripts/indx_front_dock_brackets.py` | Fusion 360 script that builds everything. All dimensions are parameters at the top. |
| `scripts/indx_dock_spacing_comb.py` | Fusion 360 script that builds the dock spacing comb, and the clearance figures behind the pitch |
| `scripts/render_docs_images.py` | Fusion 360 script that re-renders the images in `docs/img` |
| `stl/` | Printable parts |
| `cad/indx_front_dock_brackets.step` | Brackets, sockets, reference bar and docks, in the Voron CAD frame |
| `cad/indx_dock_spacing_comb.step` | The spacing comb |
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
