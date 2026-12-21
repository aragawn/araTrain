# araTrain

An open-source Bluetooth controller for a **7.25" gauge battery-electric ride-on locomotive**,
driven from an Android phone.

![The two boards](hardware/boards_side_by_side.png)

- **Main board:** Arduino Nano ESP32, SyRen 25 motor controller (up to two), three LDD-350L lamp drivers,
  an optional relay, INA228 battery monitor, two temperature probe inputs and a wheel-speed sensor.
- **Sound board (optional):** a second Nano ESP32 with a PCM5102A DAC, microSD and a MAX9744 20 W amplifier,
  playing layered engine, horn and bell sounds. It also carries the fourth lamp driver (aux 2).
- **Phone app:** an installable Android web app over Bluetooth, with a configurable Drive screen.

The two 100 × 100 mm boards slot together edge to edge into one 200 × 100 mm assembly.

## Safety first

It carries people, so the phone is never the only way to stop: a latching e-stop drops the traction
contactor, the key isolator switches everything off, and the main board stops the motor if the phone's
half-second keep-alive goes missing. Test every failsafe with the wheels off the ground before carrying passengers.

## What's here

| Folder | Contents |
|---|---|
| `firmware/araTrain_Main` | Main board sketch (v1.5, needs the OneWire and DallasTemperature libraries). Keeps its settings in flash; name and PIN set from the app |
| `firmware/araTrain_Sound` | Sound board sketch (v0.7) |
| `hardware/araTrain_Controller` | Main board KiCad project (v2.3), BOM and README |
| `hardware/araTrain_Sound` | Sound board KiCad project (v1.4), BOM and README |
| `docs/` | The phone app, served by GitHub Pages, plus `guide.html`, the full build guide |
| `tools/` | Scripts that generate the boards, the wiring diagram, the guide page and the app |

## Get started

1. Read the build guide: `docs/guide.html` (or online at `https://<user>.github.io/araTrain/guide.html`).
2. Build and bench-test the main board, then the power side, then the sound board.
3. Install the phone app: see `docs/README.md`.

### Firmware

Arduino IDE with the **Arduino ESP32 Boards** package (Nano ESP32), Pin Numbering set to
"By GPIO number (legacy)". Open each sketch from `firmware/` and upload it to its board.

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
