# araTrain

An open-source Bluetooth controller for a **7.25" gauge battery-electric ride-on locomotive**,
driven from an Android phone. It handles the motor through one or two SyRen 25 controllers, up to four LED
drivers, a relay for an accessory, battery and temperature monitoring, speed and distance from a wheel sensor,
and layered engine, horn and bell sounds.

We've tried to keep it modular. The main board's minimum build is just the Nano ESP32, a SyRen 25 and one LED
driver, and every other circuit is an option you can fit or leave off, including the separate sound board. The
phone app follows the same idea: tell it what you've fitted on its Board build page, and it shows only those
controls, readings and alerts, with Drive screen buttons you name for your own loco. The build-options picture
below shows what each option adds to the boards.

![The two boards](hardware/boards_side_by_side.png)

![Wiring diagram: battery, SyRen 25, main controller, LED drivers and sound module](docs/wiring_diagram.png)

- **Main board.** The minimum build is an Arduino Nano ESP32, a SyRen 25 motor controller and LED driver 1.
  Optional: LED drivers 2 and 3, a second SyRen 25 for a second motor, a relay, two DS18B20 temperature probes, a
  wheel-speed (Hall) sensor, an INA228 battery voltage and current monitor, and the connector for the sound board.
- **Sound board (optional).** The minimum build is a second Nano ESP32 with microSD and a PCM5102A DAC, playing
  layered engine, horn and bell sounds to a line output. Optional: a MAX9744 20 W amplifier to drive speakers
  directly, and LED driver 4.
- **LED drivers 1 to 4** drive whatever LEDs you like: you name what each one does when you set up the Drive
  screen buttons in the app. Mean Well LDD-350L (350 mA) as standard. The rest of the LDD-L range (300L to 1000L) has the same
  pinout and fits as a drop-in replacement, so each channel can be matched to its LEDs, for example an LDD-700L for
  700 mA LEDs. Each channel has a 500 mA fuse on its input. On the 24 V channels that covers a string of two LEDs
  at any LDD-L current. On the sound board's 12 V LED driver 4, an LDD-1000L with two LEDs can draw more than
  500 mA, so fit a 1 A fuse there.
- **Phone app:** an installable Android web app over Bluetooth, with a configurable Drive screen.

![Build options: each optional circuit numbered and coloured; unshaded parts are the minimum build](hardware/boards_build_options.png)

## The phone app

**Open the app: [aragawn.github.io/araTrain](https://aragawn.github.io/araTrain/)**, in Chrome on an Android phone,
then tap **Install** (or Add to Home screen). It works offline once installed, and its Demo mode runs without a
locomotive, so you can try it first.

<img src="docs/app_drive_screen.png" alt="The app's Drive screen: battery, speed and temperatures across the top, the locomotive, STOP, brake, direction, your named output buttons, sound buttons and the throttle" width="300">

The Drive screen has STOP, the brake, direction and the throttle, the battery, speed and temperature readouts
across the top, and your own buttons for the LED drivers and the relay, named for whatever they do on your loco.
Gauges shows the battery, trip and temperatures in detail, and Settings holds the board build, button set-up,
units, Bluetooth name and PIN. Full details are in [docs/README.md](docs/README.md).

The two 100 × 100 mm boards slot together edge to edge into one 200 × 100 mm assembly.

## Safety first

It carries people, so the phone is never the only way to stop: a latching e-stop drops the traction
contactor, the key isolator switches everything off, and the main board stops the motor if the phone's
half-second keep-alive goes missing. Test every failsafe with the wheels off the ground before carrying passengers.

## What's here

| Folder | Contents |
|---|---|
| `firmware/araTrain_Main` | Main board sketch (v2.9, needs the OneWireNg and DallasTemperature libraries). Keeps its settings in flash; name and PIN set from the app |
| `firmware/araTrain_Sound` | Sound board sketch (v0.19) |
| `hardware/araTrain_Controller` | Main board KiCad project (v3.0), BOM and README |
| `hardware/araTrain_Sound` | Sound board KiCad project (v1.4), BOM and README |
| `3d-parts/` | Printable parts: `wheel-sensor/`, the split magnet wheel for the speed sensor (STL, 3MF, STEP and source)
| `docs/` | The phone app, served by GitHub Pages, plus `guide.html`, the full build guide |
| `tools/` | Scripts that generate the boards, the wiring diagram, the guide page and the app |

## Get started

1. Read the build guide: `docs/guide.html` (or online at [aragawn.github.io/araTrain/guide.html](https://aragawn.github.io/araTrain/guide.html)).
2. Build and bench-test the main board, then the power side, then the sound board.
3. Install the phone app: see `docs/README.md`.

### Firmware

Arduino IDE with the **Arduino ESP32 Boards** package (Nano ESP32), and **Tools › Pin Numbering** set to
**By GPIO number (legacy)**. Open each sketch from `firmware/` and upload it to its board.

The Pin Numbering setting matters: with the default "By Arduino pin", the board drops off USB and Bluetooth as soon
as the sketch starts. The sketches refuse to compile with the wrong setting.

**If a Nano stops showing up on USB** (often with the RGB LED cycling colours, which means it's restarting):

1. Double-press its reset button to put it in bootloader mode, choose the port again and upload with **Upload**.
2. If no port appears, or uploads still leave it cycling, restore Arduino's bootloader: bridge the **B1** pad to the
   **GND** pad next to it while pressing reset (the LED turns purple), choose the new port, set **Tools › Programmer**
   to **Esptool** and click **Tools › Burn Bootloader**. Press reset, then upload normally. This can clear the
   board's saved settings and counts.
3. Stick to the normal **Upload** button afterwards. Mixing it with Upload Using Programmer can scramble the flash.

To see where a sketch fails at start-up, set `BOOT_DEBUG = true` near the top of `araTrain_Main.ino`: the board
waits up to 8 s for the Serial Monitor (115200 baud), then prints each start-up step and the reason for the last
restart. Set it back to `false` for normal running.

The main board sketch needs two libraries for the temperature probes. Install them from **Tools › Manage
Libraries…** before compiling (they're needed even with no probes fitted):

| Library | Author | Notes |
|---|---|---|
| **OneWireNg** | Piotr Stolarz | The 1-Wire bus driver. Install it first. It stands in for the usual OneWire library, which on the Nano ESP32 can't find a probe on D11 (GPIO38), so TEMP 2 never reads |
| **DallasTemperature** | Miles Burton | Reads the DS18B20 probes. If the IDE offers to install its dependencies, choose **Install without dependencies**, so it doesn't add Paul Stoffregen's OneWire. If that library is already installed, remove it |

Without them, compiling stops with `OneWire.h: No such file or directory`. Everything else the sketches use
(Bluetooth, Wire, Preferences, SD, I²S) comes with the ESP32 boards package, so the sound board sketch needs no extra
libraries. Leave **Tools › Erase All Flash Before Sketch Upload** off: the main board keeps its settings, battery
gauge and distance counts in flash, and they survive normal uploads.

### Boards

Open the KiCad projects in KiCad 10. Both boards are routed and pass DRC, and each board's `gerbers/` folder holds
its fabrication files (2-layer, 1.6 mm, 100 × 100 mm). Each board's README covers net classes, fusing and assembly notes.

### Phone app

GitHub Pages serves the app from `docs/`: in this repository go to **Settings → Pages**, choose
**Deploy from a branch**, branch `main`, folder `/docs`. Then open the address in Chrome on Android and
tap **Install**.

## Licences

- Firmware, app and tools: [MIT](LICENSE)
- Hardware designs: [CERN-OHL-P-2.0](LICENSE-hardware.md)
