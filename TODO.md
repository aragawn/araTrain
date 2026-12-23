# To do

## Next version

### Main board

1. Move the INA228 header (J8) above J5.

### Sound board

2. Add a DC-in screw terminal on the left edge, above J2, so the sound board can be powered on its own when it's
   cabled to the main board through J1 instead of plugged into J5. Placed there, the main board covers it when the
   boards are plugged together, so it can't be powered from both at once. Feed it into +12V_RAW (the same net as
   J2's 12 V pins, before L1), so the input filter and F1 still apply.
