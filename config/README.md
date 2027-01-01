# Klipper config files

Ready-to-use config for a Voron 2.4 converted to a Bondtech INDX Smart Head with the docks on a
front crossbar. Copy them into `~/printer_data/config/` and include them.

| File | Replaces | What it is |
|---|---|---|
| `indx-toolhead.cfg` | your CAN toolboard include (`btt-eeb-can.cfg`, `ebb-can.cfg`, …) | All the Smart Head hardware: MCU, induction heater, extruder, part cooling, LEDs, accelerometer, encoder, load-cell probe, plus the sections the INDX macros need |
| `indx-macros.cfg` | your `PRINT_START` / `PRINT_END` | A print start that homes and levels **cold** and only picks up a tool at the end, and parking macros that respect `clearance_y` |

These are templates, not a drop-in config: read
[docs/klipper-setup.md](../docs/klipper-setup.md) first, and diff them against what you run today
rather than overwriting it.

## Using them

```bash
cd ~/printer_data/config
cp printer.cfg printer.cfg.pre-indx          # and anything else you are about to change
# copy indx-toolhead.cfg and indx-macros.cfg in from this repo
```

Then in whichever file does your includes, swap the toolboard line:

```ini
#[include btt-eeb-can.cfg]        # old CAN toolhead - gone
[include indx-toolhead.cfg]
[include indx-macros.cfg]

[include indx/indx.cfg]           # Bondtech's macro package, copied from
[include indx/indx-tc-macros.cfg] # https://github.com/BondtechAB/INDX  macros/
[include indx/indx-cal.cfg]
[include indx/homing.cfg]
```

Order matters: `indx-toolhead.cfg` before Bondtech's macro package, and `homing.cfg` last.

## Four things you still have to edit by hand

1. **`[mcu indxmcu] serial:`** in `indx-toolhead.cfg` — yours, from `ls /dev/serial/by-id/`.
2. **`[stepper_y] position_min:`** in your own printer config — it defaults to `0`, and front docks
   are at negative Y. Set it a few mm beyond the deepest `dock_y` you measure.
3. **`[safe_z_home]`** — delete it. It and INDX's `[homing_override]` both hook `G28` without
   erroring (whichever loads second wraps the first), and `safe_z_home` would drag the head to its
   own XY and home Z there, bypassing the tool fetch.
4. **`[load_cell_probe] z_offset:`** in `indx-toolhead.cfg` — the shipped `-0.15` is a placeholder,
   and you must edit this line **by hand** after calibrating. `SAVE_CONFIG` cannot do it for you:
   autosave writes into `printer.cfg`, and Klipper refuses to override an option that an included
   file sets, so it fails with `option 'z_offset' conflicts with included value` and quietly leaves
   the placeholder running. `Z_OFFSET_APPLY_PROBE` still prints the right number — paste it in and
   `FIRMWARE_RESTART`. For a nozzle-contact probe expect something near `0.000`. The load cell's own
   `counts_per_gram` and `reference_tare_counts` autosave normally; only `z_offset` is affected.

## What else goes

* `[probe]` (Voron Tap or any other) — the load cell is the probe now. Keep
  `[stepper_z] endstop_pin: probe:z_virtual_endstop`: it now means the nozzle touching the bed.
* The toolboard's `[mcu]`, `[extruder]`, `[tmc…  extruder]`, `[fan]`, `[heater_fan hotend_fan]`,
  `[adxl345]`, and any `[neopixel]` on a toolboard pin (Stealthburner LEDs die with the toolboard;
  INDX drives its own 16-LED array).
* Your CAN bus: only the **toolhead** `[mcu]` goes. If your main board runs in CAN-bridge mode its
  `[mcu]` keeps its `canbus_uuid` — leave it alone. If a U2C/CANable fed only the toolboard, the
  adapter simply has nothing left to talk to.

## What survives untouched

`[quad_gantry_level]` and `[bed_mesh]` (the load cell probes at the nozzle, offset 0,0 — the same as
Tap, so the points stay as they are), `[skew_correction]`, `[exclude_object]`, chamber and case LEDs,
Nevermore, fans on the main board, KlipperScreen.

`[input_shaper]` survives but its values do not: the moving mass changed, so re-run
`TEST_RESONANCES` / `SHAPER_CALIBRATE` on the built-in LIS2DW, and re-check any AUTO_SPEED-derived
`max_accel`.
