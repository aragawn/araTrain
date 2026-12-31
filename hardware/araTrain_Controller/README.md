# araTrain controller carrier board (v3.0)

A 100 × 100 mm, two-layer, all through-hole carrier board for the araTrain main controller. It holds the Arduino
Nano ESP32, the 74AHCT125 level shifter, three Mean Well LDD-350L lamp drivers (front, rear and aux 1) with their DIM
transistors, and terminals for one or two SyRen 25s. It also has the INA228 header, two DS18B20 temperature probe
inputs, a wheel-sensor input, an RC receiver input, a general-purpose relay, and an edge connector for the sound board (which carries the
fourth lamp driver, aux 2).

Board corners are rounded to a 4 mm radius, concentric with the mounting holes (4 mm in from each edge). Use the same
radius, plus 0.3 to 0.5 mm clearance, for the inside corners of an enclosure.

## Status

**v3.0: placed, not routed.** All tracks and vias were taken off for the v3.0 changes, so the board needs routing
again. **The Gerbers in `gerbers/` and `DRC.rpt` are still v2.3's**: don't order from them until the board has been
rerouted, DRC'd and re-plotted. After routing, refill the zones (**B**), run DRC and re-plot the Gerbers. The net
classes below set the track widths.

Changes from v2.3 (the board goes to v3.0, the same number as the firmware it needs):
- J5 (to the sound board) and J7 (INA228) swapped places on the right edge: J5 is now at the top, just under H1
  (pin 1 at 9.3 mm from the top edge instead of 20 mm), with J7 under it. J7's courtyard is trimmed to 1.5 mm. J7, J11 and J13 stand in one line, each with its number above
  and its name below. J5's label now reads EXPANSION, up its left side.
- **LED 3 (aux 1) is off the main board:** U1, F5, Q1, R10, R14 and J12 are gone (their numbers are left unused).
  LED 1 (U2, F5, Q1, R12, R15) now has the leftmost cell and LED 2 (U3, F6, Q2, R13, R16) the next, with their
  terminals (J16 LED 1, J17 LED 2) on the bottom edge. The "LED loops float" warning is printed inside each driver's outline. D4, LED 3's dim line, is now spare. LED 4 on the
  sound board is unchanged.
- The level shifter U4 stands in the freed third cell, with no outline, and its parts round it: U1 (5 V regulator) under
  F4 with C3 and C2 side by side below it, the SyRen 1 and SyRen 2 pull-ups R9 and R10 below. R8, R11 (I2C pull-ups), R14, R17, D2 and R20 stand
  in one column of full-size (10.16 mm) parts at R2's 5 mm row spacing, beside the right-edge headers.
  **The sound board's J1 socket has to move up by the same 10.7 mm to match** (see TODO), or the boards won't line
  up when plugged together.
- SyRen 2 (U4 gate 2) has its own Nano pin, D12, with its own idle pull-up (R10), instead of sharing D8 with SyRen 1.
  The two outputs can then be driven separately, which PWM motor controllers will need (they have no addressing).
- New J11 RC RX on the right edge beside U4: a one-wire multichannel receiver input (SBUS, iBUS,
  CRSF/ELRS, SRXL2) into D0, with R17 (1 k) in series and D2 (BAT85) clamping D0 to 3V3, so a receiver with a 5 V output can't harm the Nano. The
  receiver takes its power from the board's 5 V rail (U1).
  J11 has four pins: T, S, +, −. T is a telemetry output from A1 through R20 (1 k) to the receiver's RX pad, so a
  CRSF / ELRS receiver can send data (battery, speed) back to the radio. A 3-pin servo-style lead fits pins 2–4
  (S, +, −) for receivers without telemetry.
- New J9 I2C under J7: a second I2C header (GND, 3V3, SDA, SCL) for another add-on. Its 3V3 is J7's, through R14,
  so the two share R14's current limit (about 33 mA into a short); I2C sensors draw far less.
- F2 (wheel sensor) is now a T500mA TR5 in the same socket as the LED fuses, so it reliably blows before F3
  (MAIN 1 A) when the sensor cable shorts. F4's label reads EXPANSION 5 A (was SOUND 5 A).
