# To do

## Next version

### Sound board

1. Move J1 (FROM MAIN BOARD) up 10.7 mm, from pin 1 at y = 20 mm to y = 9.3 mm, to match the main board v3.0's J5,
   which moved up to the top of the right edge (swapped with the INA228 header). Check what J1's new place collides
   with on the sound board, and the enclosure: the boxes' join and the end panel's hood over J5's pins move with it.
2. Add a DC-in screw terminal on the left edge, above J2, so the sound board can be powered on its own when it's
   cabled to the main board through J1 instead of plugged into J5. Placed there, the main board covers it when the
   boards are plugged together, so it can't be powered from both at once. Feed it into +12V_RAW (the same net as
   J2's 12 V pins, before L1), so the input filter and F1 still apply.
2a. Decouple the microSD card's supply, right beside M1:
   - 100 nF and 10 uF from M1 pin 2 (the breakout's 3V, its regulator output that feeds the card) to M1 pin 3
     (GND). Pin 2 is unconnected today. Without the 100 nF the card browned out during start-up (ACMD41 stopped
     answering after about 56 ms) and never mounted; a 100 nF fitted by hand across 3V and GND fixed it. The
     10 uF covers the larger current spikes when the card starts up and writes.
   - 10 uF from M1 pin 1 (the breakout's input, +3V3_S from the sound Nano) to GND. +3V3_S also feeds the DAC's
     VIN (M2 pin 6), so this steadies the DAC's supply too, for now, without separate capacitors at M2.
2b. Let the DAC work without the amplifier: M2's GND only reaches ground through the MAX9744's AGND pin, so with
   no amp fitted the DAC has no ground and stays silent. Add a solder jumper (or 0 Ω link) from AGND to GND beside
   M2, closed when the amp isn't fitted and open when it is (to keep one ground point). Also print "back
   jumpers: 1L 2L 3H 4L" beside M2 on the silkscreen.
2c. Carry the audio from the DAC to the amplifier on the board, instead of a 3.5 mm cable, through the module's
   second header. The purple GY-PCM5102A has a 9-pin row along its long edge (schematic and layout:
   github.com/Giuseppe499/KiCad-GY-PCM5102A, an open-source recreation of the module): FLT, DEMP, XSMT, FMT,
   A3V3, G, R, G, L, at 2.54 mm. With the module fitted as on the board (6-pin header on the right, SCK at the
   bottom), the row runs along the module's bottom edge, 0.84 mm below SCK, with FLT 6.46 mm left of SCK and L
   26.78 mm left of it (SCK to L measured 26.4 mm on a real module, a close match). In M2's footprint
   coordinates (SCK = pad 1 at 0,0), the row's pins sit at y = +0.84, x = -6.46, -9.00, -11.54, -14.08,
   -16.62, -19.16, -21.70, -24.24, -26.78. Add a 1x9 female socket there (the module gets a 9-pin header
   soldered pointing down, like its main header), and wire:
   - L (pin 9) to M3 pin 2 (LIN), R (pin 7) to M3 pin 1 (RIN): short, side by side, away from the I2S lines and
     the 12 V input. RIN and LIN are on the amp's socket but unconnected today.
   - G (pins 6 and 8) to AGND, with M2's existing AGND track to the amp.
   - XSMT (pin 3): see 2d. FLT, DEMP, FMT and A3V3 left unconnected (set by the back jumpers).
   The L and R pins carry the same signal as the jack (470 ohm and 2.2 uF on the module), fine for the amp.
   Check against 2b: G on the board may give the DAC its ground that way. Before ordering, print the footprint
   1:1 and lay the module on it. As with any board edit, all tracks and vias are taken off for rerouting.
2d. Put the DAC's soft mute under firmware control. Today XSMT is tied high on the module by back jumper 3H, so
   the DAC is always un-muted, and any start-up or reset glitch reaches the speaker (a squeak once needed a reset
   to clear). Leave jumper 3 fully open (its middle pad is XSMT, H ties it to 3.3 V, L to ground) and wire XSMT,
   pin 3 of the 9-pin row from 2c, to a free sound Nano pin: D4 (Nano pin 24), beside D2 (AMP_SHDN) and D3.
   Other free pins: D8, D9, A2, A3, A6, A7. Add a 10 kohm pull-down on it, so the DAC stays muted while the Nano
   boots or is unplugged. The silkscreen note from 2b then reads "back jumpers: 1L 2L 3 open 4L".
   Firmware: hold XSMT low at start-up until I2S is running and the card's sounds are loaded, then raise it
   (the PCM5102A ramps the volume up and down itself); drop it again before a reset, while the card is reloaded,
   and when nothing has played for a while. Report it in the serial status line.

### Firmware, app and main board

Main board v3.0 is done: J5 and J8 swapped (J5 now at the top of the right edge), SyRen 2 on its own pin (D12), and an RC receiver input (J16 RC RX on D0) and a DCC output (J17
DCC OUT on A6 / A7, through U4's spare gates).
Firmware v3.0 sends the SyRen stream on both D8 and D12. The board also makes its own 5 V now (U5),
so J16, J17 and the level shifter work without a SyRen.

3. Add support for PWM motor controllers, as well as the SyRen (packetized serial). The board side is done in v3.0
   (SyRen 2 on D12, its own line); the firmware still drives both pins from one serial stream.
4. Read the RC receiver on J16 (D0, board v3.0): SBUS (100000 baud, 8E2, inverted), iBUS, CRSF/ELRS or SRXL2,
   chosen in the app. For CRSF/ELRS, send telemetry back to the radio on J16's T pin (A1, board v3.0): battery
   voltage, current and speed. Map channels to throttle, direction, brake, lights and sounds, with a failsafe stop when the
   signal is lost, and keep every app feature working alongside it.
5. DCC output on J17 (A6 / A7, board v3.0) for a DCC sound decoder such as a Blunami: generate the DCC signal (A and
   B at opposite levels, 58 us half-bits for a 1, 100 us for a 0) from a hardware timer, with packets built between
   transmissions so none is sent half-changed. Send speed and direction from the throttle, and functions from the
   app's buttons (horn, bell, lights, sounds), with a setting for the decoder's address and the function mapping.
   Hold both outputs low until the firmware starts sending. Needs an external H-bridge at track voltage.
7. WiThrottle over Wi-Fi (firmware v3.1, app v1.24): written but not yet compiled or tested on a board. Check that
   it builds with the Arduino ESP32 core 3.x (and 2.x), that Bluetooth and Wi-Fi run together without upsetting the
   keep-alive, and with a WiTcontroller: it finds the server by mDNS, acquires the loco, and speed, direction, the
   functions (F0-F10) and its emergency stop work. Then test each failsafe with the wheels off the ground: switch
   the handset off while moving, walk out of range, and take control back from the phone.
6. Main board v3.0 has no LED 3 (aux 1): the main board drives LED 1 and LED 2, the sound board LED 4. Remove or remap
   LED 3 in the firmware and app (its D4 output is unconnected on v3.0), or let the app hide it for a v3.0 board.
8. Filter the 12 V supply to the DCC driver (U5, DRV8871) on the main board, so its switching noise stays off the
   board's +12V rail (the Nano, the 5 V regulator, the relay) and the rail's noise stays off the track. Between F7 and
   U5's VM (net +12V_DCC), add an LC filter like the expansion board's input: a series inductor or ferrite rated
   above F7's 2 A (for example 1 uH, 3 A or more), then a bulk electrolytic (for example 470 uF 25 V) and a 100 nF
   ceramic right at U5's VM and GND pins. Check the space around F7 and U5, and add the parts to the BOM and to
   option 14 in the build-options picture. As with any board edit, all tracks and vias are taken off for rerouting.
