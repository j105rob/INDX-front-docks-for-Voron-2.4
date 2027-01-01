# Flashing the INDX board and setting up Klipper

A step-by-step guide for putting a Bondtech INDX Smart Head on an existing Voron 2.4 that runs
Klipper, with the docks on a **front crossbar** (this repo's brackets). Everything here is done over
SSH to the printer's Raspberry Pi and in your `printer.cfg`.

This is a companion to Bondtech's own wiki, not a replacement:
<https://github.com/BondtechAB/INDX>. Where the two disagree, Bondtech is right — tell us and we'll
fix this page. Front-dock specifics (`dock_dir`, `clearance_y`, `position_min`, homing order) are
the part you will not find there.

> **Status:** the bracket geometry in this repo is designed and clearance-checked in CAD, and the
> parts have been printed, but no machine has run on them yet — the crossbar and docks are not
> installed.
>
> **All of steps 1 to 9 have now been done on a real machine** (Voron 2.4 350, mainline Klipper
> v0.14, Raspberry Pi 4) on 2027-01-01, ending in a **successful 37-minute single-tool Benchy in
> ABS**: the old CAN toolhead out, the INDX flashed and talking, the config swapped, sensorless XY
> homing re-verified with the new head, the load cell calibrated, Z homed, QGL levelled, the heater
> and fan thermal models fitted, a hot bed mesh taken and filament loaded. Those sections are
> written as things actually behaved, mistakes included.
>
> The thermal model held through 37 minutes of real extrusion with no divergence, and the part
> cooling model with it — which is the safety net that matters, because a passive tool has no
> thermistor.
>
> **Step 10 onward — dock calibration and tool changes — has not been run**, and every move near a
> dock is still untested. Keep a hand on the emergency stop.
>
> What *has* been checked in CAD, by solid intersection rather than bounding boxes, is that the head
> clears the brackets, sockets, bar and docks everywhere it can travel —
> [the numbers are here](geometry.md#what-the-head-can-reach-without-hitting-anything).
>
> The exception is **step 1.2 and [appendix A](#appendix-a--updating-klipper-and-reflashing-the-boards-you-already-have)**.
> That update-and-reflash procedure was run end to end on a working Voron 2.4 (BTT Octopus V1 main
> board plus a BTT EBB CAN toolboard, Klipper v0.13.0-154 → v0.14.0-20) on 2026-12-29, and is
> written up as it actually behaved rather than as it ought to. That machine then homed all three
> axes and quad-gantry-levelled normally on the reflashed firmware.

---

## "I'm using CANbus" — read this first

Two different CAN buses get confused here, so to be explicit:

**On Klipper and Kalico the INDX Smart Head connects over USB, not CAN.** The INDX MCU PCB and the
Link Board each have a CAN/USB mode switch. **Both go to USB.** The CAN position exists for
RepRapFirmware (Duet) and will not talk to Klipper.

That is not a downgrade. The Link Board is a powered USB bridge with an isolator, reverse-polarity
protection and a 4 A fuse, and it deliberately caps the link at 12 Mbps Full Speed because that is
far more robust in a noisy printer than High Speed. The cable from the Link Board to the head is the
same 4-wire XT30 link either way; only what is carried on the data pair changes.

**Your printer's existing CAN bus is a separate question.** The CAN toolhead board you have now (EBB
SB2209/2240, Nitehawk, etc.) comes off with the old toolhead, and its `[mcu]` section comes out of
`printer.cfg`. What happens to the bus itself depends on how it is wired:

| Your setup | What to do |
|---|---|
| **USB-to-CAN adapter** (U2C, CANable, …) feeding only the toolhead board | The adapter has nothing left to talk to. Leave it powered and wired if you like — an idle `can0` interface is harmless — or pull it. Nothing in `printer.cfg` references it once the toolhead `[mcu]` is gone. |
| **Main board in CAN-bridge mode** (your main `[mcu]` has a `canbus_uuid:` line) | **Leave the main board alone.** Do not reflash it, do not remove its `[mcu]`, do not touch `can0`. Only the toolhead board's `[mcu]` section goes. |
| Other boards on the same bus (toolboard + extra MCU) | Only remove the toolhead board's `[mcu]`. |

To see which you have:

```bash
grep -n -A4 '^\[mcu' ~/printer_data/config/printer.cfg
```

A `[mcu]` with `serial: /dev/serial/by-id/...` is a USB main board; a `[mcu]` with `canbus_uuid:` is
a bridge or a board on the bus. To list what is actually on the bus right now:

```bash
~/klippy-env/bin/python ~/klipper/scripts/canbus_query.py can0
```

Do not put the Smart Head on your existing CAN bus. It is not supported under Klipper, and you would
be giving up the Link Board's isolation.

---

## What you need

* The Smart Head, Link Board, INDX Link Cable (XT30) and the 24 V AWG18 leads from the kit.
* **A USB-C data cable, Pi → Link Board** — not included, and not a charge-only cable. The total USB
  run (Pi→Link Board plus Link Board→head) must stay **under 2 m**.
* A jumper for the **CAN RESET** header on the INDX MCU PCB (for the first flash).
* SSH access to the printer host. On Windows use PuTTY
  (<https://www.chiark.greenend.org.uk/~sgtatham/putty/latest.html> — `putty.org` is not the
  project's site); on macOS/Linux just `ssh pi@<printer-ip>`.
* Kalico, or mainline Klipper. **Kalico is Bondtech's recommendation** and is a lot less work: the
  host module, the MCU firmware and the full `[load_cell_probe]` feature set are built in.

Everything below assumes the stock paths `~/klipper`, `~/klippy-env` and
`~/printer_data/config`. Adjust if yours differ.

---

## Plan the conversion: three phases, one of them with the printer down

Most of this job does not need the old toolhead removed. If you sort the work by *what state the
printer is in while you do it*, the time you cannot print shrinks to one sitting — and everything
risky gets rehearsed while you still have a working machine to fall back on.

| Phase | What happens | Printer | Undo |
|---|---|---|---|
| **0 — printer still prints** | Update Klipper and reflash your boards (step 1.2, [appendix A](#appendix-a--updating-klipper-and-reflashing-the-boards-you-already-have)). Clone the repos. Install the toolchain. Build the INDX firmware. **Flash the INDX board and prove it connects** (step 3.5). Print the dock parts. Fit the crossbar, brackets and docks (and the temporary Y limit below). Shift the bed. Write the new config into files you do not include yet. | Prints normally throughout | Minutes — nothing is committed |
| **1 — printer down** | Old toolhead off, Smart Head on, swap the `[include]` lines, bring-up tests 9.1 → 9.10. Budget **3–4 hours**. | Down | ~2 h to refit the old head ([appendix B](#appendix-b--backing-out)) |
| **2 — printer prints again, one tool** | Dock calibration, first tool change, per-tool offsets, input shaper, `PRINT_START`. Do it across several evenings. | Prints with one hand-seated tool | n/a |

The phase boundary that matters is **9.10**. Once the load cell homes Z and the heater model is
calibrated you have a working single-tool printer again — see
[9.10](#910-stop-here--you-have-a-printer-again). Dock calibration and tool changes are phase 2, not
phase 1, and nothing forces you to do them the same day.

### Fitting the crossbar early — and the Y limit it costs

The crossbar is the one phase 0 job that puts new metal inside the old toolhead's travel, so it is
worth being exact. Measured from the CAD, with the gantry as the reference (these move with the
gantry, so they hold at every Z):

| In front of the nozzle line | What is there | Across which X |
|---|---|---|
| 7 mm | the brackets' top plates, 73–98 mm above the nozzle | only the last few mm of X travel at each end |
| 32 mm | the socket tubes | X below 55 and above 295 |
| 45 mm | the dock bodies | the dock row |
| 46–61 mm | the 1515 bar | the full width |

A stock Stealthburner reaches well over 7 mm in front of its nozzle, so **with the brackets fitted,
Y 0 is no longer safe at the ends of X travel.** Two ways to deal with that:

* **Fit the bar last**, at the start of phase 1. Simplest, costs nothing, but it puts a fiddly
  mechanical job inside the downtime window.
* **Fit it early and limit Y.** With the printer off, push the head by hand to each front corner and
  along the front, and find the Y at which it is comfortably clear of everything above. Then, until
  the swap:

  ```ini
  [stepper_y]
  position_min: 35          # TEMPORARY - the crossbar is fitted and the old head is still on.
                            # Replace with the negative value from step 7 at the swap.
  ```

  35 mm is a safe starting point for a Stealthburner and costs you 35 mm of front Y on prints until
  conversion day — less than the conversion itself will cost. **Verify it by hand before you trust
  it**; it is your toolhead, and this repo has only ever been checked against the INDX head.

> **Do phase 0 properly and phase 1 holds almost no unknowns.** Every INDX failure that costs a
> day — a patch that will not apply, a compiler that is too old, a mode switch on CAN, a charge-only
> USB cable, a dead board — shows up in phase 0, while you can still print. What is genuinely left
> for phase 1 is mechanical fit and the config swap.

### What can go wrong, and what you do about it

| Risk | Where it bites | Reduce it | Back out |
|---|---|---|---|
| INDX board never connects | 9.1, printer already apart | Prove it in **phase 0** (step 3.5) | Refit old head |
| `indxmcu` powered down mid-print | Any print once `[mcu indxmcu]` is in the config — Klipper shuts down when an MCU drops | Put the INDX board on the same switched supply as the printer, or comment the section out between tests | Comment out `[mcu indxmcu]`, `FIRMWARE_RESTART` |
| Klipper refuses to start after the config swap | 9.1 | Swap **one `[include]` line**, not a pile of edits (see `config/README.md`) | Put the old line back, restart — 1 minute |
| Head crashes into a dock | 9.5–9.7, step 10 | Docks **empty** until step 10; `position_min` only a few mm past the deepest dock; hand on the e-stop | Re-home; re-measure that dock |
| Head clips a bracket or socket | Any Y move below `clearance_y` | Keep `clearance_y` ≥ 4 and never jog Y below it except in a dock column — [the envelope is measured here](geometry.md#what-the-head-can-reach-without-hitting-anything) | Re-home |
| Sensorless homing wrong for the new mass | 9.5 | Re-tune `driver_SGTHRS` **before** anything drives near the docks; five homes in a row before you trust it | Old values are in `printer.cfg.pre-indx` |
| Nozzle digs into the plate | 9.7 | Probe over a corner first, `z_offset` conservative, raise it until the first layer is right | `z_offset` is one line |
| Thermal model wrong → prints die | 9.9 | Duct in its final state, nozzle ~1 mm off the plate, `min_power` not `off_below` | Redo `INDX_FAN_CALIBRATE` |
| Can't print for days | — | Phase 0; stop at 9.10 and print single-tool | [Appendix B](#appendix-b--backing-out) |
---

## Step 1 — Back up, and update Klipper first

### 1.1 Back up

```bash
ssh pi@<printer-ip>
cd ~/printer_data/config
cp printer.cfg printer.cfg.pre-indx
grep -n '^\[' printer.cfg > ~/pre-indx-sections.txt
ls /dev/serial/by-id/ > ~/pre-indx-serials.txt

# the whole config, in one file
tar -czf ~/config-pre-indx.tar.gz -C ~/printer_data config
```

Then `scp` that tarball onto your desktop. A backup that only exists on the Pi is not a backup.

Keep `printer.cfg.pre-indx`. You will want to copy sensorless-homing currents, QGL points, stepper
limits and macros out of it, and you want a way back if the conversion stalls halfway.

[Appendix B](#appendix-b--backing-out) lists the other things to write down now — the toolboard's
`canbus_uuid` and your probe `z_offset` in particular, both of which this conversion deletes from
your config, and neither of which you can recover from the running printer afterwards.

Also note your firmware: `cd ~/klipper && git log -1 --oneline && git remote -v`. If the remote is
`KalicoCrew/kalico`, you are on Kalico.

### 1.2 Update Klipper *before* you build anything for INDX

On mainline, `indx_klipper` is not a plugin you drop in. It **patches the Klipper source tree**
(`mcu/patches/klipper-indx.patch`) and symlinks a host module into `klippy/extras/`. That patch is
written against a reasonably current mainline tree, so against a year-old checkout it is likely to
fail on patch context, and the host module expects that era's internals.

> **Update Klipper — and reflash the boards you already have to match — before you build any INDX
> firmware.**

Do it as **its own job, on its own day**, while the old toolhead is still fitted and printing. Do it
on conversion day instead and you will not be able to tell an update problem from a new-hardware
problem, and you will have no working printer to fall back to. Afterwards, print something ordinary
to prove the machine still works, *then* start on the hardware.

Where are you now?

```bash
# the host, as Klipper itself reports it
curl -s http://localhost:7125/printer/info \
  | grep -o '"software_version":"[^"]*"'

# and what is really on the boards (add each extra MCU by name)
curl -s "http://localhost:7125/printer/objects/query?mcu&mcu%20EBBCan" \
  | grep -o '"mcu_version":"[^"]*"'
```

Compare those two, not `git describe` — see
[the version-mismatch note](#host-and-mcu-report-different-klipper-versions) for the one difference
that looks alarming and is not.

Update from Mainsail's **Machine → Update** panel, or over SSH:

```bash
curl -X POST http://localhost:7125/machine/update/klipper
curl -X POST http://localhost:7125/machine/update/moonraker
curl -X POST "http://localhost:7125/machine/update/client?name=mainsail"
```

The printer must be idle — Moonraker refuses to update mid-print. Each call blocks for minutes while
it pulls and reinstalls, and it restarts the service it just updated, so the Moonraker one in
particular may look like it hung or dropped. Leave it alone and check afterwards with
`curl -s http://localhost:7125/machine/update/status`. Symlinked extras in `klippy/extras/`
(`led_effect`, `shaketune`) survive the pull untouched.

A host update leaves your MCUs on their old firmware. Klipper may well carry on regardless — on the
test machine a v0.14 host ran a ready printer against v0.13 boards without complaint — but do not
leave it that way, and do not begin INDX work until the host and **every** MCU report the same
version. [Appendix A](#appendix-a--updating-klipper-and-reflashing-the-boards-you-already-have) is
the reflash procedure, including how to find out which bootloader your board actually has.

On Kalico there is no patch to apply, so this version race mostly disappears. You still want your
MCUs on the same version as your host.

---

## Step 2 — Wiring and the two mode switches

> **Most of this is a phase 0 job.** The two mode switches and the first flash want the head open
> and on a bench, not hanging off a gantry — and none of it needs the old toolhead gone. Do steps
> 2.3, 2.4, step 3 and [step 3.5](#35-prove-the-board-before-the-printer-comes-apart) with the
> printer still working; come back for 2.2, 2.5 and 2.6 on the day.

```
24V PSU ───────────────────────────────┐ 24V + GND (AWG18 leads, horseshoe terminals)
                                       ▼
Raspberry Pi ── USB-C data cable ──► Link Board ── XT30 Link Cable ──► INDX MCU PCB (in the head)
```

1. Power off the printer at the mains and let the PSU bleed down.
2. Remove the old toolhead and its CAN board; the only cable going to the Smart Head is the Link
   Cable.
3. **Set the mode switch on the INDX MCU PCB (inside the Smart Head) to USB.** You need the head
   open to reach it, so do it before you mount everything up.
4. **Set the mode switch on the Link Board to USB.** The two must match.
5. Mount the Link Board where the 100 cm Link Cable can reach the head *at the front of the gantry*
   with the head at both front corners, and where the USB run stays under 2 m. On a 2.4 the gantry
   near the cable-chain exit usually works better than the electronics bay.
6. **Fit the Link Board's 4 A fuse.** It ships *loose in the parts bag*, and its holder — a pair of
   blade clips beside the blue `PWR` LED — is empty out of the box. Nothing downstream of it works
   until it is in, and the board looks alive without it, so this is easy to miss entirely.
7. 24 V + GND from the PSU to the Link Board, then the Link Cable to the head, then USB to the Pi.

Power on. The Link Board's blue `PWR` LED should light, and so should the head's. If the Link Board
lights but the head stays dark, see
[*Nothing on the USB bus at all*](#nothing-on-the-usb-bus-at-all--not-even-a-failed-device).

> **FFC warning:** if you ever separate the two PCBs inside the head, insert the 20-way flat cables
> dead straight — an angled insert shorts pins and powering up afterwards will likely kill the board.
> The latch on the INDX MCU PCB is *unlocked when up*; push it **down** to lock.

---

## Step 3 — Flash the INDX MCU PCB

The board ships without usable firmware, so this has to happen before Klipper can see it. The chip is
a SAME51J19A; the bootloader lives in the first 16 KB and the application is flashed at `0x4000`.

### 3.1 Install the build tools (once)

```bash
sudo apt update
sudo apt install -y build-essential gcc-arm-none-eabi binutils-arm-none-eabi \
                    libnewlib-arm-none-eabi libusb-1.0-0 python3-dev
```

(If you have flashed a Klipper board from this Pi before, these are already there.)

### 3.2 Put the board into the bootloader

**Check whether you need to.** A Smart Head fresh from Bondtech usually ships blank and comes up in
the bootloader on its own. Power on and look:

```bash
lsusb | grep -i 04d8:e483
```

A line naming **"INDX Toolboard Bootloader"** / Bondtech AB means you are already there — go
straight to 3.3. The jumper is only needed to recover a board that is *running* firmware.

To force it: printer **powered off**, fit the **CAN RESET** jumper on the INDX MCU PCB, power up.
The front LEDs blink blue in DFU mode and the same `lsusb` line appears.

Nothing at all? Re-seat the Link Cable, confirm both switches are on USB, and see
[*Nothing on the USB bus at all*](#nothing-on-the-usb-bus-at-all--not-even-a-failed-device) below —
on a new Link Board the commonest cause by far is the unfitted 4 A fuse.

> The running firmware uses the same `04d8:e483` VID:PID as the bootloader. Tell them apart by the
> product string, or by `ls /dev/serial/by-id/` — a `usb-Bondtech_INDX...` entry means the board is
> running firmware, not sitting in the bootloader.

### 3.3a Flash — Kalico (recommended)

Kalico ships the INDX board config and the MCU sources. Nothing to install:

```bash
cd ~/klipper
KCONFIG_CONFIG=board_configs/bondtech_indx_usb.config make
KCONFIG_CONFIG=board_configs/bondtech_indx_usb.config make flash FLASH_DEVICE=04d8:e483
```

No `make menuconfig` — the board config already selects the SAME51, USB communication and the INDX
heater feature.

### 3.3b Flash — mainline Klipper

Mainline has no INDX support; the `indx_klipper` module adds both the host extras and the MCU
firmware. It builds **out of tree**: `install.sh` symlinks your Klipper checkout into
`out/klipper`, and the build patches a copy rather than your Klipper working tree.

```bash
cd ~
git clone https://github.com/BondtechAB/indx_klipper.git
cd indx_klipper
./install.sh /home/pi/klipper          # path to YOUR klipper checkout
make                                   # builds the firmware
make flash FLASH_DEVICE=04d8:e483      # flashes the board in the bootloader
```

> **`make flash` runs `sudo dfu-util`.** If `sudo` wants a password on your host, run that one
> command yourself in a terminal. It is the only step in this entire guide that needs root — the
> build, the host module and every bring-up step below run as your normal user.

`install.sh` does two things, both reversible: it symlinks `host/` to
`~/klipper/klippy/extras/indx` (and adds that path to `.git/info/exclude` so Klipper's own git stays
clean), and it symlinks `out/klipper` back to your Klipper directory.

### 3.3c Two things that stop the mainline build dead

Both of these were hit on a real Pi (Raspberry Pi OS bullseye, Klipper v0.14.0-20) on 2026-12-30,
and neither produces a hint about what is actually wrong. Check them **before** conversion day —
the build needs no hardware attached, so you can prove it while the old toolhead is still printing.

**1. The patch no longer applies to Klipper v0.14.**

`indx_klipper`'s MCU patch is dated 2026-07-09. Klipper commit `8aa2ed308`
*("buildcommands: embed the minimal config in identify data", 2026-09-08, first released in
**v0.14.0**)* rewrote the exact rule the patch's third Makefile hunk edits, so on any current
mainline checkout:

```
checking file Makefile
Hunk #3 FAILED at 88.
1 out of 3 hunks FAILED
```

The other eight files apply cleanly. The patch's intent for that hunk is only to let `.c++` sources
contribute to `compile_time_request`, so merge it by hand: in
`indx_klipper/mcu/patches/klipper-indx.patch`, hunk 3 should produce this rule, which keeps v0.14's
two new `savedefconfig` / `-k $(OUT)defconfig` lines:

```make
ctrs-y = \
    $(filter %.o.ctr,$(patsubst %.c, $(OUT)src/%.o.ctr,$(src-y))) \
    $(filter %.o.ctr,$(patsubst %.c++, $(OUT)src/%.o.ctr,$(src-y)))

$(OUT)compile_time_request.o: $(ctrs-y) ./scripts/buildcommands.py
	@echo "  Building $@"
	$(Q)cat $(ctrs-y) | tr -s '\0' '\n' > $(OUT)compile_time_request.txt
	$(Q)$(PYTHON) lib/kconfiglib/savedefconfig.py --kconfig src/Kconfig --out $(OUT)defconfig
	$(Q)$(PYTHON) ./scripts/buildcommands.py -d $(OUT)klipper.dict -k $(OUT)defconfig -t "$(CC);$(AS);$(LD);$(OBJCOPY);$(OBJDUMP);$(STRIP)" $(OUT)compile_time_request.txt $(OUT)compile_time_request.c
	$(Q)$(CC) $(CFLAGS) -c $(OUT)compile_time_request.c -o $@
```

Nothing in your own Klipper tree is touched either way: the patch is applied to a temporary copy and
the result lands in `indx_klipper/out/klipper-indx/`.

**2. Your `arm-none-eabi-gcc` is probably too old.**

The INDX firmware sources are C++ (`.c++`), built with `-std=c++20`, and
`src/indx/status_led_driver.c++` includes `<numbers>` — a C++20 header that needs **GCC 10 or
newer**. Debian/Raspberry Pi OS **bullseye only ships `gcc-arm-none-eabi` 8-2019-q3**, and there is
no backport. The two failure modes:

```
arm-none-eabi-gcc: error: unrecognized command line option '-std=c++20'
fatal error: numbers: No such file or directory
```

Bookworm's 12.2 is new enough, so an OS upgrade fixes it — but you do not need one, and you
certainly do not want one on conversion day. Install a modern toolchain in your home directory
instead; no `sudo`, nothing system-wide, and your existing main-board firmware keeps building with
the system compiler because you only pass the new one to this build:

```bash
# 32-bit ARM userland (Raspberry Pi OS armhf - check with: dpkg --print-architecture)
cd ~ && mkdir -p opt && cd opt
curl -sSLO https://github.com/xpack-dev-tools/arm-none-eabi-gcc-xpack/releases/download/v14.2.1-1.1/xpack-arm-none-eabi-gcc-14.2.1-1.1-linux-arm.tar.gz
tar xzf xpack-arm-none-eabi-gcc-14.2.1-1.1-linux-arm.tar.gz
rm xpack-arm-none-eabi-gcc-14.2.1-1.1-linux-arm.tar.gz

cd ~/indx_klipper
make CROSS_PREFIX=$HOME/opt/xpack-arm-none-eabi-gcc-14.2.1-1.1/bin/arm-none-eabi-
make flash CROSS_PREFIX=$HOME/opt/xpack-arm-none-eabi-gcc-14.2.1-1.1/bin/arm-none-eabi- \
     FLASH_DEVICE=04d8:e483
```

v14.2.1-1.1 is the newest xPack release that still ships a 32-bit ARM host build; later ones are
`linux-arm64` and `linux-x64` only. A 64-bit *kernel* does not help here — what matters is the
userland, and a `aarch64` binary will not run on an armhf one. On a 64-bit userland take
`linux-arm64`, and on an x86 host `linux-x64`.

> If you switch toolchains after a failed build, delete `out/` first. Mixing GCC 8 and GCC 14 object
> files fails at link time with `bytecode stream ... generated with GCC compiler older than 10.0`,
> which reads like a toolchain bug and is just a stale object.

A good build ends with `Creating bin file out/klipper.bin` and about **61 KB** of binary
(`text 61112  data 260  bss 2304` for v14.2.1 against Klipper v0.14.0-20).

### 3.4 Finish up

1. Power off, **remove the CAN RESET jumper**, power on.
2. Confirm the board enumerates as a serial device:

   ```bash
   ls /dev/serial/by-id/
   ```

   You want something like `usb-Bondtech_INDX_<serial>-if00`. **Copy that whole path** — it goes
   into `printer.cfg` in the next step.

**Re-flashing later** (after a Klipper/Kalico update, or new INDX firmware) does not need the jumper:
point `FLASH_DEVICE` at the serial path and Klipper asks the running board to reboot into its
bootloader.

```bash
cd ~/indx_klipper && make && \
  make flash FLASH_DEVICE=/dev/serial/by-id/usb-Bondtech_INDX_<serial>-if00
```

On mainline, re-run `make` and `make flash` after any significant Klipper update, so the firmware on
the board and the host module stay in step.

### 3.5 Prove the board *before* the printer comes apart

Do this while the old toolhead is still fitted and printing. It costs ten minutes and it moves the
whole "does any of this work?" question out of the phase where you have no printer.

The Smart Head does not need to be mounted. Put it on the bench with the Link Board, give it 24 V
and the USB cable, and add **one section** to `printer.cfg` — nothing else:

```ini
[mcu indxmcu]
serial: /dev/serial/by-id/usb-Bondtech_INDX_<your-serial-here>-if00
```

Restart Klipper. An MCU with no pins referenced is legal and changes nothing about how the printer
behaves, so your old toolhead keeps working. Then:

```bash
curl -s "http://localhost:7125/printer/objects/query?mcu%20indxmcu" \
  | grep -o '"mcu_version":"[^"]*"'
```

A version string back means the firmware is good, both mode switches are on USB, the Link Cable is
seated, the USB cable carries data and the serial path is right. That is five of the six things that
make `indxmcu` fail to connect on bring-up day, cleared while you can still print.

> **Then take the section out again, or keep the board powered.** Klipper shuts the printer down
> when any configured MCU stops responding — so once `[mcu indxmcu]` is in your config, switching
> the INDX board off mid-print kills the print. Either comment the section out until conversion day,
> or wire the Link Board's 24 V to the same supply that the rest of the printer runs from so the two
> can never be powered separately.

While you are here, check the two things that are awkward to discover later:

* **Link Cable reach.** Hold the Link Board where you intend to mount it and check the 100 cm cable
  reaches the head with the gantry at **both front corners** — that is the new worst case, and it is
  not where your old CAN cable had to reach.
* **Belt width.** Bondtech's MGN12H adapter is for **6 mm** belts. A stock Voron 2.4 has them; if
  yours are 9 mm, new belts are a separate job and a much longer one.

---
---

## Step 4 — Host module and macro files

**Kalico:** nothing to install. Skip to the macros.

**Mainline Klipper:** `./install.sh` in step 3.3b already linked the host module. Restart Klipper so
it picks it up:

```bash
sudo systemctl restart klipper
```

Optionally let Moonraker keep the module updated — add to `moonraker.conf`:

```ini
[update_manager indx_klipper]
type: git_repo
path: ~/indx_klipper
origin: https://github.com/BondtechAB/indx_klipper.git
install_script: install.sh
managed_services: klipper
```

**The macros (both firmwares).** The tool-change, calibration and homing macros live in the INDX
repo, not in the plugin:

```bash
cd ~
git clone https://github.com/BondtechAB/INDX.git indx-repo
mkdir -p ~/printer_data/config/indx
cp ~/indx-repo/macros/*.cfg ~/printer_data/config/indx/
ls ~/printer_data/config/indx/
```

You should have four files:

| File | Role |
|---|---|
| `indx.cfg` | Your settings: tool positions, clearances, seat-check thresholds. **The only one you edit.** |
| `indx-tc-macros.cfg` | Tool change logic (`CHANGE_TOOL`, `PARK_TOOL`, `M104`/`M109` guards). Leave alone. |
| `indx-cal.cfg` | Calibration macros (`CAL_*`, `CALIBRATE_DOCK_X`, …). Leave alone. |
| `homing.cfg` | The `[homing_override]`. See step 7 — sensorless machines need a two-line edit. |

---

## Step 5 — Take the old toolhead out of `printer.cfg`

Klipper will not start while the config references hardware that is gone, so do this in the same
sitting. Comment sections out rather than deleting if you prefer a way back.

**Remove** (these all lived on the old toolhead board):

| Section | Note |
|---|---|
| `[mcu EBBCan]` / `[mcu toolhead]` — the one with `canbus_uuid` | See the CAN table above: remove the **toolhead** MCU only. |
| `[extruder]` | Replaced wholesale in step 6. Copy your `pressure_advance` somewhere — it is per filament, set it in the slicer or in the new `[extruder]`. |
| `[tmc2209 extruder]` / `[tmc2240 extruder]` | Replaced by the INDX `[tmc2240 extruder]`. |
| `[heater_fan hotend_fan]` | The Smart Head's heatsink fan is internal and runs on its own. Continuous running at power-on is normal. |
| `[fan]` | Replaced in step 6. |
| `[probe]` / Voron Tap sections | The load cell is the probe now. |
| `[adxl345]` / `[lis2dw]` on the old board | Replaced by the built-in LIS2DW. |
| `[neopixel sb_leds]` (Stealthburner) | Replaced by `[neopixel indx]`. |
| `[filament_switch_sensor]` on the toolhead | INDX exposes its own `[gcode_button endstop]`. |
| `[temperature_sensor]` for the old toolhead MCU | Gone with the board. |
| `[safe_z_home]`, if you have it | **Must go.** It and `[homing_override]` both hook `G28`. They do not error — whichever loads second wraps the first — so the behaviour you get depends on load order. `safe_z_home` also drags the head to its `home_xy_position` and homes Z there, bypassing INDX's tool fetch entirely. |

**Keep, but check:**

* `[stepper_z] endstop_pin: probe:z_virtual_endstop` — still correct. The load cell registers itself
  as the printer's probe, so the virtual endstop now means the nozzle touching the bed.
* `[quad_gantry_level]` — points stay as they are **if you came from Voron Tap** (probe offset 0,0,
  same as the load cell). If you came from an inductive or Klicky probe, remove the probe X/Y offset
  you had baked into the points.
* `[resonance_tester]` — change `accel_chip:` to `lis2dw` (step 6).
* `PRINT_START` / `PRINT_END` / `PAUSE` / `RESUME` — step 9.
* Sensorless homing: your `[tmc2209 stepper_x]` / `stepper_y` `driver_SGTHRS` (or `driver_SGT`)
  values stay for now, but **the head mass has changed, so they will need re-tuning** (step 8).

---

## Step 6 — The INDX config blocks

Add to `printer.cfg`. Paste your own serial path into `[mcu indxmcu]`.

```ini
#####################################################################
#   Bondtech INDX Smart Head
#####################################################################

[mcu indxmcu]
serial: /dev/serial/by-id/usb-Bondtech_INDX_<your-serial-here>-if00

[indx]
mcu: indxmcu
# Induction heater control parameters - leave these alone
pid_kp: 1.0
pid_ti: 0.0
pid_td: 0.0
pid_b: 1.0

[extruder]
sensor_type: indx            # IR sensor in the head, provided by the INDX module
min_temp: 0
max_temp: 300
smooth_time: 0.3             # induction heats fast; the 1 s default lags badly
heater_pin: indx:heater
control: watermark           # on/off, correct for induction - do NOT change to pid
nozzle_diameter: 0.4         # match your passive tool
filament_diameter: 1.75
step_pin: indxmcu:motor_step
dir_pin: indxmcu:motor_dir   # add ! if filament feeds backwards
enable_pin: !indxmcu:motor_enable
microsteps: 32
rotation_distance: 5.7       # pre-calibrated for the DX extruder - do NOT change

[tmc2240 extruder]
cs_pin: indxmcu:motor_cs
spi_software_sclk_pin: indxmcu:motor_sclk
spi_software_mosi_pin: indxmcu:motor_mosi
spi_software_miso_pin: indxmcu:motor_miso
rref: 24000
run_current: 0.6

[fan]
pin: indxmcu:part_cooling
#tachometer_pin: indxmcu:part_cooling_tacho   ; 4-wire fans only - see below

[neopixel indx]
pin: indxmcu:led
chain_count: 16

[gcode_button endstop]
pin: ^indxmcu:endstop
press_gcode: {action_respond_info("press")}
release_gcode: {action_respond_info("release")}

[lis2dw]
i2c_mcu: indxmcu
i2c_bus: sercom3

[angle indx]
sensor_type: as5047d
stepper: extruder
cs_pin: indxmcu:encoder_cs
spi_bus: sercom1

[load_cell_probe]
sensor_type: ads131m02
cs_pin: indxmcu:loadcell_cs
spi_bus: sercom1
data_ready_pin: indxmcu:loadcell_drdy
adc_channel: 0               # KALICO calls this 'channels' - see the warning below
sample_rate: 500
z_offset: -0.15              # per machine - tune it, don't copy it
force_safety_limit: 3200
trigger_force: 150
speed: 2
lift_speed: 15
#retry_speed: 1.0            # KALICO ONLY - delete on mainline Klipper
#pullback_distance: 0.35     # KALICO ONLY - delete on mainline Klipper
#pullback_speed: 0.3         # KALICO ONLY - delete on mainline Klipper
samples: 3
samples_result: median
sample_retract_dist: 0.35
samples_tolerance: 0.05
samples_tolerance_retries: 3
```

> **Four Kalico-only options, not two.** Bondtech's wiki prints this block with
> `channels`, `retry_speed`, `pullback_distance` and `pullback_speed`, and says the two `pullback`
> lines are the only ones mainline Klipper rejects. They are not. Checked against mainline
> v0.14.0-20: `ads131m0x.py` reads **`adc_channel`**, not `channels`, and **`retry_speed` does not
> exist anywhere in mainline Klipper**. An option a section does not read is a hard startup error
> (`Option 'retry_speed' is not valid in section 'load_cell_probe'`), not a warning — so copying
> Bondtech's block verbatim onto mainline leaves the printer refusing to start, twice in a row.
>
> Mainline has had its own `load_cell.py`, `load_cell_probe.py` and `ads131m0x.py` since v0.14, so
> on mainline only `sensor_type: indx` and the `[indx]` section itself come from `indx_klipper`.

```ini
#####################################################################
#   Required by the INDX macros
#####################################################################

[save_variables]
filename: ~/printer_data/config/indx_vars.cfg

[respond]

[force_move]
enable_force_move: True

#####################################################################

[include indx/indx.cfg]
[include indx/indx-tc-macros.cfg]
[include indx/indx-cal.cfg]
[include indx/homing.cfg]
```

Notes on that block:

* **Check for duplicates first.** `[respond]`, `[save_variables]` and `[force_move]` may already be
  in your config — Mainsail's `mainsail.cfg` ships `[respond]`, for instance. Klipper does **not**
  error on a repeated section: it parses with `strict=False`, merges them, and the **last** value of
  a repeated option wins. That is worse than an error — a second `[save_variables]` would silently
  move your state file. Check before you paste:

  ```bash
  grep -rn '^\[respond\]\|^\[save_variables\]\|^\[force_move\]' ~/printer_data/config/
  ```
* **`[force_move] enable_force_move: True` is not in Bondtech's list but `homing.cfg` needs it.**
  `SET_KINEMATIC_POSITION` — used by the safe Z hop and by the provisional Z home before the probe —
  is only registered when `enable_force_move` is true. Without it `G28` dies with
  `Unknown command: SET_KINEMATIC_POSITION`.
* **`[save_variables]` is not optional.** The active tool, latch state, per-tool offsets and the
  tool-change counter live there. Without it every INDX macro errors at runtime, not at startup, so
  the cause is hard to spot.
* **Mainline Klipper:** delete the two `pullback_*` lines — mainline's `[load_cell_probe]` is a
  different implementation and rejects them (also `disable_pullback_move` and
  `drift_safety_limit`). It also clamps `force_safety_limit` to a minimum of 100.
* **`sensor_type: ads131m02` comes from the INDX module, not from Klipper.** Mainline Klipper ships
  `[load_cell_probe]` but not that sensor, so the section will fail to load until `install.sh` has
  run and Klipper has restarted. Flash and install first, config second.
* `counts_per_gram` and `reference_tare_counts` are deliberately absent — calibration writes them
  into the `SAVE_CONFIG` block for you. Don't set them by hand.
* `[resonance_tester]`: set `accel_chip: lis2dw`, not `adxl345`.
* Running a Beacon or Cartographer as well? Add `register_as_probe: false` (and for Beacon,
  `prefixed_probe_commands: true`) to that section, or Klipper will refuse two probes.

**Do not restart Klipper yet if the docks are already mounted and loaded** — finish step 7 first,
because `clearance_y` has to be right before anything homes.

---

## Step 7 — Front-dock values in `indx.cfg`

Edit `~/printer_data/config/indx/indx.cfg`. Everything else in that file can stay at its default for
now.

```ini
variable_tool_count: 4           # however many docks you fitted

variable_dock_dir: -1            # docks at the FRONT = min Y. This is the default and it is
                                 # what this repo's brackets are built for.

variable_clearance_y: 0.0        # PLACEHOLDER - fix after measuring dock_y (see below)

variable_docks_calibrated: False # leave False until every dock is measured

# Placeholders until you measure them in step 9. Keep them out of reach for now.
variable_t0_x:       0.0
variable_t0_dock_y: -26
...
```

Three front-dock points that will bite you otherwise:

**1. `clearance_y` = the highest `tN_dock_y` + 26 mm, at least.** A tool on the head needs 25 mm of
clearance past the most protruding dock, plus 1 mm margin. INDX refuses to home or change tools if
this is wrong and tells you which dock is the problem. Recheck it every time you re-measure a dock.
With front docks the clearance is on the +Y (bed) side.

**2. Your `dock_y` values will be negative, so `[stepper_y] position_min` must let the head get
there.** Klipper defaults Y `position_min` to 0; the docks are in front of that.

```ini
[stepper_y]
position_min: -35               # a few mm beyond your deepest dock_y
```

Set it a few millimetres past the deepest `dock_y` you measure — not more than that, so a runaway
move still stops before the brackets. Y `position_max` is unchanged.

**3. Your printable band shrinks at the front.** The nozzle can never go in front of `clearance_y`
while printing. Set the slicer's bed shape to the band from `clearance_y` to your Y max, and see
[the README](../README.md#bed-position-and-lost-y-travel) for shifting the bed back about 50 mm so
that band lands on the plate.

**4. `tN_x` starts from the dock pitch, not from a measurement.** The docks are 50 mm apart and the row is
centred on the bed, so on a 350 the starting values are 100, 150, 200, 250 (on a 300: 75, 125, 175, 225). Put those
in as a first guess, keep them out of reach until step 9, and let `CALIBRATE_DOCK_X TOOL=n` correct each one. The
pitch itself only has to be inside the head's clearance envelope — see
[the README](../README.md#dock-spacing) for where 50 mm comes from and the comb that sets it.

Also worth setting while you are in the file:

```ini
variable_probe_x: -1            # -1 = auto (bed centre). Set explicitly if your bed centre is
variable_probe_y: -1            # not where G28 Z should touch down.
variable_probe_z_clearance: 10.0
variable_z_hop: 1.0
```

---

## Step 8 — Homing, with sensorless XY

INDX's `homing.cfg` replaces `G28` entirely. Its order exists because a stock `G28` homes X first
and sweeps the head straight through every dock:

1. Lift to `probe_z_clearance` (fakes a Z home if Z is unknown, then un-homes it so the later probe
   is real).
2. Home Y.
3. Move to `clearance_y` **if the head is on the dock side of it**, then home X.
4. Make T0 the tool on the head — park whatever else is there, fetch T0 — because per-tool Z offsets
   are stored relative to T0.
5. Move to the probe XY, `G28 Z` on the load cell, lift back to `probe_z_clearance`.

**Klipper allows exactly one `[homing_override]`.** A Voron 2.4 with sensorless XY has one already.
Rather than rewriting Bondtech's (which calls into a dozen inner macros), make the smallest possible
edit: swap the two bare home commands for your own wrappers. `homing.cfg`'s own header asks for
exactly this — *"Sensorless XY: wrap G28 Y / G28 X with your TMC current change."*

Delete your old `[homing_override]` at the same time, or Klipper will not start.

In `~/printer_data/config/indx/homing.cfg`, inside `[homing_override]`, change:

```ini
    {% if home_y %}
        G28 Y                      # <- becomes _SENSORLESS_HOME_Y
    {% endif %}
...
        G28 X                      # <- becomes _SENSORLESS_HOME_X
```

Those are the only two bare `G28 X` / `G28 Y` lines in the file (the `G28 Z` further down must stay),
so you can do it over SSH:

```bash
cd ~/printer_data/config/indx
cp homing.cfg homing.cfg.bondtech
sed -i 's/^\(\s*\)G28 Y$/\1_SENSORLESS_HOME_Y/; s/^\(\s*\)G28 X$/\1_SENSORLESS_HOME_X/' homing.cfg
grep -n '_SENSORLESS_HOME\|G28 [XYZ]' homing.cfg
```

You should see `_SENSORLESS_HOME_Y`, `_SENSORLESS_HOME_X` and one remaining `G28 Z`.

Then add to `printer.cfg` (numbers from your old `[homing_override]`):

```ini
[gcode_macro _SENSORLESS_HOME_Y]
gcode:
    {% set RUN  = printer.configfile.settings['tmc2209 stepper_y'].run_current|float %}
    {% set HOME = RUN * 0.6 %}          # your existing homing current fraction
    SET_TMC_CURRENT STEPPER=stepper_y CURRENT={HOME}
    G4 P2000                            # let the motors stop ringing or StallGuard pre-triggers
    G28 Y
    G4 P500
    SET_TMC_CURRENT STEPPER=stepper_y CURRENT={RUN}
    G4 P500

[gcode_macro _SENSORLESS_HOME_X]
gcode:
    {% set RUN  = printer.configfile.settings['tmc2209 stepper_x'].run_current|float %}
    {% set HOME = RUN * 0.6 %}
    SET_TMC_CURRENT STEPPER=stepper_x CURRENT={HOME}
    G4 P2000
    G28 X
    G4 P500
    SET_TMC_CURRENT STEPPER=stepper_x CURRENT={RUN}
    G4 P500
```

Use `tmc2240`/`tmc5160` in those lookups if that is what your A/B drivers are. Keep a copy of your
edited `homing.cfg` — re-apply the two lines if you ever re-copy the file from Bondtech's repo.

**You may not need any of this.** Plenty of Voron 2.4s home sensorless at full run current with no
`[homing_override]` at all — check for one in your config before you build the wrappers:

```bash
grep -rn "homing_override\|SET_TMC_CURRENT" ~/printer_data/config/
```

Nothing? Then include `homing.cfg` exactly as Bondtech ships it and skip the edit.

**And if your Y endstop is at Y max**, i.e. at the back, opposite the front docks — the usual Voron
2.4 arrangement (`[stepper_y] homing_positive_dir: true`) — the override already knows: after a Y
home the head is as far from the docks as it can get, so X homes where it stands and never crosses a
dock. Front docks and a rear Y endstop are a good combination.

> **Re-tune StallGuard.** The Smart Head is a different mass from a Stealthburner, so your old
> `driver_SGTHRS` is probably wrong: expect either missed homes or the axis stopping early. Re-tune
> it in step 9 **before** anything drives near the docks.

Finally, `home_check_seat` in `indx.cfg` decides whether the load cell has to confirm a tool is
seated before `G28 Z`. It is `False` by default, and leaving it there is reasonable: the cell is a
good contact detector but a poor scale, and a drifted tare will refuse homings that were fine.
`TOOL_STATUS` shows the live reading on its `SEAT FORCE` line either way.

---

## Step 9 — Bring-up tests, in order

Do these in order. Each one assumes the ones before it passed. **Take the tools out of the docks for
everything up to the dock calibration** — then a bad move costs you nothing.

### 9.1 Klipper starts and `indxmcu` connects

```bash
sudo systemctl restart klipper
```

In Mainsail/Fluidd, `indxmcu` should show as connected. If it times out, see *`indxmcu` not
connecting* below. Then:

```gcode
TOOL_STATUS
```

### 9.2 Extruder direction

No filament, head not near anything:

```gcode
M302 P1          ; Kalico: allow cold extrusion. On mainline, heat first instead.
G91
G1 E10 F300
G90
M302 P0
```

The gear should turn in the feed direction. If not, add `!` to `dir_pin` in `[extruder]` and restart.

Two things to know before you judge this test:

* **That motor is near-silent.** The extruder driver runs StealthChop at every speed (`tpwmthrs`
  sits at maximum), so hearing nothing tells you nothing. Watch the gear, or watch filament move.
* **This move also moves the latch.** The latch and the filament drive are the same motor, so
  every extruder move is also a latch move. Keep the head empty for this test.

### 9.3 Part cooling fan

```gcode
M106 S255
M107
```

Watch the fan, do not trust a reading. **Bondtech's Dual 4010 part cooling fans are 2-wire and
have no tachometer**, so a configured `tachometer_pin` reports `rpm: 0.0` at every speed — which is
indistinguishable from a fan that is not turning at all. Leave `tachometer_pin` commented out
unless you have fitted a 4-wire fan; nothing in Klipper or Bondtech's macros reads fan rpm.

### 9.4 Accelerometer

```gcode
ACCELEROMETER_QUERY
```

You should get a stream of X/Y/Z values. An error means `[lis2dw]`'s `i2c_mcu`/`i2c_bus` is wrong.

### 9.5 Sensorless homing — X and Y only, docks empty

This is the step where the new head mass shows up. **Empty docks, hand on the e-stop.**

```gcode
G28 Y
G28 X
```

Both should stop crisply at the endstop without slamming or stopping short. If not, re-tune
`driver_SGTHRS` (higher = more sensitive on TMC2209) the way you did when you built the printer, one
axis at a time. Repeat each home five times before you trust it.

### 9.6 Load cell calibration

The load cell is the Z probe, so this must happen **before any `G28 Z`**. It homes X and Y itself.

With **no tool on the head**:

```gcode
CALIBRATE_LOAD_CELL
```

Now seat a passive tool on the head **by hand**, with **no filament in its gears**, and:

```gcode
CALIBRATE_LOAD_CELL_APPLY GRAMS=1600
SAVE_CONFIG
```

That writes `counts_per_gram` and `reference_tare_counts` and restarts.

> **Have a dock in your hand before you seat that tool.** `CALIBRATE_LOAD_CELL_APPLY` ends with an
> unlock and tells you to lift the tool off — but that unlock is a plain `full_open_e` move, and
> **it will not release anything unless a dock is held against the tool**. On a machine whose docks
> are not installed yet this strands the tool on the head every time. Hold a dock against it and
> run `MANUAL_TOOL_REMOVE`. See
> [A tool will not come off the head](#a-tool-will-not-come-off-the-head).

> **The "no filament" requirement is not fussiness.** The latch and the filament drive are the same
> motor, so filament loaded into a tool physically tethers it to the head and no latch movement can
> free it. Pull the filament right out of the Smart Head first — not merely clear of the tool. The
> lock move drives `+21` in the feed direction, which will push filament straight back into the
> tool if any is still in the gears.

Expect the calibration to warn `Load cell capacity is more than 25Kg!` and suggest a higher sensor
gain. There is nothing to do: `gain` already defaults to **128**, the maximum the driver offers.
The INDX cell is simply a high-capacity one, and at ~242 counts/gram a 150 g trigger force is still
tens of thousands of counts above the noise.

### 9.7 First Z home

Put T0 on the head **by hand**, then claim it so INDX knows what is up there:

```gcode
MANUAL_TOOL_SEAT TOOL=0
G28
```

Until `docks_calibrated: True`, `G28` will not go fetch T0 from a dock — which is exactly what you
want while the dock coordinates are still placeholders. The nozzle should touch the bed gently at
the probe point and lift to `probe_z_clearance`.

Check the result and tune `z_offset`. Do it **after** `QUAD_GANTRY_LEVEL` and a fresh `G28 Z`, or
you will calibrate against a stale Z.

Bondtech wrap Klipper's command as `Z_OFFSET_APPLY_PROBE`, which bakes the live Z adjustment into
`z_offset` — so the flow is babystepping with paper, not `PROBE_CALIBRATE`:

```gcode
G90
G0 X175 Y175 Z2 F3000          ; bed centre, deliberately high
G0 Z0.5 F300                   ; check the gap really looks like 0.5 mm
G0 Z0.1 F120                   ; paper test height
SET_GCODE_OFFSET Z_ADJUST=-0.05 MOVE=1    ; repeat until the paper just drags
Z_OFFSET_APPLY_PROBE
```

Aim for *slight drag*, not tight. A cold plate expands toward the nozzle as it heats, so a cold
offset that feels perfect runs close when hot; refine it with a first-layer test once the heater
works.

> **`SAVE_CONFIG` will not persist this.** Klipper refuses with `section 'load_cell_probe' option
> 'z_offset' conflicts with included value`, because autosave writes into `printer.cfg` and
> `z_offset` is set in an included file — and the option is required, so it cannot simply be
> deleted. `Z_OFFSET_APPLY_PROBE` still prints the right number: copy it into `z_offset` in
> `indx-toolhead.cfg` by hand, then `FIRMWARE_RESTART`. `counts_per_gram` and
> `reference_tare_counts` autosave normally; only `z_offset` is affected. The old Tap setup had the
> same constraint, with its `z_offset` in `btt-eeb-can.cfg`.

For a nozzle-contact load cell the answer should come out near **zero** — the probe triggers when
the nozzle meets the bed, so there is little offset to have. A real machine calibrated to exactly
`0.000` from the `-0.15` placeholder.

### 9.8 Quad gantry level and mesh

```gcode
QUAD_GANTRY_LEVEL
```

Every probe is now a nozzle touch, so QGL is slower and the nozzle must be **cold and clean** —
softened filament on the tip reads high and marks the plate. Same for `BED_MESH_CALIBRATE`.

The INDX nozzle sits roughly 5 mm further forward on the carriage than a Stealthburner, so check that
your QGL points and mesh limits are still inside the new travel.

> **Re-home Z immediately after QGL.** Levelling moves all four Z motors, so the Z you homed before
> it is stale. That bites unusually hard here: a toolhead swap can leave the gantry several
> millimetres out — one real machine started at a **5.79 mm** probed-point range — and corrections
> that large put Z badly wrong. On that machine the nozzle sat 2 to 3 mm above the bed while Klipper
> reported 0.5 mm, which looks exactly like a broken `z_offset` and sends you chasing the wrong
> thing.

```gcode
QUAD_GANTRY_LEVEL
G28 Z
```

#### Raise the idle timeout before a hot mesh

Mesh at the bed temperature you print at — a 350 mm plate changes shape measurably as it heats, and
a mesh is only valid at the temperature it was taken at. But that means a long heat-and-soak with no
G-code running, and Klipper's default idle behaviour quietly undoes it. `DEFAULT_IDLE_GCODE` in
`klippy/extras/idle_timeout.py` is simply:

```gcode
TURN_OFF_HEATERS
M84
```

With the usual `[idle_timeout] timeout: 1800`, heating a large bed from cold plus a soak can exceed
30 minutes of no G-code, and Klipper turns the bed off believing the machine was abandoned. Polling
the API does **not** count — `/printer/objects/query` reads state without resetting the timer. On a
real machine this fired just as the soak ended, and the mesh then probed a plate cooling from 110 C,
producing a plausible-looking mesh that was quietly wrong. That is worse than an error.

```gcode
SET_IDLE_TIMEOUT TIMEOUT=7200    ; before heating
M140 S110
; ... soak, then G28 / QUAD_GANTRY_LEVEL / G28 Z / BED_MESH_CALIBRATE ...
SET_IDLE_TIMEOUT TIMEOUT=1800    ; restore
```

**Let the nozzle reach equilibrium before probing, not during.** It sits over a hot plate absorbing
radiant heat, and a nozzle that warms *while* the mesh runs adds a drift correlated with probe
order — which on a front-to-back mesh looks exactly like a tilted bed. One machine saw the nozzle go
52 to 61 C across a six-minute mesh. Park it over the hot bed through the soak so it is already
stable when probing starts.

> **Sanity-check a new probe against the old one.** If you still have the pre-conversion
> `printer.cfg`, its `[bed_mesh default]` block is a free control. Comparing the same 49 points
> probed by Voron Tap and by the INDX load cell on one machine gave a mean difference of
> **+0.0023 mm** — which independently confirms `z_offset`, since nothing else ties the load cell's
> absolute plane to a known-good reference.

### 9.9 Heater thermal model

The induction coil is driven on/off; separately the board fits a **thermal model** used purely as a
safety net (runaway, a tool pulled mid-heat). It has to be calibrated once per tool type and cooling
setup. A tool must be on the head — by hand via `MANUAL_TOOL_SEAT TOOL=0` is fine at this stage.

`INDX_CALIBRATE` tunes the coil driver from cold, heats the tool to 200 C, holds 10 s and measures
15 s of cooldown. On a real machine it went from 27 C to 200 C in **under ten seconds** and fitted
`max_power` to 47.18 +/- 0.40 W. The first run is also the first time the coil has ever been driven:
watch it, and keep the power switch in reach. Induction heats the *tool*, so the PCB and the plastics
around it should stay cool — if they do not, kill power and check the wiring.

**Calibrate with an empty tool.** `INDX_CALIBRATE` fits the bare tool's heat capacity;
`INDX_LOAD_FILAMENT` then adds the filament's contribution from its own `density` and `hc` presets,
and refuses to run at all until the thermal model is valid. Calibrating with filament loaded would
bake that mass into the baseline and double-count it on every later load.

```gcode
INDX_CALIBRATE          ; with part cooling OFF
SAVE_CONFIG             ; thermal model - this restart clears homing
```

#### Park the nozzle near the plate before INDX_FAN_CALIBRATE

**This is not optional, and it is not only a CPAP concern.** The fan fit computes, per speed,

```
fan_power = (heater energy in) - (natural loss to ambient) - (heat capacity x temp change)
```

and discards any breakpoint where `fan_power` is not positive. It needs at least three.

In open air the fan removes almost nothing measurable from the heated mass, so every point is
discarded and you get `INDX fan model fit failed: not enough usable fan breakpoints (0)`. Measured on
a real machine at 200 C: natural loss `175 / 27.01 = 6.5 W` against a heater supplying about
`0.13 x 47.18 = 6.1 W` — negative at every speed. Close to a surface, the air is forced to turn and
scrub around the nozzle instead of blowing past into free space, which is both a far stronger
cooling regime and the one that actually applies while printing.

The same machine failed twice at **Z 50** and succeeded at **Z 1** with *identical* dwell settings,
so it is the proximity that matters, not the hold time. Home first, then:

```gcode
G28
G90
G0 X175 Y175 Z10 F3000
G0 Z1 F300
INDX_FAN_CALIBRATE BREAKS=6 HOLD_TIME=20 SETTLE_TIME=20
SAVE_CONFIG
```

Bondtech say 0.2 mm. Z 1 worked and is kinder to a PEI sheet — the nozzle sits there around three
minutes at 200 C, and PEI's glass transition is about 217 C. Go lower only if Z 1 gives no signal,
and then over something sacrificial.

> **Re-home between the two calibrations.** Each `SAVE_CONFIG` restarts Klipper and clears the homed
> state, so a positioning move after it fails with `Must home axis first` and the head silently stays
> where it was. Equally, let the nozzle cool below ~50 C before re-homing: `G28 Z` probes by touching
> the bed, and a hot nozzle will mark the plate.

**CPAP or other high-flow cooling:** use `min_power:` in `[fan]`, never `off_below:` — the fit is
most sensitive at low fan speeds, and `off_below` zeroes exactly the range that matters. Calibrate
with the hose and duct in their final configuration:

```gcode
INDX_FAN_CALIBRATE BREAKS=50 MIN_SPEED=0.01 HOLD_TIME=20
```

Watch the fan through the sweep: it must visibly change speed at every step. That is worth checking
with your eyes before blaming anything else — but note that a fan which *is* stepping correctly can
still produce a flat heater response in open air, which looks identical. Position the nozzle first,
then suspect the fan.

> Never raise `max_model_error` to stop shutdowns. A passive tool has no thermistor, so model
> divergence is the main thing between a misbehaving coil and a fire. A print that dies a minute
> after part cooling kicks in means the fan calibration is wrong — fix that.

### 9.9b Load filament into the tool

`INDX_LOAD_FILAMENT` is the one you want during bring-up — **not** Bondtech's `LOAD_FILAMENT
TOOL=n TYPE=ABS`, which begins with `CHANGE_TOOL` and is therefore refused while
`docks_calibrated` is `False`. Come back to `LOAD_FILAMENT` after step 10.

> **Home first, then lift.** `INDX_LOAD_FILAMENT` extrudes a long way — on a real machine it took
> **53.4 mm to load and another 75.9 mm to prime**, about 130 mm in total. Run it with the head
> where the mesh or a probe left it and all of that lands on your plate. This is a mistake made on
> the test machine; do not repeat it.
>
> ```gcode
> G28
> G90
> G0 X175 Y175 Z20 F3000     ; anywhere clear, well above the bed
> ```

Then set a temperature, feed the filament in by hand until the drive grips it, and load:

```gcode
M104 S255                  ; your material's temperature
; wait for temperature, then feed filament until the drive bites
INDX_LOAD_FILAMENT
SAVE_CONFIG                ; optional - persists the measured filament parameters
```

**It has no filament sensor.** It extrudes up to 120 mm at 10 mm/s while watching the nozzle's
*energy balance*, and detects the filament arriving by the heat it absorbs. That is why it demands a
valid thermal model — the model is the sensor. It follows that the filament must already be engaged
in the drive gear: it cannot reach further back than `MAX_LENGTH`.

It reports what it measured:

```
INDX filament loaded after 53.4 mm; primed 75.9 mm.
filament_density: 1.0000 g/cm^3
filament_heat_capacity: 2.2941 J/g/K
```

**The density of exactly 1.0000 is not a measurement.** The method only sees energy per millimetre,
which is `density x heat_capacity x area x ΔT`, so it pins density at 1.0 and rolls everything into
the heat capacity figure. Judge the *product*, not either number alone.

Worth knowing how far the three available figures diverge for one black ABS:

| Source | density | heat capacity | product |
|---|---|---|---|
| Measured by `INDX_LOAD_FILAMENT` | 1.0000 | 2.2941 | **2.294** |
| Module default, if you never measure | 1.20 | 1.80 | 2.160 |
| Bondtech's `ABS` preset in `LOAD_FILAMENT` | 1.04 | 1.40 | 1.456 |

The default is within 6% of measured, so skipping this step is not dangerous. The `ABS` preset is
considerably lower — plausibly because a filament's effective heat capacity *averaged from room
temperature to 255 C* is higher than its room-temperature value. `LOAD_FILAMENT ... MEASURE=1`
measures instead of using the preset, which is the better option once docks are calibrated.

### 9.10 Stop here — you have a printer again

This is the end of the downtime, and it is worth stopping to notice. With the load cell homing Z and
QGL and the mesh working and the heater model calibrated, the machine prints — with **one tool,
seated by hand**. You do not need a single dock coordinate for that.

```gcode
MANUAL_TOOL_SEAT TOOL=0      ; T0 is physically on the head
G28
```

`docks_calibrated: False` makes INDX refuse everything that drives into a dock — tool changes,
parking, and a `G28` that would have to fetch T0 — and that refusal is what makes this safe. The
dock coordinates are still placeholders; nothing can drive into them.

Two config details make single-tool printing work end to end:

* **`PRINT_START` must not pick up a tool.** The version in this repo's
  [`config/indx-macros.cfg`](../config/indx-macros.cfg) already checks `docks_calibrated` and skips
  the `T{TOOL}` when it is `False`, so the same macro covers both modes. If you wrote your own,
  guard it the same way.
* **`PRINT_END` must not park.** Same check, same reason — `PARK_TOOL` is refused before
  calibration, and an un-guarded one fails at the end of every print.

So: run a normal single-material print, confirm the machine is healthy, and do step 10 onwards when
you have an evening. **Do not do dock calibration tired, late, or on the same day as the swap** — it
is the one step with a real crash in it, and there is no longer any schedule pressure to rush it.
---

## Step 10 — Dock calibration and the first tool change

> **The crash-prone part.** Smallest jog increments (0.1 mm), hand on the e-stop, and never jog in Y
> toward a dock until X is right. Re-home after any bump — lost steps make the displayed position a
> lie.
>
> One rule that is easy to break by hand and that INDX itself never breaks: **below `clearance_y`,
> only ever be in a dock column.** The head clears the brackets at `clearance_y` by 4 mm, but at the
> far ends of X travel it does not clear them below Y 0, and the sockets sit at the bar line all the
> way across. Jog X first, at or behind `clearance_y`; then jog Y.

Print Bondtech's `INDX_Dock_calibration_tool.stl` first and use it to set the dock heights on the bar
(that is what the ±5 mm slots in this repo's sockets are for) before you touch coordinates.

**`dock_y` (seated depth), per tool.** Put the tool on the head by hand, `MANUAL_TOOL_SEAT TOOL=n`,
then jog in Y in small steps until the tool is fully seated in its dock:

```gcode
CAL_SET_DOCK_Y
```

Paste the reported number into `variable_t{n}_dock_y`. With front docks it will be negative.

**`dock_x` (tool centre), per tool.** The automatic route needs no prior home:

```gcode
M84                          ; motors off, then slide the head to the T0 dock by hand
CALIBRATE_DOCK_X TOOL=0
```

Paste into `variable_t{n}_x`, repeat per tool (`M84`, slide, measure), then `RESTART`.
Already homed? `READ_DOCK_POSITION TOOL=n` reports the current X instead.

> **Check every measured `tN_x` before you arm the docks.** With this repo's brackets on a 350, the
> sockets reach inboard far enough that the safe band for a dock centre is **nozzle X 92 to 258**.
> The planned row (100/150/200/250) sits 8 mm inside each end. If a dock calibrates outside that
> band, move the dock on the bar rather than accepting the number — outboard of it the part-cooling
> ducts pass over a socket with well under a millimetre to spare.
> [How that was measured](geometry.md#what-the-head-can-reach-without-hitting-anything).

**Now set the clearances and arm it:**

```ini
variable_clearance_y: <highest dock_y + 26 or more>
variable_docks_calibrated: True
```

`RESTART`, then `G28` — the head should now fetch T0 from its dock by itself.

**First tool change**, slowly:

```gcode
G28
T0
PARK_TOOL
```

Watch the latch close, the nozzle start heating, and the tool deposit cleanly. If a pickup or a
deposit fails, **do not retry at speed** — go back and recheck that dock's coordinates. INDX checks
every pickup and park with the load cell and will tell you in the console what it read
(`T1 seated: load cell -1650 g against the empty head`).

---

## Step 11 — Offsets, `PRINT_START`, slicer

**Z offsets, all tools, automatic** — nozzles clean, **no filament loaded in any tool**:

```gcode
CAL_Z
CAL_CHECK_OFFSETS
```

T0's result sets the global Z reference; the others are stored relative to it. `CAL_Z NOZZLE_TEMP=150
SOAK=10` measures hot if you prefer. XY offsets between tools are a separate job — print-and-adjust,
Nudge, or a nozzle camera; see Bondtech's *Tool Offsets*.

**`PRINT_START` — the one change everybody has to make.** There is no hotend to heat until a tool is
on the head:

* Move every `M104`/`M109` to **after** the first `T0`/`CHANGE_TOOL`.
* Bed heat, QGL, mesh and purge all stay where they are — only nozzle heating moves.
* INDX's own `M104`/`M109` refuse to heat an empty head and ignore commands aimed at a parked tool,
  so slicer output is safe. If *you* define `M104`/`M109` anywhere, only the last definition loaded
  wins — merge those rules into yours.

**Filament, per tool.** The safety model needs to know what is loaded:

```gcode
LOAD_FILAMENT TOOL=0 TYPE=ABS
SET_TOOL_FILAMENT TOOL=1 DENSITY=1.21 HEAT_CAPACITY=1.80
```

Values are remembered per tool and restored on every pickup.

**Slicer.** Four extruders/tools mapping to `T0`–`T3`, temperature per filament as usual, and the bed
shape set to the printable band from step 7. Bundle the four PTFE tubes — loose tubes knock parked
tools out of their docks.

---

## Appendix A — Updating Klipper and reflashing the boards you already have

This appendix is about your **existing** main board and CAN toolboard, not the INDX PCB. It was run
end to end on a BTT Octopus V1 (STM32F446, USB) and a BTT EBB CAN toolboard, taking both from
Klipper v0.13.0-154 to v0.14.0-20.

### You probably do not need `sudo`

Moonraker will stop and start the services for you, which is all you need in order to free the
serial port:

```bash
curl -X POST "http://localhost:7125/machine/services/stop?service=klipper"
curl -X POST "http://localhost:7125/machine/services/start?service=klipper"
```

`dfu-util` and Katapult's `flashtool.py` normally run unprivileged, because the udev rules that come
with Klipper and Katapult are already installed. On the test machine a full host update plus two MCU
reflashes needed `sudo` exactly zero times.

### Find out which bootloader your board has — do not assume

Ask the board. With Klipper stopped:

```bash
python3 ~/katapult/scripts/flashtool.py -d /dev/serial/by-id/usb-Klipper_<yours>-if00 -r
```

That asks the running firmware to jump to its bootloader, and tells you what turned up:

* **`Katapult Connected`** → flash with `flashtool.py`.
* **`Detected new USB Device: 0483:df11 … Device is not Katapult`** → the board went to the STM32
  ROM DFU bootloader instead. Flash with `dfu-util`.

Shell history is not evidence. On the test machine `~/.bash_history` held a
`usb-katapult_stm32f446xx_…` path, but its chip id belonged to a *different* board; the one actually
fitted had no Katapult at all.

### Keep one build config per board

Klipper's `.config` holds one board at a time, so keep a file per board and stop overwriting them:

```bash
mkdir -p ~/firmware-configs
cd ~/klipper
make KCONFIG_CONFIG=$HOME/firmware-configs/mainboard.config menuconfig
make KCONFIG_CONFIG=$HOME/firmware-configs/mainboard.config OUT=out-main/ -j4
```

> Pass `KCONFIG_CONFIG` as a **make variable**, exactly as above. Klipper's Makefile assigns it
> internally, so supplying it as an environment variable (`KCONFIG_CONFIG=… make`) is silently
> ignored — and you will quietly build the wrong board.

Build output goes outside `out/`, which is the only build directory Klipper's `.gitignore` covers.
Delete `out-main/` afterwards, or Moonraker will later refuse to update Klipper because the repo
looks dirty.

### Rehearse the flash before you need it

Ten minutes well spent: it proves both that the write path works and that your build config matches
what is on the board.

Do this **before** you update Klipper, while your tree is still at the version the boards are
running. Build that version, read the board's flash back over DFU, and compare:

```bash
SZ=$(stat -c %s ~/klipper/out-main/klipper.bin)
dfu-util -a 0 -s 0x08008000:$SZ -U /tmp/current.bin
cmp /tmp/current.bin ~/klipper/out-main/klipper.bin && echo "build config is correct"
```

A byte-for-byte match means your config reproduces the running firmware exactly. Write that same
binary back and you have exercised the whole path with zero net change — and you keep that binary as
a rollback image. (Read-back is a DFU trick; Katapult has no upload, so for a CAN toolboard just
keep the `.bin` you build.)

### Flashing

**DFU (STM32 ROM bootloader):**

```bash
dfu-util -a 0 -s 0x08008000:leave -D ~/klipper/out-main/klipper.bin
```

> **Get the address right, and never mass-erase.** `0x08008000` is the application start for a board
> built with a **32 KiB bootloader** (`CONFIG_STM32_FLASH_START_8000`) — an Octopus, for example.
> `0x08000000` is where the bootloader itself lives. A `mass-erase`, or a write to `0x08000000`,
> destroys it, and the board then only comes back over DFU or an SD card. Check first: a valid vector
> table starts with a RAM address (`0x2000…`) followed by flash addresses (`0x0800…`), so if you see
> one at *both* addresses there is a bootloader you must preserve.
>
> ```bash
> dfu-util -a 0 -s 0x08000000:32 -U /tmp/bl.bin && xxd -l 32 /tmp/bl.bin
> ```

**Katapult over CAN (the usual toolboard case):**

```bash
python3 ~/katapult/scripts/flashtool.py -i can0 -u <canbus_uuid> -f ~/klipper/out-ebb/klipper.bin
```

It requests the bootloader itself and verifies with a SHA when it finishes.

> `flashtool.py -i can0 -q` lists only nodes **already sitting in Katapult**. A board happily running
> Klipper shows nothing at all. That is normal, not a fault.

### Check it worked without moving anything

Start Klipper, confirm host and MCUs report the same version, then run three commands that read
hardware but turn no motors:

| Command | Good answer | What it proves |
|---|---|---|
| `QUERY_PROBE` | `probe: open` | probe wiring and pin |
| `ACCELEROMETER_QUERY` | z ≈ 9800 mm/s² (1 g) | toolboard SPI and accelerometer |
| `DUMP_TMC STEPPER=stepper_x` | a register dump | main board TMC UART |

If all three answer, both boards are alive and talking. Homing and QGL can wait until you are
standing in front of the machine — on the test machine a three-axis home and a quad gantry level
both ran normally straight afterwards, with no re-tuning of sensorless homing needed for the
unchanged toolhead.

## Appendix B — Backing out

The conversion has exactly one hard moment: the old toolhead coming off. Before that, backing out is
deleting files. After it, backing out is refitting hardware. This appendix is about making that
second case a two-hour job instead of a weekend.

### Keep these, and keep them together

The single most useful thing you can do is **take the old toolhead off as one assembly and leave it
assembled.** Do not harvest the hotend for a project, do not pull the CAN board off to test
something, do not cut the umbilical to length for the new one. A complete old toolhead in a box is a
working printer that is two hours away. A box of its parts is not.

| Keep | Why | Where it is |
|---|---|---|
| The old toolhead, **assembled** — hotend, extruder, CAN board, fans, LEDs, wiring | The whole back-out depends on it | In a box, labelled |
| The Voron X-carriage and its hardware | Bondtech's MGN12H adapter replaces it; refitting means belts off and re-tensioned | With the toolhead |
| `printer.cfg.pre-indx` **and** `config-pre-indx.tar.gz` | The config you are coming back to | On the Pi *and* on your desktop |
| The toolboard's `canbus_uuid` | You cannot re-flash it over CAN without this, and it is about to be deleted from your config | Write it down |
| Your Tap/probe `z_offset` | It lives in the `#*#` autosave block, which `SAVE_CONFIG` will rewrite during INDX calibration | Write it down |
| Your `driver_SGTHRS`, QGL points, `input_shaper` values | All get re-tuned for the new mass | They are in the backup, but note them anyway |
| The toolboard firmware `.bin` | Katapult cannot read firmware back off a board, only write it | `~/firmware-backup/` |

> **`SAVE_CONFIG` rewrites `printer.cfg`.** Load cell and heater calibration each end in one, and
> each one restarts Klipper and rewrites the file's `#*#` autosave block. Your backup copy is
> untouched, which is the point — but it is why the backup has to exist before step 9, not after.

### Backing out, by phase

**Phase 0 — nothing is committed.** Everything is additive: cloned repos, a toolchain in `~/opt`, a
flashed INDX board, printed parts, a crossbar bolted to the gantry. The only config change is the
single `[mcu indxmcu]` section from [step 3.5](#35-prove-the-board-before-the-printer-comes-apart);
comment it out and restart. The crossbar itself can stay bolted on — see the Y limit below, which is
the one thing it costs you.

**Phase 1, config only — one minute.** If Klipper will not start, or the INDX board misbehaves
before you have taken anything apart, the swap is one `[include]` line:

```bash
cd ~/printer_data/config
cp printer.cfg.pre-indx printer.cfg
curl -X POST "http://localhost:7125/machine/services/restart?service=klipper"
```

This is exactly why `config/README.md` has you swap **one include line** rather than editing a dozen
sections in place. Keep the INDX config in its own files and the old toolboard file on disk — do not
delete `btt-eeb-can.cfg`, just stop including it.

**Phase 1, hardware — about two hours.** In order:

1. `cp printer.cfg.pre-indx printer.cfg` (do this first; Klipper will refuse to start against
   hardware that is no longer there either way, but you want the file right before you are tired).
2. Smart Head off the MGN12H adapter, adapter off the rail block.
3. Voron X-carriage back on. **This is the long part** — the belts clamp to the carriage, so they
   come off and go back on, and you re-tension them.
4. Old toolhead on, CAN cable reconnected.
5. Start Klipper. If the toolboard does not appear, re-flash it over CAN with the `.bin` and the
   `canbus_uuid` you wrote down ([appendix A](#appendix-a--updating-klipper-and-reflashing-the-boards-you-already-have)).
6. `G28`, `QUAD_GANTRY_LEVEL`, and a first-layer test — the belt re-tension means your old
   `input_shaper` numbers are approximate again.

The crossbar, brackets and docks can stay bolted on through all of that, as long as the temporary Y
limit below is in place. Taking them off is work you would only have to redo.

**Phase 2 — there is nothing to back out.** You have a printing machine; an uncalibrated dock is
just a dock you have not measured. `docks_calibrated: False` and the hand-seated tool from
[9.10](#910-stop-here--you-have-a-printer-again) is a legitimate place to sit for as long as you
like.

### When *not* to back out

If a dock will not calibrate, or one tool will not seat, or the thermal model keeps diverging —
those are all phase 2 problems on a printer that still prints. Set `docks_calibrated: False`, carry
on with one tool, and debug the dock at the weekend. Backing out the hardware for a phase 2 problem
costs you two hours and buys nothing.

---
---

## Troubleshooting

### Nothing on the USB bus at all — not even a failed device

`lsusb` shows no `04d8:e483`, and unplugging and replugging the host USB cable logs **nothing** in
`dmesg`. Not a failed enumeration, not an error — silence. That is an electrically empty port, and
on a newly built INDX the first thing to suspect is the **Link Board's 4 A fuse**.

**Bondtech ships that fuse loose in the parts bag.** Its holder is a pair of PCB blade clips on the
Link Board — on v1.1 they are on the left edge, beside the blue `PWR` LED. Fit the fuse.

The symptom misleads because the board looks alive without it:

| What you see | Why |
|---|---|
| 24 V at the input screw terminals | you are probing *upstream* of the fuse |
| 0 V at the output to the head | the fuse is the break |
| The red `USB` LED lit | it reports the mode switch position, not a USB connection |
| The blue `PWR` LED dark | this is the one that tells the truth |
| The Smart Head completely dark | it never received 24 V |
| Nothing whatsoever in `dmesg` | see below |

The total silence is the giveaway. **The Link Board carries its own USB hub** — a QinHeng
`1a86:8091` — and that hub is powered through the fuse. With the fuse out the hub never enumerates,
so the host sees an empty port rather than a broken device, and the Smart Head behind the hub is
invisible. A charge-only USB cable produces identical silence, so rule the fuse out first: it costs
nothing and it is the likelier of the two on a new build.

With the fuse fitted, `lsusb` gains both:

```
Bus 001 Device 003: ID 1a86:8091 QinHeng Electronics USB HUB
Bus 001 Device 006: ID 04d8:e483 Microchip Technology, Inc. INDX Toolboard Bootloader
```

Nothing blows this fuse in normal service. If yours was already fitted and is open, find out why
before replacing it — ohm the link cable's power pair with both ends disconnected, looking for a
short, and check the head the same way.

### `indxmcu` not connecting

In order of likelihood:

1. **Firmware not flashed, or the flash failed.** Redo step 3.
2. **Wrong `serial:` path.** `ls /dev/serial/by-id/` and paste it exactly.
3. **Mode switch** — one or both boards still on CAN. Both must be USB for Klipper.
4. **Link Cable** not fully seated at one end.
5. Charge-only or poor USB cable, or a total USB run over 2 m.

If `lsusb` shows **nothing at all** — no `04d8:e483`, no hub, and a replug logs nothing in `dmesg` —
this is not the list you want. Go to
[*Nothing on the USB bus at all*](#nothing-on-the-usb-bus-at-all--not-even-a-failed-device).

Dead firmware, board unreachable: power off, fit the CAN RESET jumper, power on (the bootloader takes
over), reflash, power off, remove jumper.

### Nothing in `/dev/serial/by-id/` at all (Raspberry Pi 3)

A known Pi 3 USB enumeration bug. Add `dtoverlay=dwc2` on its own line at the end of
`/boot/firmware/config.txt`, verify with `grep dtoverlay=dwc2 /boot/firmware/config.txt`, reboot.

### `Unknown command: SET_KINEMATIC_POSITION` during `G28`

Add `[force_move]` with `enable_force_move: True` (step 6).

### `G28` behaves strangely, or Klipper won't start with two probes

`G28` ignoring the INDX sequence usually means `[safe_z_home]` is still in your config: it and
`[homing_override]` both hook `G28` without erroring, and the one that loads second wraps the other.
Remove `[safe_z_home]`. For probes, Klipper *does* refuse two, so a Beacon/Cartographer needs
`register_as_probe: false`.

### The head slams into a dock on `G28`

`homing.cfg` is not included, or its `[homing_override]` is being shadowed by another one. Y must
home before X, and X must home at `clearance_y`.

### `Cannot extrude — minimum extrude temperature`

Heat the nozzle, or on Kalico `M302 P1` to allow cold extrusion (`M302 P0` after).

### A tool will not come off the head

`MANUAL_TOOL_REMOVE` reports success, the latch is commanded open, and the tool stays put.

First, know what a released tool looks like. Bondtech: *"The tool is released the moment the latch
opens, so support it with your hand first or it will drop."* The interface is a Maxwell coupling —
a 3-point kinematic coupling, not a friction fit. **A tool that clings is a tool that is still
latched**, and pulling harder is never the answer.

Work through these in order. The first two are far more likely than a hardware fault.

**1. Is there filament in the tool?** The latch and the filament drive are *the same motor* —
Bondtech's own macro header calls it "the latch motor (the extruder drive)". Filament loaded into a
tool is a solid rod spanning the joint between head and tool, and it tethers them together. No
amount of latch movement will free it.

If the tool has **never been heated**, the filament is just a rod in a tube and retracts cold:

```gcode
INDX_EXTRUDER_MOVE DISTANCE=-50 SPEED=4 CURRENT=0.6
```

Repeat until it is clear of the tool. `INDX_EXTRUDER_MOVE` bypasses `min_extrude_temp`, which is
why this works with everything cold. If the tool **has** been heated, bring it to the material's
unload temperature first or you will leave a plug in the melt zone — then switch the heater **off
again before touching the tool**, because removing a tool while the induction coil is active
crashes the PCB firmware.

**2. A dock must be held against the tool. This is not optional.** The Tool Dock Activator is, in
Bondtech's words, *"the component that triggers the INDX latch mechanism during pickup"*, and
`_SYNC_UNLOCK_DANCE` — the normal release — works *against* the dock. With no dock present, **the
latch does not move at all**, and no amount of motor travel substitutes for it.

That is measured, not inferred. With a tool locked on the head and a calibrated load cell, open
travel was added in steps with no dock anywhere near the tool:

| Open travel commanded | Load cell |
|---|---|
| −11 (Bondtech's `full_open_e`) | −4.61% |
| −13 | −4.71% |
| −15 | −4.73% |
| −17 | −4.71% |
| −19 | −4.77% |
| −21 (matching the full +21 lock) | −4.83% |

The preload never shifted. Then the same command was run twice in one session on one tool, with
nothing different but the dock:

| `MANUAL_TOOL_REMOVE` | Load cell |
|---|---|
| no dock | −4.82% → −4.77% — still clamped |
| **dock held against the tool** | −4.44% → **−0.04%** — released |

The dock is the gate, not the distance.

So on a machine whose docks are not yet installed — which is every machine during bring-up —
**hold a dock against the tool by hand** and run Bondtech's own macros:

```gcode
MANUAL_TOOL_REMOVE
```

Support the tool as it releases; Bondtech: *"The tool is released the moment the latch opens, so
support it with your hand first or it will drop."*

> **Do not add travel to "help".** `+21` to lock and `−11` to open are the only values the
> mechanism wants. Anything beyond them drives a hard stop and skips steps audibly, which buys
> nothing — the dock is the gate, not the distance — and puts needless wear on the most expensive
> part of the printer.

Afterwards, put INDX's bookkeeping back in step with reality:

```gcode
MANUAL_TOOLHEAD_RESET
```

#### Two rules that follow

**Clicking on the lock is normal. Clicking on the unlock is not.** `MANUAL_TOOL_SEAT` drives `+11`
and then a further `+10`. The latch reaches its stop at around 11 mm, so that second move is
deliberate over-travel absorbed by the mechanism, and it clicks every time — measured from a latch
the load cell showed was fully open beforehand. `MANUAL_TOOL_REMOVE`'s `−11` travels *away* from
the stop and is silent. **A clicking unlock means something is wrong: stop.**

Check the load cell before locking and lock only at about 0% regardless. There is no reason to
drive a lock into a latch that is already locked, even if the mechanism tolerates it.

**Commanded E position says nothing about latch position.** The mechanism slips at its stops, so
the numbers Klipper reports are bookkeeping. Do not do arithmetic on them.

**3. Only now treat it as hardware.** Bondtech: *"If the latch itself will not move, stop"* and
*"Do not attempt to force the mechanism open or closed if it is stuck."* Inspect for bent parts,
broken clips, or anything out of position. Their maintenance checks are the useful ones: with the
extruder fully closed the activator *"should be able to be pushed slightly up and down easily"*,
and the magnet activator assembly *"should move completely friction-free, with no resistance"*. If
either is stiff or jammed, contact support at bondtech.se/contact before continuing.

#### Prove the motor before you blame the latch

Two things will mislead you badly here.

**Silence is not evidence.** StealthChop runs at every speed on this driver, so the motor is
near-silent. "I can't hear it" is not a symptom.

**A resting tool reads almost nothing.** Once the load cell is calibrated it becomes the reliable
latch-state indicator, but only after locking. A tool sitting on the coupling with the latch open
reads about **0%**; the same tool locked reads about **−4.8%**. The signal is latch spring preload,
matching Bondtech's own wording — *"a seated tool adds its latch **spring preload**"* — not the
tool's weight. So there is no way to confirm a tool is seated before you lock it, and a near-zero
reading after an open move is how you confirm the latch actually released:

```gcode
LOAD_CELL_DIAGNOSTIC     ; about 0% = open, about -4.8% = clamped
```

Use these instead. `MSCNT` is the driver's own microstep counter; if it changes across a commanded
move, step pulses are arriving and the driver is stepping the motor:

```gcode
DUMP_TMC STEPPER=extruder                              ; note MSCNT
INDX_EXTRUDER_MOVE DISTANCE=-10 SPEED=2 CURRENT=0.6
DUMP_TMC STEPPER=extruder                              ; MSCNT must have changed
```

The same dump answers the rest of the electrical question: `adc_vsupply` confirms 24 V at the
driver, `MSCURACT` shows real current in the coils, and `GSTAT: 00000000` means no open-load or
short fault.

Then the one diagnostic with a *visible* output: **watch the filament** while commanding a retract.
If it moves, the motor and the drive gears are both good and the fault lies downstream of them.

### INDX thinks the wrong tool is loaded

`MANUAL_TOOL_SEAT TOOL=n` (it really is on the head), `MANUAL_TOOL_REMOVE` (take it off and dock it),
or `MANUAL_TOOLHEAD_RESET`. After a half-seated pickup INDX refuses `G28 Z`, `CHANGE_TOOL` and
`PARK_TOOL` until you confirm by hand — that is deliberate.

### A print dies shortly after part cooling starts

The thermal model is diverging because the fan calibration is wrong. Redo `INDX_FAN_CALIBRATE` with
the duct in its final state and `min_power` instead of `off_below`. Do not raise `max_model_error`.

### INDX fan model fit failed: not enough usable fan breakpoints (0)

Almost always the nozzle was parked in open air. The fit rejects any speed whose computed fan power
is not positive, and in free space the fan removes less heat than the tool loses to ambient anyway.
Park the nozzle about 1 mm above the plate and run it again — see
[9.9](#park-the-nozzle-near-the-plate-before-indx_fan_calibrate). Longer `HOLD_TIME` does not help;
a machine that failed at Z 50 succeeded at Z 1 with the same dwell.

If it still fails with the nozzle low, check that the fan visibly changes speed at each step, and
that the part cooling ducts are fitted and aimed at the nozzle.

### Host and MCU report different Klipper versions

Expected right after a host update — the boards still hold the old firmware. Reflash them to match
([appendix A](#appendix-a--updating-klipper-and-reflashing-the-boards-you-already-have)).

One false alarm to know about: a host built from a tree containing untracked files (a symlinked
extra such as `led_effect` or `shaketune` is enough) reports a `-dirty` suffix that the firmware does
not carry. Host `v0.14.0-20-g57330fa0a-dirty` against MCU `v0.14.0-20-g57330fa0a` is the same build.

### A component silently stopped receiving updates

If something is wildly out of date, suspect its `[update_manager …]` section before you suspect the
component. One invalid option makes Moonraker drop the whole section, and it then vanishes from
Mainsail's update list rather than failing loudly:

```bash
curl -s http://localhost:7125/server/info | python3 -m json.tool | grep -i -A3 warnings
```

On the test machine `[update_manager Klippain-ShakeTune]` still pointed `virtualenv:` at a venv that
had been retired two major versions earlier; Shake&Tune had drifted 107 commits behind, invisibly.
Moonraker also warns that unparsed options "will result in a startup error" in a future release, so
these are worth clearing rather than living with.

### Status LED is flashing a code

Slow blinks then fast blinks = a startup error (see Bondtech's table; e.g. 2+1 = heater at max power
too long, 5+3 = IR self-test failed). Reflash if it persists.

---

## Command reference

| Command | What it does |
|---|---|
| `TOOL_STATUS` (or bare `INDX`) | Live state: active tool, latch, seat force. **Not** `INDX STATUS` — that is rejected |
| `CALIBRATE_LOAD_CELL` / `CALIBRATE_LOAD_CELL_APPLY GRAMS=1600` | Load cell tare and calibration |
| `INDX_CALIBRATE` / `INDX_FAN_CALIBRATE` | Thermal model and fan model (then `SAVE_CONFIG`) |
| `MANUAL_TOOL_SEAT TOOL=n` / `MANUAL_TOOL_REMOVE` / `MANUAL_TOOLHEAD_RESET` | Tell INDX what is on the head |
| `CAL_SET_DOCK_Y` | Reports `dock_y` from the current Y |
| `CALIBRATE_DOCK_X TOOL=n` / `READ_DOCK_POSITION TOOL=n` | Reports `dock_x` |
| `T0`…`T3` / `CHANGE_TOOL TOOL=n` / `PARK_TOOL` | Tool changes |
| `CAL_Z` / `CAL_CHECK_OFFSETS` / `RESET_TOOL_OFFSETS` | Z offsets per tool |
| `LOAD_FILAMENT TOOL=n TYPE=…` / `SET_TOOL_FILAMENT TOOL=n …` | Filament properties per tool. `LOAD_FILAMENT` starts with `CHANGE_TOOL`, so it needs calibrated docks |
| `INDX_LOAD_FILAMENT` | Loads and primes the tool already on the head. Works before dock calibration. **Home and lift first — it extrudes ~130 mm** |
| `MODE_SPORT` | Faster tool changes (drops back to normal after a failed seat check) |
| `INDX_EXTRUDER_MOVE DISTANCE=… SPEED=… CURRENT=…` | Cold-capable E move. Drives the latch **and** filament — one motor does both |
| `LOAD_CELL_DIAGNOSTIC` | Load cell health. Measured and configured samples/sec must agree |

---

## Sources

* Bondtech INDX wiki — <https://github.com/BondtechAB/INDX> (read 2026-12-29)
* `indx_klipper` host module and MCU build — <https://github.com/BondtechAB/indx_klipper>
* `indx.cfg` / `homing.cfg` — `macros/` in the INDX repo
* Kalico — <https://github.com/KalicoCrew/kalico>

Appendix A was executed on mainline Klipper v0.14.0-20, Moonraker v0.11.0-39, Mainsail v2.20.0,
Raspberry Pi OS 11 (2026-12-29).

Front-dock geometry and the bracket design: [README](../README.md), [docs/geometry.md](geometry.md).