- **New terminal layout.** Down the left edge, evenly spaced: J4 WHEEL SENSOR (with R1 and C1 standing beside it),
  J6 TEMP 1, J8 TEMP 2 (each with its resistors level with it), J10 RELAY and J12 E-STOP. K1 is turned 90° and
  centred in the space beside J10. Along the bottom edge, evenly spaced: J14 MOTOR 1, J15 MOTOR 2 (were SYREN 1 /
  SYREN 2, ready for other motor controllers), J16 LED 1, J17 LED 2, then U5 and J18 TRACK. In the relay group, D1 (flyback) and R18 are on the top row, with Q3 (relay driver)
  and R19 under them. The logo,
  "araTrain controller v3.0" and the licence are printed inside the Nano's outline (hidden once it's plugged in).
- **The board makes its own 5 V.** U1, a 3-pin switching regulator with a 7805 pinout (Recom R-78E5.0-0.5 or
  Traco TSR 1-2450, 0.5 A), runs from the fused 12 V (after F3, MAIN 1 A) and powers U4, J11's + pin and J9's 5V pin. C2
  (12 V in) and C3 (5 V out) are its capacitors, now 10 µF each; C3 also decouples U4. Before v3.0 all of this ran
  from SyRen 1's 5V terminal, so it stopped without a SyRen. J14 MOTOR 1 is now a 2-way terminal (S1, 0V), like J15:
  don't connect either SyRen's 5V terminal.
- New J13 DCC OUT on the right edge beside U4, under J11: the two sides of a DCC signal (A, B, GND) at 5 V logic,
  from A6 and A7 through U4's spare gates 3 and 4. It's for a DCC sound decoder such as a SoundTraxx Blunami. It
  is a logic-level signal: it needs an external H-bridge (booster), for example an L298N or BTS7960 module, powered
  at a track voltage the decoder accepts, to make the track-level DCC the decoder takes on its track inputs. U4 runs
  from the board's 5 V rail (U1).
- **TEMP 2 moved from D11 to A3.** D11 is the ESP32-S3's GPIO38, where the standard OneWire library fails to find a
  DS18B20 (TEMP 1 on D9, GPIO18, is fine). The firmware now uses the OneWireNg library, which works on D11 too, so this is
  belt and braces. Main firmware v3.0 reads TEMP 2 on A3 (GPIO4) to match; on a v2.x board, set it back to D11.
- **On-board DCC driver.** U5, an Adafruit DRV8871 breakout (3190), lies flat in the bottom-right corner, plugged
  into a 4-way female header (GND, VM, IN1, IN2) so it can be removed, with two M2.5 x 11 mm standoffs either side of the header (holes from Adafruit's own
  board file). IN1 and IN2 take the same DCC A and B as J13, from U4. Its VM comes from the fused 12 V through F7
  (2 A ATM, standing between R9 and R8), so a short on the track wires blows F7, not F3. Two single pins through
  the module's OUT pads, in single female sockets, hold its far edge down and carry the track pair to J18 TRACK (T1, T2, 5 mm terminal),
  for the decoder's track inputs. Don't fit the module's terminal blocks, and don't feed its own power terminal:
  that would bypass F7. J13 stays for an external booster instead.
- Main firmware v3.0 copies the SyRen stream to D12, so SyRen 2 works as before. Reading the RC input in firmware
  is still to come (TODO).

The schematic is written by a script and hasn't been through ERC. Run it if you change the schematic.

## Layout

- **Top edge:** J1 24V IN, F1 (24 V output fuse), J2 24V OUT and J3 12V IN, with the 12 V fuses F2 (wheel sensor, TR5),
  F3 (main board) and F4 (expansion) under them. The board title and a drawing of the app's loco sit right of J14.
- **Left edge, top to bottom:** J14 MOTOR 1, J15 MOTOR 2, J6 TEMP 1, J8 TEMP 2 and J4 WHEEL SENSOR. Each probe's
  resistors sit in an outline level with its terminal, and so do the wheel sensor's.
