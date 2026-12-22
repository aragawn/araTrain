# araTrain app (Android)

The araTrain driving app as an installable web app (PWA). Once installed it has its own home-screen icon,
opens full screen like any other app, and works with no phone signal at the track. It talks to the main
board over Bluetooth, using the same commands as the guide page.

Needs **Chrome on Android** (Android 6 or newer, Chrome 85 or newer). iPhones can't run it yet, because
Apple's browsers don't support Web Bluetooth.

## What's in it

- A **readouts bar** under the title on every screen: battery volts and charge on the left, speed on the right, with
  temperature probe 1 under the battery and probe 2 under the speed if you choose to show them. Connection messages
  appear in the strip under the rails on the Drive screen (just above the tabs on the other screens) for a few
  seconds, and stay, in amber, while a lost connection is being retried.
- **Drive** screen (fits the screen, no scrolling): STOP and brake side by side, direction, throttle, your light and output buttons, and sound.
  Notices (no sound module, low battery, e-stop) appear in the strip under the rails, so the screen never jumps.
- **Gauges** screen: speed, trip and total distance, wheel calibration, battery state of charge, volts, amps
  and watts.
- **Settings** screen:
  - **Board build**: its own page, opened from Settings (the phone's back button returns). The basic main board
    (SyRen 1 and LED driver 1) is always fitted. Tick the main board options you've fitted: LED drivers 2 and 3,
    SyRen 2, the relay, temperature probes 1 and 2, the Hall effect speed sensor, the INA228 voltage and current
    monitor, and the sound board connector. With the sound board connector ticked, a sound board list appears: the
    DAC output is always fitted, with LED driver 4 and the amplifier as options. What isn't fitted is hidden
    elsewhere: its output buttons, Follow direction (no forward and reverse buttons), speed and distance (no speed sensor), the Battery gauge and battery alerts (no INA228), and the sound
    controls (no sound board). Without the amplifier, Volume sets the DAC's line level.
  - **Drive screen buttons**: up to 8 buttons, each with your own name, linked to one board output
    (LED driver 1 to 4, or the relay), as a toggle (tap on, tap off), hold (on only while pressed) or, for an LED
    driver, on / flash / off (each tap steps on, flashing, off). A toggle or hold button on an LED driver can also
    "Flash when on". Flashing is done by the main board (firmware v1.6 or later) at once a second, so it keeps going
    if the phone drops out. The Follow direction buttons show "auto" while it's on.
  - **Temperature probes (optional)**: tick probe 1 and/or 2 on the Board build page if fitted (DS18B20 on TEMP 1 / TEMP 2).
    Each ticked probe is then set up in Settings: a label (Motor, Battery by default), an alert level, a choice to also
    cap the speed at 50% while it's hot, and a choice to also show it on the Drive screen (probe 1 on the left under the
    battery, probe 2 on the right under the speed, in the readouts bar). With the cap on the board enforces it and the alert is red; with it
    off the app just shows an amber alert. Readings always appear on the Gauges screen in °F or °C (set under Units).
  - **Bluetooth**: the locomotive's Bluetooth name (up to 20 letters, digits, spaces, - or _) and an optional
    6-digit PIN, saved on the main board (firmware v1.5 or later; connect first). The board restarts to use them, only
    while stopped, and the app reconnects. With a PIN the phone asks for it when pairing. After changing the PIN,
    remove the locomotive in the phone's own Bluetooth settings so it asks again. Forgotten PIN: send `reset ble` in
    the Arduino Serial Monitor (115200 baud) with the main board on USB.
  - **Follow direction**: choose a forward button and a reverse button (on two different LED drivers), such as
    Headlights and Tail lights. With Follow direction on, either button switches both, and only the one for the
    selected direction is lit: on the locomotive, on its button and in the Drive screen picture. Flip Forward /
    Reverse and they swap. The main board stores the pair of drivers (firmware v1.7 or later; older firmware always
    uses drivers 1 and 2), and from v1.8 it also swaps them when you change direction at a standstill.
  - **Units**: speed and distance in mph or km/h (also switchable on the Gauges screen), and temperature in °F or °C,
    each set on its own.
  - Volume, speed limit, lamp brightness, momentum, the command log, and app options.
- A **STOP** button in the top bar on the Gauges and Settings screens, so the train is always one tap from stopping.
- **Keeps the screen on** while connected (can be turned off in Settings).
- **Remembers your settings** and sends them to the train every time it connects. With firmware v1.5 or later the
  locomotive keeps them too: the speed limit, momentum, lamp brightness, volume, temperature limits and SyRen 2 apply
  from power-up, and the app's own settings (board build, buttons, probe labels, units) are stored on the board, so
  another phone picks them up on connect. Whichever copy was changed last wins.
- **Reconnects by itself** if the Bluetooth link drops, for about 40 seconds. The throttle goes back to zero
  first, so the train never sets off again after a reconnect: you drive away from zero.
- Buzzes when you press STOP and when the connection drops.
- **Demo mode** with a simulated train, for trying it out without the hardware.

Leaving or closing the app still stops the train: Android pauses the app's keep-alive, and the main board
stops the motor when it misses it.

## Put it online (free, with GitHub Pages)

Web Bluetooth and installing only work over **https**, so the app needs a web address. GitHub Pages is free:

1. In your araTrain GitHub repository, put the contents of this `app` folder in a folder called `docs`
   (or in the root of a separate repository).
2. On GitHub, go to **Settings → Pages**. Under "Build and deployment", choose **Deploy from a branch**,
   pick your main branch and the `/docs` folder, and save.
3. After a minute or two, GitHub shows the address, for example `https://yourname.github.io/araTrain/`.

Any other https web host works too: the app is just these files, with no server code.

## Install it on a phone

1. Open the address in **Chrome** on the Android phone.
2. Go to the **Settings** screen and tap **Install araTrain on this phone**, or use Chrome's menu (⋮) →
   **Add to Home screen** / **Install app**.
3. Open araTrain from the new home-screen icon. The first time you tap **Connect**, Chrome asks to use
   Bluetooth (and on older Android versions, location): allow it, then pick your loco from the list.

## Updates

When you put new files on the website, installed phones pick them up the next time the app opens with a
signal. Change the version on the `CACHE` line near the top of `sw.js` (`aratrain-1.5.0`) with each release, so the offline copy is replaced too.

## Files

| File | What it is |
|---|---|
| `index.html` | The app: screens, controls and the Bluetooth code |
| `manifest.webmanifest` | App name, icons, colours, portrait mode: what makes it installable |
| `sw.js` | Service worker: keeps an offline copy |
| `icon-*.png`, `apple-touch-icon.png`, `favicon-32.png` | App icons (the 512 maskable one is for Android's round and squircle icon shapes) |

`index.html` uses the same driving code as the guide page's controller, with the guide parts left out.

## Later: a Play Store app or an APK file

The same files can be wrapped into a real Android package (a "Trusted Web Activity") without rewriting
anything, using Google's free **Bubblewrap** tool or the **PWABuilder** website. That gives you an `.apk` to
share, or a bundle for Google Play (a one-off $25 developer account).
