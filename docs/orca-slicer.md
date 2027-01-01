# OrcaSlicer setup for INDX

What the slicer has to do differently once a Voron is running a Bondtech INDX toolchanger, and —
just as important — what it must **stop** doing, because INDX does it in firmware.

Written against OrcaSlicer on a Voron 2.4 350 with mainline Klipper v0.14 and the macros from
[BondtechAB/INDX](https://github.com/BondtechAB/INDX). The single-tool half has been run on a real
machine; the multi-tool half is marked where it has not.

---

## The one rule behind most of this

**Nothing may heat a nozzle before `PRINT_START` has finished homing, levelling and meshing.**

Every probe point is the nozzle physically touching the bed. A hot nozzle carries softened filament,
which reads high and marks the plate — and on a toolchanger the tool may not even be on the head yet
when the slicer would like to preheat it.

So the slicer's usual habit of heating first and asking later has to be switched off.

---

## 1. Machine start G-code

```gcode
M104 S0 ; stops Orca emitting its own nozzle heat before PRINT_START
M140 S0 ; same for the bed
PRINT_START EXTRUDER=[nozzle_temperature_initial_layer] BED=[bed_temperature_initial_layer_single] SOAK=5 TOOL=0
```

The two `S0` lines are load-bearing. Orca inserts its own `M104`/`M109` **before** your start G-code
unless the start G-code already sets a temperature, so without them the nozzle reaches print
temperature during homing, QGL and every mesh touch.

Known community workaround rather than documented behaviour — see
[OrcaSlicer issue #61](https://github.com/SoftFever/OrcaSlicer/issues/61) and the
[AFC slicer setup](https://www.afcproject.dev/installation/slicer-setup.html). **Verify it in the
output** (section 6); do not assume it worked.

`PRINT_START` parameters, as shipped in [`config/indx-macros.cfg`](../config/indx-macros.cfg):

| Param | Meaning |
|---|---|
| `BED` | Bed temperature |
| `EXTRUDER` | Nozzle temperature, applied **after** the mesh |
| `CHAMBER` | Calls `M141`. **Leave it out unless you actually have a chamber heater macro** — otherwise it is an unknown-command error |
| `SOAK` | Minutes to dwell at bed temperature before levelling |
| `TOOL` | Which tool to pick up. Ignored while `docks_calibrated` is `False` |

## 2. Machine end G-code

```gcode
PRINT_END
```

`PRINT_END` retracts, kills the heaters, lifts, docks the tool and parks the head. Do not add your
own `M104 S0` / `M140 S0` / `G28 X Y` afterwards — in particular **never park at `Y0`**, which is
inside the dock row on a front-dock machine.

## 3. Chamber temperature

Leave chamber control **off** in the printer profile and set no chamber temperature in the filament
profile. Orca emits `M141`/`M191` on its own if either is enabled, and a machine without a chamber
heater macro will fail the print at the first line.

---

## 4. Single-tool mode (before dock calibration)

While `docks_calibrated: False`, INDX refuses every move that drives into a dock. That is what makes
printing safe before the dock coordinates are measured, and it needs no slicer changes beyond the
above: keep one extruder in the profile and let `PRINT_START` use whatever tool is already on the
head.

Claim the tool by hand first so INDX knows what it is holding:

```gcode
MANUAL_TOOL_SEAT TOOL=0
```

---

## 5. Multi-tool mode (after dock calibration)

> Not yet run on a machine. Treat as a checklist to verify, not as tested settings.

**Tool selection needs no custom G-code.** `indx.cfg` defines plain `T0`–`T3` macros that call
`CHANGE_TOOL TOOL=n`, so the `T<n>` commands Orca already emits work as they are. Leave any
"change tool G-code" box empty.

**Set every extruder offset to zero.** INDX applies per-tool XY and Z offsets itself with
`SET_GCODE_OFFSET`, from values stored in `save_variables` by its own calibration macros. An offset
entered in the slicer as well would be applied twice.

**You probably do not want a prime tower — but you do need somewhere to purge.** A tower exists to
flush material transitions through a shared hotend, and INDX tools never share a nozzle, so there is
nothing to flush. Nor do INDX tools ooze while parked the way other toolchangers' do: the induction
coil is in the *head*, not the tool, and `indx-tc-macros.cfg` cuts the heat before every dock
approach —

```gcode
# SAFETY: heater off before any dock approach. M400 first: it waits
# for the print moves still queued (and the hop), so the heat is not
# cut while the nozzle is still extruding.
M400
M104 S0
```

— so a docked tool is passively cooling, not idling hot.

What remains is that **each tool is reheated from cold at pickup** ("INDX heats each tool at pickup"),
so its first extrusion follows a melt from solid: the meniscus has retracted and pressure has to be
re-established. That first unreliable extrusion has to go somewhere other than the part.

A **purge bucket and brush** is the better answer than a tower — less waste, and nothing added to the
print. The catch is that Bondtech ship no purge or wipe macro at all (`grep` for one; there is
nothing), so you have to write it and call it after pickup. A prime tower is the fallback if you have
no bucket.

If you do add a bucket, check its position against the dock row: on a front-dock machine anything at
`Y < clearance_y` is inside the docks.

**Do not pick the tool up twice.** `PRINT_START` ends with `T{TOOL}`. If Orca also emits its own
`T<n>` immediately afterwards, delete the `T{TOOL}` from `PRINT_START` and let the slicer own it.
Two pickups in a row is at best a wasted dock trip.

**Check the printable area.** Front docks occupy the front of the gantry, so usable Y starts at
`clearance_y`, not 0. Reduce the bed shape in the printer profile to match, or the slicer will
happily place a part where the head cannot reach.

---

## 6. Verify the output, do not trust the settings

Slice anything and check the file itself. On the printer:

```bash
F=$(ls -t ~/printer_data/gcodes/*.gcode | head -1)

grep -nE "^(M109|M104|M190|M140|M141|M191)" "$F" | head    # expect ONLY the M104 S0/M140 S0 guard
grep -nE "PRINT_START|PRINT_END" "$F"                      # expect one of each, correct params
grep -m3 -nE ";TYPE:(Skirt|Brim)" "$F"                     # something must purge before the model
```

**An `M109` anywhere before `PRINT_START` means the guard failed.** Fix it before printing — that is
a hot nozzle dragged across the plate for 49 probe points.

A verified-good first line set, from a real sliced file:

```gcode
M104 S0;
M140 S0;
PRINT_START BED=110 EXTRUDER=255 CHAMBER=0 SOAK=1 TOOL=0
```

---

## 7. What is *not* a slicer setting

Carried over from the old toolhead, these live on the printer and will be wrong until retuned — but
they are printer-side, so changing slicer profiles will not help:

* **Pressure advance.** The INDX extruder is not the one the old value was tuned on. Expect corner
  bulge until it is retuned. If your slicer emits `SET_PRESSURE_ADVANCE`, it is overriding the
  printer anyway, so retune and update the filament profile.
* **Input shaper.** Tuned for the old toolhead's mass and geometry. Expect ringing. Retuning needs
  the accelerometer's `axes_map` set correctly first.
* **Sensorless homing sensitivity.** Survived the swap unchanged on the test machine, but it is mass
  dependent — recheck if homing becomes unreliable.