- **Middle:** three lamp-driver cells (AUX 1, REAR, FRONT), each with its fuse, LDD-350L, transistor, base resistor
  and pull-down. Under them, the relay driver (R19, R18, Q3) in one row, with K1 on the right.
- **Right:** the Nano (A1) with the level shifter (U4) below it. On the edge, top to bottom: J5 EXPANSION (to the sound board), J7 INA228,
  J9 I2C, J11 RC RX and J13 DCC OUT. Beside them, one column: R8 and R11 (I2C pull-ups), R14 (J7's 3V3), R17 and D2
  (RC input protection) and R20 (RC telemetry).
- **Bottom edge:** J12 E-STOP, J16 LED 1, J17 LED 2 and J10 RELAY. The licence sits in the bottom-left corner, between H3
  and J12.

Silkscreen: terminal names outside each block and pin labels inside; resistor and capacitor numbers inside the part
with the value centred above; transistor numbers top left with the type reading up on the right; all text at least
0.8 mm.

## Opening it

1. Open `araTrain_Controller.kicad_pro` in KiCad 10 (the board file is in KiCad 10 format).
2. The project ships its own libraries (`araTrain.kicad_sym` and `araTrain.pretty`), registered in its
   `sym-lib-table` and `fp-lib-table`, so you don't need to install anything.
3. **Schematic:** every pin carries a net label, and matching labels join pins. There are no drawn wires. If ERC
   flags labels as "not connected to anything", that's cosmetic: each label sits right on its pin end.
4. **PCB:** GND zones on both layers. Press **B** to refill them after any change, then run
   *Inspect › Design Rules Checker*.
5. If you run *Tools › Update PCB from Schematic*, tick **Re-link footprints to schematic symbols based on their
   reference designators**: the generated schematic links to the board by reference, not by KiCad's internal IDs,
   so without it KiCad may try to replace or delete parts.

## What's on the board

| Ref | Part | Connects to |
|---|---|---|
| A1 | Arduino Nano ESP32 on 2 × 15 female headers | USB faces the top edge |
| U4 | SN74AHCT125N in a DIP-14 socket | D8 → gate 1 → SyRen 1 S1, D12 → gate 2 → SyRen 2 S1, A6 / A7 → gates 3 / 4 → J13 DCC OUT A / B; VCC from the board's 5 V rail (U1) |
| U3, U2 | Mean Well LDD-350L (pin style) | U3 LED 2 (rear), U2 LED 1 (front); DIM pins switched by Q2, Q1 |
| F6, F5 | TR5 fuse, T500mA, in a Littelfuse 560-series socket (5.08 mm pitch) | One per LDD (F6 rear, F5 front), from +24V_IN to the driver's +Vin |
| Q2, Q1 | 2N3904 NPN (E-B-C, flat face to the front) | Q2 rear (D3), Q1 front (D2) |
| R13, R12, R16, R15 | 4.7 k, 100 k | Base resistors and base pull-downs for Q2, Q1 |
| K1, Q3, R19, R18, D1 | G5V-2 12 V relay, 2N3904, 100 k, 1 k, 1N4148 | Relay driver on D7 (HIGH = relay on) |
| R9, R10 | 10 k | D8 and D12 pull-ups so the SyRen 1 and SyRen 2 lines idle high during boot |
| R17, D2 | 1 k, BAT85 Schottky | RC receiver signal into D0: series resistor and clamp to 3V3 (band to the square pad) |
| R20 | 1 k | RC telemetry out (A1) to J11 T: limits the current if the line is shorted |
| R1, C1 | 10 k, 1 nF | Wheel (hall) sensor pull-up and filter on D6 |
| R3, R6 | 4.7 k | 1-Wire pull-ups for TEMP 1 and TEMP 2 |
| R2, R5 / R4, R7 | 100 Ω, 1/4 W | Series protection in TEMP 1 / TEMP 2's 3V3 / DQ lines |
| R14 | 100 Ω, 1/4 W | Series protection in the INA228 header's (J7) 3V3 |
| R8, R11 | 4.7 k | I²C pull-ups (leave out if the INA228 breakout already has them, as Adafruit's does) |
| U1 | Recom R-78E5.0-0.5 or Traco TSR 1-2450 (SIP-3, 7805 pinout) | 5 V, 0.5 A switching regulator from the fused 12 V: the board's 5 V rail (U4, J11, J9). No heatsink |
| C3, C2 | 10 µF 25 V radial MLCC, 5.08 mm | C2: U1 input and 12 V decoupling. C3: U1 output and U4 decoupling |
| F1 | 5 A mini blade (ATM) fuse in a Keystone 3568 holder | 24 V output (J2), fed from J1 |
| F3, F4 | 1 A, 5 A mini blade fuses in Keystone 3568 holders | From 12V IN: F3 main-board 12 V (Nano, relay coil, U1, and F2 after it), F4 the expansion header J5 (sound board) |
| F2 | TR5 fuse, T500mA, in a Littelfuse 560-series socket | Wheel sensor 12 V, after F3: a short on the sensor cable blows F2 before F3 |
| J1 | 24V IN | +24 V from the key isolator (before the contactor) through an off-board 7.5 A fuse, 16 AWG, and GND. Feeds the lamp fuses F5–F5 and F1 |
| J2 | 24V OUT | +24 V (through F1) and GND to the 24→12 V converter's input |
| J3 | 12V IN | From the 24→12 V converter. Splits into F3 and F4 (F2 follows F3) |
| J14 | MOTOR 1 | S1 and 0V of the SyRen 25. Don't connect its 5V terminal: the board makes its own 5 V |
| J15 | MOTOR 2 (optional) | S1 and 0V of a second SyRen set to address 129. Don't connect its 5V terminal |
| J6, J8 | TEMP 1, TEMP 2 | DS18B20 probes: 3V3, GND, DQ. TEMP 1 on D9, TEMP 2 on A3 (v3.0; was D11) |
| J7 | INA228 | GND, 3V3 (through R14), SDA, SCL to the INA228 breakout over a short 4-wire cable |
| J4 | WHEEL SENSOR | A3144E: +12 V, GND, OUT |
| J12 | E-STOP | E-stop NC contact 2 to D10 (IN, GND) |
| J17, J16 | LED 2 / LED 1 | +, − for LED drivers 2 and 1, for example two 1 W LEDs in series per channel. **These loops float: never join them to GND** |
| J10 | RELAY | K1 contacts: COM, NC, NO. Isolated, 2 A at 30 V DC max |
| J5 | EXPANSION | Right-angle 8-way header into the sound board (or another add-on): GND, GND, 12V, 12V, SDA, GND, SCL, GND |
| J13 | DCC OUT | 3-way 2.54 mm header: A, B (5 V logic, opposite levels), GND, to an external H-bridge's IN1, IN2 and GND. The H-bridge's outputs go to the DCC decoder's track inputs |
| J9 | I2C | Second I2C header for another add-on: GND, 3V3 (shared with J7, through R14), SDA, SCL, 5V (board 5 V rail: for example a PCA9615's line-side supply) |
| J11 | RC RX | 4-way 2.54 mm header: T (telemetry out from A1 through R20, to an ELRS / CRSF receiver's RX pad), S (to D0 through R17, from the receiver's SBUS / iBUS / CRSF / SRXL2 output or TX pad), + (the board's 5 V rail, U1), − (GND). A 3-pin servo-style lead fits pins 2–4 |

Pin mapping: D2 front, D3 rear, D4 aux 1, D6 wheel sensor, D7 relay, D8 SyRen 1, D12 SyRen 2 (v3.0), D0 RC receiver
in, A1 RC telemetry out (v3.0), A6 / A7 DCC out A / B (v3.0), D9 / A3 TEMP 1 / TEMP 2, D10 e-stop, A4 / A5 I²C. Main firmware v3.0 sends the SyRen stream on both D8 and
D12, so a v3.0 board needs firmware v3.0 or later to drive SyRen 2. D5 has no connection on this board: aux 2 is on the sound board, and the firmware sends
its level there over I²C. The firmware gives D5 to the SyRen serial port as its (unused) receive pin. For a second SyRen tick SyRen 2 on the app's Board build page (and set
`SYREN2_REVERSED` in the sketch if motor 2 faces the other way). Each lamp transistor pulls DIM low when its GPIO is high, so the firmware inverts the PWM.

Prefer a MOSFET? A 2N7000 (S-G-D) uses the same footprint and pin order. Change R13 and R12 to 100 Ω.

## Check before you order

- **Relay contacts: 2 A at 30 V DC maximum.** That suits signals, horns, small fans or a contactor coil, but not a
  motor or the 24 V traction supply. To switch something bigger, use this relay to drive a larger relay's coil.
- **LDD-350L footprint.** Taken from the datasheet's bottom-view drawing and mirrored for the top side. In top view,
  the top row reads 4 (−Vin), 3 (DIM), 1 (+Vin) left to right, and the bottom row reads 5 (−Vout), 6 (+Vout). Print
  the board at 1:1 and press a real LDD into the paper before ordering. The square pad is pin 1 (+Vin).
- **RC receiver voltage.** J11's + pin is the board's 5 V rail (U1, 0.5 A). Check your receiver runs on 5 V (most do) and draws
  well under 0.5 A along with anything on J9's 5V pin.
- **Nano ESP32.** Do the same 1:1 paper check for the header spacing (15.24 mm between rows).
- **Fuse holders (F1, F3, F4).** The footprint is for the Keystone 3568 (or the coloured 3568-10/-15/-20). Other makers'
  mini blade holders often use a different hole layout, so check one against a 1:1 print first.
- **Fuse sockets (F2, F6, F5).** The footprint is for Littelfuse 560-series TR5 sockets: 5.08 mm pitch, 1.0 mm holes,
  about 10 mm round. The 559 series looks the same but uses 7.18 mm pitch, so it won't fit. You can also solder a TR5
  fuse or a radial resettable fuse (PTC, 0.5 A hold, 30 V or more, 5.08 mm leads) straight in.
- **Pluggable terminals (v3.0).** Every edge connector is a 5.0 mm pitch right-angle pluggable header: Degson
  2EDGRC-5.0-02P-14-00A(H) / -03P- on the board, with a 2EDGK-5.0-02P-14-00A(H) / -03P- screw plug on the wires, so
  the board comes out without unscrewing anything. Pads are 2.6 mm with 1.4 mm holes for the 1 mm square pins. The
  plug opening faces the board edge. Phoenix MSTBA 2,5/2-G and 2,5/3-G headers with MSTB 2,5/..-ST plugs fit the same
  footprint (use the 5.0 mm parts, not the -5,08 ones).

## Routing

Net classes (*File › Board Setup › Net Classes*):

| Class | Width | Nets | Priority |
|---|---|---|---|
| Supply24V | 3.0 mm | +24V_IN (J1 to F1, F6 and F5), +24V_OUT (F1 to J2): up to 5 A | 0 |
| Supply12V | 3.5 mm | +12V_IN (J3 to F3, F4), +12V_OUT (F4 to J5): up to 5 A | 1 |
| Power | 1.0 mm | the lamp feeds and loops (`+24V*`, `LED_*`), relay contacts, +12V after F3, the DCC driver's supply after F7 (`+12V_DCC`) and track outputs (`DCC_TRK_*`), GND | 2 |

The supply classes need priority over Power, because Power's `+24V*` pattern also matches the 24 V supply nets.


- Keep at least 1 mm clearance between 24 V nets and 3.3 V logic.
- Keep each LED output pair (J17, J16 to the LDD pins 5 / 6) short and together, and off the GND pour. They float at
  up to about 21 V.
- Keep C2 close to U1's VIN pin and C3 close to U1's VOUT, with a short run from C3 to U4's VCC (pin 14).
- The motor current never passes through this board. The shunt, contactor and SyRen power stay on heavy wiring
  off-board.

## Files

- `araTrain_Controller.kicad_pro / .kicad_sch / .kicad_pcb`: the project
- `araTrain.kicad_sym`, `araTrain.pretty/`: the project's own symbols and footprints
- `BOM.csv`: bill of materials
- `board_silkscreen.png`: the silkscreen and pads as they print
- `assembled_preview.png`: both boards side by side
