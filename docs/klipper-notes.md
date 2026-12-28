# Klipper notes for front-mounted INDX docks on a Voron 2.4

These notes add to Bondtech's guide (<https://github.com/BondtechAB/INDX>); they don't replace it.

## Firmware

* Kalico has INDX support built in (recommended). On mainline Klipper install
  <https://github.com/BondtechAB/indx_klipper> (`install.sh`).
* The Link Board talks to Klipper/Kalico over **USB only** (both mode switches set to USB). CAN mode on the Link
  Board is for RepRapFirmware. If your printer used a CAN toolhead before, the CAN toolhead board goes away; the XT30
  2+2 cable to the Smart Head carries 24 V, GND and the head's own CAN pair to the Link Board.
* Raspberry Pi 3: add `dtoverlay=dwc2` if Bondtech's guide asks for it on your setup.

## Config sections you need

`[mcu indxmcu]` (serial `/dev/serial/by-id/usb-Bondtech_INDX...`), `[indx]`, `[load_cell_probe]`,
`[save_variables]`, `[respond]`, plus Bondtech's `indx.cfg`, `indx-tc-macros.cfg`, `indx-cal.cfg` and `homing.cfg`.

## Front-dock values in indx.cfg

```
dock_dir: -1            # docks toward Y min
tN_x / tN_dock_y        # from CALIBRATE_DOCK_X TOOL=n and CAL_SET_DOCK_Y
clearance_y             # highest tN_dock_y + 26
```

## Homing

Use one `[homing_override]`:

1. Home Y (sensorless: drop TMC current, home, restore).
2. Move Y to `clearance_y`, home X (sensorless).
3. Pick T0.
4. Home Z with T0 on the load cell. Remove Voron Tap and any `[probe]`/Z endstop sections.

Run `QUAD_GANTRY_LEVEL` after Z homing as before.

## PRINT_START

Don't send `M104`/`M109` before the first tool is picked: INDX heats the tool in the head (induction). Let the
slicer's tool-change G-code (`T0`..`T3`) handle temperatures.

## Bed and slicer

Shift the bed back about 50 mm (see README), set Y `position_min`/`position_max` to what the head can actually reach,
and set the slicer bed shape to the printable band (nozzle Y from `clearance_y` to the rear limit).
