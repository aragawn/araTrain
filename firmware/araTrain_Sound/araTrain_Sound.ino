/*
  araTrain Sound Module - firmware v0.20 (optional add-on)
  --------------------------------------------------------
  A second Arduino Nano ESP32 that listens on I2C (address 0x42) and plays
  mixed, multi-voice sound through an I2S DAC (PCM5102A) into an Adafruit MAX9744
  20 W stereo amplifier. The amplifier's volume is set over a second I2C bus
  (Wire1 on A0/A1, the sound Nano is its controller); its SHDN line on D2 keeps it
  silent until the audio is running, so there is no power-up pop. If no MAX9744
  answers, volume falls back to the digital mixer, as in v0.5.

  How it is split across the ESP32-S3's two cores (FreeRTOS tasks):
    - I2C callback  : copies each 3-byte command into a queue, nothing else
    - command task  : (core 0) applies commands to the voice table
    - audio task    : (core 1, high priority) mixes up to 8 voices into 256-sample
                      blocks and streams them to I2S; the DMA buffers set the pace
  The voice table is shared under a mutex held only for one block (~2 ms).

  It also drives the AUX 2 lamp (sound board v1.4): D3 -> 2N3904 -> the DIM pin of an
  LDD-350L. The main controller sends the target brightness (command 08); this board
  fades to it over about half a second with 500 Hz PWM, exactly as the main board does
  for its own lamps.

  Sounds are WAV files on a microSD card, loaded into the 8 MB PSRAM at boot:
    /sounds/engine.wav   engine loop (pitch and loudness follow speed)     clip 1
    /sounds/horn.wav     horn                                              clip 2
    /sounds/bell.wav     bell strike (loops while the bell is on)          clip 3
    /sounds/coupler.wav  coupler                                           clip 4
    /sounds/brake.wav    brake squeal (braking above 15%)                  clip 5
    /sounds/start.wav    engine start                                      clip 6
    /sounds/stop.wav     engine stop                                       clip 7
    /sounds/release.wav  brake release                                     clip 8
    /sounds/09.wav ... 32.wav  your own (app: S9..S32)
  v0.8: the named files above; the old numbered names (01.wav .. 08.wav) still work if the named one is missing.
  16-bit PCM, mono or stereo, any sample rate (resampled at load).
  Clips 1-5 have simple built-in fallbacks, so it makes sound without a card.

  Serial Monitor (115200): when it connects, a report of what the board found (SD card, each sound and
  where it came from, audio, MAX9744, main board); then a line for each sound played, the card going in
  or out, the amp or main board appearing or going quiet, and a status line every 10 s (v0.8).
  A card inserted after start-up is found within 10 s of the board going quiet, and its sounds are loaded.

  Board:     Arduino Nano ESP32. Tools > Pin Numbering > "By GPIO number (legacy)".
  Libraries: none beyond the ESP32 core (Wire, SD, SPI, I2S driver are built in).
  License:   MIT

  I2C protocol, master writes 3 bytes per command (several per transaction allowed):
    01 e 0   engine on/off            02 s 0   speed 0..100
    03 n 0   play clip n once         04 n b   loop clip n on/off (off = finish current pass)
    05 v 0   volume 0..30             06 0 0   stop all
    07 b 0   brake on/off (plays clip 5 if speed > 15, clip 8 on release)
    08 0 p   aux 2 lamp brightness 0..100 (0 = off), faded over about 0.5 s
    08 1 m   aux 2 lamp is a Mars light (1) / plain (0) (v0.20): it sweeps while lit
    09 c 0   let clip c trail off now (v0.13)
    0A d 0   bass: d = dB + 12, so 0..24 = -12..+12 dB (v0.14)
    0B c p   volume of clip c, 0..100 % (v0.14); up to 200 % since v0.18, a boost for quiet sounds such as the engine
  Master reads 4 bytes: A5, firmware version, flags (1 ready, 2 SD ok, 4 audio ok, 8 amp found,
  16 aux 2 lamp output), voices playing
*/

// Tools > Pin Numbering must be "By GPIO number (legacy)": with "By Arduino pin" the I2C pins can land on the USB lines.
#if defined(BOARD_HAS_PIN_REMAP) && !defined(BOARD_USES_HW_GPIO_NUMBERS)
#error "Set Tools > Pin Numbering > By GPIO number (legacy), then compile again."
#endif

#include <Wire.h>
#include <SPI.h>
#include <SD.h>
#include "driver/i2s.h"
#if __has_include("esp_arduino_version.h")
#include "esp_arduino_version.h"
#endif
#ifndef ESP_ARDUINO_VERSION_MAJOR
#define ESP_ARDUINO_VERSION_MAJOR 2
#endif

// ---------------- Pins ----------------
const int PIN_SDA      = A4;
const int PIN_SCL      = A5;
const int PIN_I2S_BCK  = D5;    // PCM5102A BCK
const int PIN_I2S_WS   = D6;    // PCM5102A LCK
const int PIN_I2S_DOUT = D7;    // PCM5102A DIN
const int PIN_SD_CS    = D10;   // microSD on SPI: D11 COPI, D12 CIPO, D13 SCK
const int PIN_AMP_SDA  = A0;    // MAX9744 I2C (Wire1, sound Nano is the controller), 4.7k pull-ups on the board
const int PIN_AMP_SCL  = A1;
const int PIN_AMP_SHDN = D2;    // MAX9744 SHDN: LOW = amplifier off, HIGH = on
const int PIN_AUX2     = D3;    // aux 2 lamp: HIGH = 2N3904 on = LDD DIM shorted = lamp dark (so the PWM is inverted)
const bool RGB_SWAP_GREEN_BLUE = false;   // a few early Nano ESP32 boards have the RGB LED's green and blue swapped

// ---------------- Settings ----------------
const uint8_t  I2C_ADDR    = 0x42;
const uint8_t  FW_VERSION  = 20;   // 0.10-0.12 were withdrawn
const uint8_t  AMP_ADDR    = 0x4B;   // Adafruit MAX9744 default (AD1 / AD2 jumpers open)
const float    AMP_DIGITAL_GAIN = 0.7f;   // mixer level when the amplifier does the volume (headroom for 8 voices)
const uint32_t SAMPLE_RATE = 32000;
const int      BLOCK       = 256;    // samples per mixing block (8 ms)
const int      MAX_VOICES  = 8;      // simultaneous one-shot / looping sounds (+ engine)
const int      MAX_CLIPS   = 32;

enum : uint8_t { SND_ENGINE = 0x01, SND_SPEED = 0x02, SND_PLAY = 0x03, SND_LOOP = 0x04,
                 SND_VOLUME = 0x05, SND_STOP_ALL = 0x06, SND_BRAKE = 0x07, SND_LAMP = 0x08,
                 SND_HUSH = 0x09, SND_BASS = 0x0A, SND_CLIPVOL = 0x0B };   // HUSH (v0.13): let a clip trail off (about a quarter of a second since v0.15); BASS, CLIPVOL (v0.14): see the protocol above
enum { CLIP_ENGINE = 1, CLIP_HORN = 2, CLIP_BELL = 3, CLIP_COUPLER = 4, CLIP_BRAKE = 5,
       CLIP_START = 6, CLIP_STOP = 7, CLIP_RELEASE = 8 };

struct Clip  { int16_t* data = nullptr; uint32_t len = 0; uint32_t loopStart = 0, loopEnd = 0; };   // v0.13: a held sound loops [loopStart, loopEnd)
struct Voice { bool active = false; uint8_t clip = 0; uint32_t pos = 0; bool loop = false; bool finish = false;
               float gain = 1, fade = 0; };   // v0.13: fade > 0 = trailing off: gain is multiplied by it every sample (SND_HUSH)
struct Cmd   { uint8_t c, a, b; };

Clip  clips[MAX_CLIPS + 1];
Voice voices[MAX_VOICES];
SemaphoreHandle_t voiceLock;
QueueHandle_t cmdQueue;

// engine state (touched by both tasks under voiceLock)
bool  engineOn = false;
float engineGain = 0, enginePos = 0, speedPct = 0, volumeGain = 0.4f;
bool  ampOk = false;                 // a MAX9744 answered on Wire1
SemaphoreHandle_t ampLock;           // v0.8: Wire1 is used by the command task and the watch task
int   volumeSet = 16;                // the app's volume 0..30, for the report and when the amp comes and goes

// MAX9744 volume: one byte, 0 (mute) .. 63 (loudest). App volume 0..30 maps to 0, then 14..42 (v0.18, below).
// v0.17: the volume slider (1..30) spread over amp levels AMP_MIN_LEVEL..AMP_MAX_LEVEL (of 63). The DAC's line
// level is far more than the amp needs at its top settings: on 12 V it clipped (crackled) above level 42
// (slider 24 on v0.17 was the loudest clean setting). v0.18: the top of the slider stops at 42.
// If yours still crackles at the top, lower AMP_MAX_LEVEL; on a higher supply (up to 14 V) it can go up.
const int AMP_MIN_LEVEL = 14, AMP_MAX_LEVEL = 42;
uint8_t ampLevel(int v) {
  v = constrain(v, 0, 30);
  return v == 0 ? 0 : AMP_MIN_LEVEL + ((v - 1) * (AMP_MAX_LEVEL - AMP_MIN_LEVEL) + 14) / 29;
}
bool ampWrite(uint8_t level) {
  Wire1.beginTransmission(AMP_ADDR);
  Wire1.write(level & 0x3F);
  return Wire1.endTransmission() == 0;
}
// v0.17: the amplifier is muted (volume 0) after AMP_IDLE_MS with nothing playing and the engine sound off, so
// its background hiss and buzz isn't heard while the train sits quiet. Any sound asked for turns it straight back on.
const unsigned long AMP_IDLE_MS = 3000;
volatile bool ampIdleMuted = false;
volatile unsigned long lastSoundAsk = 0;          // when a sound was last asked for (set under ampLock)
bool ampSet() {                                   // write the current level (or 0 while idle-muted); call with ampLock held
  return ampWrite(ampIdleMuted ? 0 : ampLevel(volumeSet));
}
bool  sdOk = false, audioOk = false;
volatile uint8_t voicesPlaying = 0;
// v0.14: a volume for each sound (0..1, set from the app through the main board) and a bass filter on the output
float clipGain[MAX_CLIPS + 1];             // all 1 at start-up (setup)
int   bassSet = 0;                         // dB, -12..+12
struct Biquad { float b0 = 1, b1 = 0, b2 = 0, a1 = 0, a2 = 0, pre = 1; } bassEq;   // pre: headroom when boosting
// v0.19: low shelf at 250 Hz (was 120 Hz, below what most train speakers reproduce, and below the horn's notes,
// so the slider seemed to do nothing)
const float BASS_HZ = 250.0f;
void setBass(int db) {                     // low shelf at BASS_HZ (call with voiceLock held)
  bassSet = constrain(db, -12, 12);
  Biquad q;
  if (bassSet != 0) {
    float A = powf(10, bassSet / 40.0f), w = TWO_PI * BASS_HZ / SAMPLE_RATE, cw = cosf(w);
    float al = sinf(w) / 2 * sqrtf(2.0f), sA = 2 * sqrtf(A) * al;
    float a0 = (A + 1) + (A - 1) * cw + sA;
    q.b0 = A * ((A + 1) - (A - 1) * cw + sA) / a0;
    q.b1 = 2 * A * ((A - 1) - (A + 1) * cw) / a0;
    q.b2 = A * ((A + 1) - (A - 1) * cw - sA) / a0;
    q.a1 = -2 * ((A - 1) + (A + 1) * cw) / a0;
    q.a2 = ((A + 1) + (A - 1) * cw - sA) / a0;
    if (bassSet > 0) q.pre = powf(10, -bassSet / 40.0f);   // give back half the boost so the amp isn't overdriven
  }
  bassEq = q;
}
volatile unsigned long lastI2cAt = 0;    // last time the main controller talked to us
volatile bool aux2Mars = false;          // v0.20: Mars light pattern while lit
volatile float aux2Target = 0;           // aux 2 lamp brightness the main controller asked for, 0..1
float aux2Level = 0;                     // current brightness, fades toward the target

// v0.20: Mars light, the same sweep as the main board's (a full flash and a weaker return flash each second,
// never fully dark)
float marsShape(uint32_t ms) {
  float p = (ms % 1000) / 1000.0f * 2.0f * (float)M_PI;
  float a = cosf(p), b = -a;
  a = a > 0 ? a * a * a : 0;
  b = b > 0 ? 0.45f * b * b * b : 0;
  return 0.12f + 0.88f * (a + b);
}

// ---------------- Aux 2 lamp (same PWM as the main board's lamps; works on ESP32 core 2.x and 3.x) ----------------
const uint32_t LAMP_PWM_HZ = 500;        // LDD-L DIM input accepts 100 Hz - 1 kHz
const uint8_t  LAMP_PWM_BITS = 10;       // duty 0..1023
const uint8_t  LAMP_CH = 4;              // LEDC channel (core 2.x only)

void aux2Write(float level) {            // level 0..1 = perceived brightness
  float lin = powf(level, 2.2f);         // gamma: equal steps look like equal brightness steps
  uint32_t off = (uint32_t)roundf((1.0f - lin) * 1023);   // inverted: HIGH = DIM shorted = dark
#if ESP_ARDUINO_VERSION_MAJOR >= 3
  ledcWrite(PIN_AUX2, off);
#else
  ledcWrite(LAMP_CH, off);
#endif
}

void aux2Setup() {
#if ESP_ARDUINO_VERSION_MAJOR >= 3
  ledcAttach(PIN_AUX2, LAMP_PWM_HZ, LAMP_PWM_BITS);
#else
  ledcSetup(LAMP_CH, LAMP_PWM_HZ, LAMP_PWM_BITS);
  ledcAttachPin(PIN_AUX2, LAMP_CH);
#endif
  aux2Write(0);                          // dark until the main controller asks for it
}
volatile unsigned long cmdFlashAt = 0;   // last command received

// ---------------- Clip loading ----------------
int16_t* allocSamples(uint32_t n) {
  int16_t* p = (int16_t*)ps_malloc(n * sizeof(int16_t));   // PSRAM
  if (!p) p = (int16_t*)malloc(n * sizeof(int16_t));        // fallback: internal RAM
  return p;
}

// v0.8: clips 1-8 by what they are; the numbered name (01.wav ...) is still tried if the named file is missing
const char* const CLIP_NAMES[9] = { nullptr, "engine", "horn", "bell", "coupler", "brake", "start", "stop", "release" };
char clipSrc[MAX_CLIPS + 1][24];         // v0.8: where each clip came from ("/sounds/horn.wav", "built-in") for the serial report
String clipName(int id) { if (id >= 1 && id <= 8) return CLIP_NAMES[id]; char b[12]; snprintf(b, sizeof b, "clip %02d", id); return b; }

bool loadWav(int id) {
  char path[24];
  File f;
  if (id >= 1 && id <= 8) {
    snprintf(path, sizeof(path), "/sounds/%s.wav", CLIP_NAMES[id]);
    f = SD.open(path);
  }
  if (!f) {
    snprintf(path, sizeof(path), "/sounds/%02d.wav", id);
    f = SD.open(path);
  }
  if (!f) return false;

  uint8_t hdr[12];
  if (f.read(hdr, 12) != 12 || memcmp(hdr, "RIFF", 4) || memcmp(hdr + 8, "WAVE", 4)) { f.close(); return false; }
  uint16_t fmt = 0, ch = 0, bits = 0; uint32_t rate = 0, dataLen = 0; bool haveData = false;
  while (f.available() >= 8) {                       // walk the RIFF chunks
    uint8_t c[8]; f.read(c, 8);
    uint32_t sz = c[4] | c[5] << 8 | c[6] << 16 | (uint32_t)c[7] << 24;
    if (!memcmp(c, "fmt ", 4)) {
      uint8_t b[16]; f.read(b, 16);
      fmt = b[0] | b[1] << 8; ch = b[2] | b[3] << 8;
      rate = b[4] | b[5] << 8 | b[6] << 16 | (uint32_t)b[7] << 24; bits = b[14] | b[15] << 8;
      if (sz > 16) f.seek(f.position() + sz - 16);
    } else if (!memcmp(c, "data", 4)) { dataLen = sz; haveData = true; break; }
    else f.seek(f.position() + sz + (sz & 1));
  }
  if (!haveData || fmt != 1 || bits != 16 || ch < 1 || ch > 2 || rate == 0) {
    Serial.printf("%s: need 16-bit PCM WAV\n", path); f.close(); return false;
  }
  uint32_t frames = dataLen / (2 * ch);
  int16_t* src = allocSamples(frames * ch);
  if (!src) { Serial.printf("%s: out of memory\n", path); f.close(); return false; }
  f.read((uint8_t*)src, frames * ch * 2);
  f.close();

  // mix to mono and resample to SAMPLE_RATE (linear interpolation)
  uint32_t outLen = (uint64_t)frames * SAMPLE_RATE / rate;
  int16_t* out = allocSamples(outLen);
  if (!out) { free(src); return false; }
  for (uint32_t i = 0; i < outLen; i++) {
    float sp = (float)i * rate / SAMPLE_RATE;
    uint32_t j = (uint32_t)sp; float fr = sp - j;
    uint32_t k = j + 1 < frames ? j + 1 : j;
    float a = ch == 2 ? (src[2 * j] + src[2 * j + 1]) * 0.5f : src[j];
    float b = ch == 2 ? (src[2 * k] + src[2 * k + 1]) * 0.5f : src[k];
    out[i] = (int16_t)(a + (b - a) * fr);
  }
  free(src);
  if (voiceLock) xSemaphoreTake(voiceLock, portMAX_DELAY);   // v0.8: a card can be inserted while sounds play
  for (int i = 0; i < MAX_VOICES; i++) if (voices[i].active && voices[i].clip == id) voices[i].active = false;
  int16_t* old = clips[id].data;
  clips[id].data = out; clips[id].len = outLen; clips[id].loopStart = 0; clips[id].loopEnd = outLen;
  if (voiceLock) xSemaphoreGive(voiceLock);
  if (old) free(old);
  strlcpy(clipSrc[id], path, sizeof clipSrc[id]);
  Serial.printf("  %-8s %s, %.1f s\n", clipName(id).c_str(), path, outLen / (float)SAMPLE_RATE);
  return true;
}

// Simple built-in sounds for clips 1-5 when the card has none
void synthFallback(int id) {
  uint32_t sr = SAMPLE_RATE, n;
  switch (id) {
    case CLIP_ENGINE: n = sr; break;             // exactly 1 s so it loops cleanly
    case CLIP_HORN:   n = sr * 16 / 10; break;   // v0.13: 50 ms attack, 1.4 s that loops seamlessly, 150 ms release
    case CLIP_BELL:   n = sr * 9 / 10; break;
    case CLIP_COUPLER:n = sr * 3 / 10; break;
    case CLIP_BRAKE:  n = sr * 12 / 10; break;
    default: return;
  }
  int16_t* d = allocSamples(n);
  if (!d) return;
  uint32_t seed = 1;
  for (uint32_t i = 0; i < n; i++) {
    float t = (float)i / sr, v = 0;
    seed = seed * 1664525u + 1013904223u;
    float noise = ((seed >> 9) / 4194304.0f) - 1.0f;
    switch (id) {
      case CLIP_ENGINE: {
        const float f[5] = { 40, 80, 120, 160, 240 };
        for (int h = 0; h < 5; h++) v += sinf(TWO_PI * f[h] * t) / (h + 1);
        v *= 0.25f * (0.7f + 0.3f * sinf(TWO_PI * 8 * t));
      } break;
      case CLIP_HORN: {
        // v0.13: three reedy tones built from odd harmonics (band-limited, so no aliasing crackle like the old
        // square waves). Each frequency fits a whole number of cycles in 1.4 s, so the held loop has no seam.
        const float f[3] = { 435 / 1.4f, 518 / 1.4f, 653 / 1.4f };   // about 311, 370 and 466 Hz
        for (int k = 0; k < 3; k++)
          for (int h = 1; h <= 7; h += 2) v += sinf(TWO_PI * fmodf(f[k] * h * t, 1.0f)) * 0.15f / h;   // fmodf keeps float precision late in the clip
        v *= fminf(1, t / 0.05f) * fminf(1, ((float)n / sr - t) / 0.15f);
      } break;
      case CLIP_BELL:
        v = (sinf(TWO_PI * 880 * t) * 0.5f + sinf(TWO_PI * 2093 * t) * 0.25f + sinf(TWO_PI * 3520 * t) * 0.12f) * expf(-t * 5);
        break;
      case CLIP_COUPLER: v = noise * expf(-t * 30) * 0.8f; break;
      case CLIP_BRAKE:
        v = (sinf(TWO_PI * 2600 * t) * 0.1f + noise * 0.05f) * fminf(1, t / 0.1f) * expf(-t * 1.5f);
        break;
    }
    d[i] = (int16_t)(constrain(v, -1.0f, 1.0f) * 32767);
  }
  clips[id].data = d; clips[id].len = n; clips[id].loopStart = 0; clips[id].loopEnd = n;
  if (id == CLIP_HORN) { clips[id].loopStart = sr * 5 / 100; clips[id].loopEnd = sr * 145 / 100; }
  strlcpy(clipSrc[id], "built-in", sizeof clipSrc[id]);
}

// ---------------- Voices (call with voiceLock held) ----------------
bool clipReady(int id) { return id >= 1 && id <= MAX_CLIPS && clips[id].data && clips[id].len; }

bool startVoice(int id, bool loop) {
  if (!clipReady(id)) return false;
  int slot = -1;
  // v0.13: pressing a sound again restarts it instead of stacking copies (stacked horns clipped and crackled)
  for (int i = 0; i < MAX_VOICES; i++) if (voices[i].active && voices[i].clip == id && !voices[i].loop) { slot = i; break; }
  if (slot < 0) for (int i = 0; i < MAX_VOICES; i++) if (!voices[i].active) { slot = i; break; }
  if (slot < 0) {                                      // all busy: replace the one furthest along
    uint32_t best = 0;
    for (int i = 0; i < MAX_VOICES; i++) if (!voices[i].loop && voices[i].pos >= best) { best = voices[i].pos; slot = i; }
    if (slot < 0) slot = 0;
  }
  Voice& v = voices[slot];             // field by field: works on older (C++11) ESP32 cores too
  v.active = true;
  v.clip = (uint8_t)id;
  v.pos = 0;
  v.loop = loop;
  v.finish = false;
  v.gain = 1; v.fade = 0;
  return true;
}

void setLoop(int id, bool on) {
  for (int i = 0; i < MAX_VOICES; i++)
    if (voices[i].active && voices[i].clip == id && voices[i].loop) {
      if (on) { voices[i].finish = false; voices[i].gain = 1; voices[i].fade = 0; return; }   // keep going
      voices[i].finish = true;                                                              // finish the current pass
    }
  if (on) startVoice(id, true);
}

// v0.8: one serial line for each sound the main board asks for (printed after the voice lock is released)
void reportPlay(int id, const char* how) {
  if (id < 1 || id > MAX_CLIPS) { Serial.printf("%s: no clip %d\n", how, id); return; }
  if (clipReady(id)) Serial.printf("%s %s  (%s, %.1f s)\n", how, clipName(id).c_str(), clipSrc[id], clips[id].len / (float)SAMPLE_RATE);
  else Serial.printf("%s %s  - nothing to play: no file on the card and no built-in sound\n", how, clipName(id).c_str());
}

void applyCommand(const Cmd& m) {
  if (m.c == SND_VOLUME) { volumeSet = constrain(m.a, 0, 30); Serial.printf("volume %d/30\n", volumeSet); }
  if (m.c == SND_BASS) Serial.printf("bass %+d dB\n", constrain((int)m.a - 12, -12, 12));
  if (m.c == SND_CLIPVOL && m.a >= 1 && m.a <= MAX_CLIPS) Serial.printf("%s volume %d%%\n", clipName(m.a).c_str(), constrain(m.b, 0, 200));
  // v0.17: a sound is about to start: wake the amplifier first (it was muted while the board was quiet)
  if (ampOk && ampIdleMuted && (m.c == SND_PLAY || (m.c == SND_LOOP && m.b) || (m.c == SND_ENGINE && m.a))) {
    xSemaphoreTake(ampLock, portMAX_DELAY);
    ampIdleMuted = false; ampSet();
    xSemaphoreGive(ampLock);
  }
  if (m.c == SND_PLAY || (m.c == SND_LOOP && m.b) || (m.c == SND_ENGINE && m.a)) lastSoundAsk = millis();
  if (m.c == SND_VOLUME && ampOk) {          // the amplifier does the volume; the mixer stays at a fixed level
    xSemaphoreTake(ampLock, portMAX_DELAY);
    bool ok = ampSet();
    xSemaphoreGive(ampLock);
    if (!ok) Serial.println("MAX9744 did not answer");
    return;
  }
  int rep[3]; const char* how[3]; int nrep = 0;     // what to report once the lock is released
  bool wasEngine = engineOn;
  xSemaphoreTake(voiceLock, portMAX_DELAY);
  switch (m.c) {
    case SND_ENGINE:
      if (m.a && !engineOn) { startVoice(CLIP_START, false); rep[nrep] = CLIP_START; how[nrep++] = "play"; }
      if (!m.a && engineOn) { startVoice(CLIP_STOP, false);  rep[nrep] = CLIP_STOP;  how[nrep++] = "play"; }
      engineOn = m.a;
      break;
    case SND_SPEED:  speedPct = constrain(m.a, 0, 100); break;
    case SND_PLAY:   startVoice(m.a, false); rep[nrep] = m.a; how[nrep++] = "play"; break;
    case SND_LOOP:   setLoop(m.a, m.b); rep[nrep] = m.a; how[nrep++] = m.b ? "loop" : "stop looping"; break;
    case SND_HUSH:                     // v0.13: trail this clip off, like a horn dying away. v0.15: quicker, 35 ms time constant,
                                       // silent after about 0.25 s. Loop on again (the horn pressed again) cancels it: setLoop()
      for (int i = 0; i < MAX_VOICES; i++)
        if (voices[i].active && voices[i].clip == m.a) voices[i].fade = expf(-1.0f / (SAMPLE_RATE * 0.035f));
      break;
    case SND_VOLUME: volumeGain = powf(constrain(m.a, 0, 30) / 30.0f, 1.5f); break;
    case SND_BASS:   setBass((int)m.a - 12); break;                                       // v0.14
    case SND_CLIPVOL: if (m.a >= 1 && m.a <= MAX_CLIPS) clipGain[m.a] = powf(constrain(m.b, 0, 200) / 100.0f, 1.5f); break;   // v0.18: up to 200 % (x2.8)
    case SND_STOP_ALL:
      for (int i = 0; i < MAX_VOICES; i++) voices[i].active = false;
      engineOn = false;
      break;
    case SND_BRAKE:
      if (m.a && speedPct > 15) { startVoice(CLIP_BRAKE, false); rep[nrep] = CLIP_BRAKE; how[nrep++] = "play"; }
      if (!m.a) { startVoice(CLIP_RELEASE, false); rep[nrep] = CLIP_RELEASE; how[nrep++] = "play"; }
      break;
    case SND_LAMP:
      if (m.a == 0) aux2Target = constrain(m.b, 0, 100) / 100.0f;
      if (m.a == 1) aux2Mars = (m.b == 1);
      break;
  }
  xSemaphoreGive(voiceLock);
  if (m.c == SND_ENGINE && (bool)m.a != wasEngine) Serial.printf("engine sound %s\n", m.a ? "on" : "off");
  if (m.c == SND_STOP_ALL) Serial.println("stop all sounds");
  if (m.c == SND_HUSH) Serial.printf("stop %s\n", clipName(m.a).c_str());
  if (m.c == SND_LAMP && m.a == 0) Serial.printf("aux 2 lamp %d%%\n", constrain(m.b, 0, 100));
  if (m.c == SND_LAMP && m.a == 1) Serial.printf("aux 2 Mars light %s\n", m.b == 1 ? "on" : "off");
  for (int i = 0; i < nrep; i++) reportPlay(rep[i], how[i]);
}

// ---------------- I2C (runs in the I2C driver's context: keep it tiny) ----------------
void onReceive(int len) {
  uint8_t b[3]; int i = 0;
  while (Wire.available()) {
    b[i++] = Wire.read();
    if (i == 3) {
      Cmd m = { b[0], b[1], b[2] }; xQueueSend(cmdQueue, &m, 0); i = 0;
      if (m.c != SND_SPEED) cmdFlashAt = millis();   // speed updates are too frequent to flash for
    }
  }
  lastI2cAt = millis();
}

void onRequest() {
  uint8_t flags = 1 | (sdOk ? 2 : 0) | (audioOk ? 4 : 0) | (ampOk ? 8 : 0) | 16;
  uint8_t s[4] = { 0xA5, FW_VERSION, flags, voicesPlaying };
  Wire.write(s, 4);
  lastI2cAt = millis();
}

// ---------------- v0.8: serial report of what the board detects ----------------
int clipsFromCard() { int n = 0; for (int i = 1; i <= MAX_CLIPS; i++) if (clipReady(i) && clipSrc[i][0] == '/') n++; return n; }

void reportSd() {
  if (!sdOk) { Serial.println("SD card: not found - no card in the reader, or the reader isn't wired (CS D10, DI D11, DO D12, CLK D13)"); return; }
  uint8_t t = SD.cardType();
  Serial.printf("SD card: %s, %llu MB, %s, %d sound%s loaded from it\n",
                t == CARD_MMC ? "MMC" : t == CARD_SD ? "SD" : t == CARD_SDHC ? "SDHC/SDXC" : "unknown type",
                SD.cardSize() / (1024ULL * 1024ULL), SD.exists("/sounds") ? "/sounds found" : "no /sounds folder",
                clipsFromCard(), clipsFromCard() == 1 ? "" : "s");
}

void reportClips() {
  for (int id = 1; id <= 8; id++)
    Serial.printf("  %-8s %s\n", clipName(id).c_str(), clipReady(id) ? clipSrc[id] : "none (no file, no built-in)");
  for (int id = 9; id <= MAX_CLIPS; id++)
    if (clipReady(id)) Serial.printf("  %-8s %s\n", clipName(id).c_str(), clipSrc[id]);
}

void reportAll() {
  Serial.printf("\naraTrain Sound firmware v0.%d\n", FW_VERSION);
  reportSd();
  reportClips();
  Serial.printf("Audio (PCM5102A on I2S): %s\n", audioOk ? "running" : "failed to start");
  Serial.printf("MAX9744 amplifier: %s\n", ampOk ? "found" : "not found on A0 / A1 - using digital volume");
  unsigned long ago = millis() - lastI2cAt;
  if (lastI2cAt && ago < 5000) Serial.printf("Main board: connected (I2C address 0x%02X)\n", I2C_ADDR);
  else Serial.printf("Main board: not heard from%s (listening on I2C address 0x%02X)\n", lastI2cAt ? " lately" : " yet", I2C_ADDR);
}

// v0.9: start the card, at the normal 4 MHz and then, if that fails, at 1 MHz (long wires, slow cards)
bool sdTryBegin() {
  if (SD.begin(PIN_SD_CS)) return true;
  SD.end();
  if (SD.begin(PIN_SD_CS, SPI, 1000000)) { Serial.println("SD card: working at 1 MHz"); return true; }
  SD.end();
  return false;
}

// v0.9: is the card still there? Read its first sector. (v0.8 asked SD.exists("/"), which can be false
// on the ESP32 with a card in, so a working card was reported as removed 3 s after start-up.)
bool sdStillThere() {
  static uint8_t sector[512];
  return SD.cardType() != CARD_NONE && SD.readRAW(sector, 0);
}

void loadCard() {
  for (int id = 1; id <= MAX_CLIPS; id++) loadWav(id);
}

// Watches the card, the amplifier, the main board and the Serial Monitor. Low priority, on core 0, so the
// slow parts (trying the card) never hold up the sound or the aux 2 lamp.
void watchTask(void*) {
  bool mainWas = false, serialWas = false;
  unsigned long lastSd = 0, lastAmp = 0, lastBeat = 0;
  for (;;) {
    unsigned long now = millis();
    // the Serial Monitor just connected: everything it missed at start-up
    bool ser = (bool)Serial;
    if (ser && !serialWas) { reportAll(); lastBeat = now; }
    serialWas = ser;
    // main board
    bool mainNow = lastI2cAt && now - lastI2cAt < 5000;   // the main board checks on us every 2 s
    if (mainNow != mainWas) Serial.println(mainNow ? "Main board connected" : "Main board silent for 5 s (disconnected or switched off)");
    mainWas = mainNow;
    // SD card: try for one when there is none; check it is still there when there is. v0.16: only while the
    // board is quiet (no sound playing, engine sound off), and every 10 s instead of 3. Each check reads the card,
    // and its current bursts on the 3.3 V supply came through the amplifier as a crackle every 3 s. The sounds
    // are all in memory, so the card isn't needed while they play.
    bool quiet = voicesPlaying == 0 && !engineOn;
    // v0.17: mute the amplifier once the board has been quiet for AMP_IDLE_MS
    static unsigned long quietSince = 0;
    if (!quiet) quietSince = now;
    if (ampOk && !ampIdleMuted && quiet && now - quietSince >= AMP_IDLE_MS) {
      xSemaphoreTake(ampLock, portMAX_DELAY);
      if (millis() - lastSoundAsk >= AMP_IDLE_MS) { ampIdleMuted = true; ampSet(); }   // nothing asked for meanwhile
      xSemaphoreGive(ampLock);
    } else if (ampOk && ampIdleMuted && !quiet) {                  // backstop: something is playing, so un-mute
      xSemaphoreTake(ampLock, portMAX_DELAY);
      ampIdleMuted = false; ampSet();
      xSemaphoreGive(ampLock);
    }
    if (quiet && now - lastSd >= 10000) {
      lastSd = now;
      if (!sdOk) {
        if (sdTryBegin()) { sdOk = true; Serial.println("SD card inserted - loading sounds"); loadCard(); reportSd(); }
      } else if (!sdStillThere()) {
        sdOk = false; SD.end();
        Serial.println("SD card removed - the sounds already loaded keep playing until restart");
      }
    }
    // amplifier: look for it again every 5 s if it wasn't there; notice if it stops answering
    if (now - lastAmp >= 5000) {
      lastAmp = now;
      xSemaphoreTake(ampLock, portMAX_DELAY);
      bool ok = ampSet();
      xSemaphoreGive(ampLock);
      if (ok != ampOk) {
        xSemaphoreTake(voiceLock, portMAX_DELAY);
        ampOk = ok; volumeGain = ok ? AMP_DIGITAL_GAIN : powf(volumeSet / 30.0f, 1.5f);
        xSemaphoreGive(voiceLock);
        Serial.println(ok ? "MAX9744 amplifier found" : "MAX9744 amplifier stopped answering - using digital volume");
      }
    }
    // a short status line every 10 s while the Serial Monitor is open
    if (ser && now - lastBeat >= 10000) {
      lastBeat = now;
      Serial.printf("[%lu s] main board %s, SD %s, amp %s, engine %s %.0f%%, volume %d/30, bass %+d dB, sounds playing %d\n",
                    now / 1000, mainNow ? "connected" : "silent", sdOk ? "ok" : "none", ampOk ? "found" : "none",
                    engineOn ? "on" : "off", speedPct, volumeSet, bassSet, voicesPlaying);
    }
    vTaskDelay(pdMS_TO_TICKS(200));
  }
}

// ---------------- Tasks ----------------
void commandTask(void*) {
  Cmd m;
  for (;;) if (xQueueReceive(cmdQueue, &m, portMAX_DELAY) == pdTRUE) applyCommand(m);
}

void audioTask(void*) {
  static float   mix[BLOCK];
  static int16_t out[BLOCK * 2];
  for (;;) {
    memset(mix, 0, sizeof(mix));
    xSemaphoreTake(voiceLock, portMAX_DELAY);

    // engine: fades in/out, pitch 0.85x..1.6x and loudness follow speed
    float g0 = engineGain, g1 = g0 + ((engineOn ? 1.0f : 0.0f) - g0) * 0.04f;
    engineGain = g1;
    if (clipReady(CLIP_ENGINE) && (g0 > 0.001f || g1 > 0.001f)) {
      const Clip& c = clips[CLIP_ENGINE];
      float rate = 0.85f + speedPct / 100.0f * 0.75f;
      float loud = (0.55f + 0.45f * speedPct / 100.0f) * clipGain[CLIP_ENGINE];
      for (int i = 0; i < BLOCK; i++) {
        uint32_t j = (uint32_t)enginePos; float fr = enginePos - j;
        float a = c.data[j % c.len], b = c.data[(j + 1) % c.len];
        float g = g0 + (g1 - g0) * i / BLOCK;
        mix[i] += (a + (b - a) * fr) / 32768.0f * g * loud;
        enginePos += rate;
        if (enginePos >= c.len) enginePos -= c.len;
      }
    }

    // one-shot and looping voices
    uint8_t playing = 0;
    for (int v = 0; v < MAX_VOICES; v++) {
      Voice& vc = voices[v];
      if (!vc.active) continue;
      const Clip& c = clips[vc.clip];
      const float cg = clipGain[vc.clip];
      for (int i = 0; i < BLOCK; i++) {
        bool looping = vc.loop && !vc.finish;
        if (vc.pos >= (looping && c.loopEnd ? c.loopEnd : c.len)) {
          if (looping) vc.pos = c.loopStart;
          else { vc.active = false; break; }
        }
        mix[i] += c.data[vc.pos++] / 32768.0f * vc.gain * cg;
        if (vc.fade > 0 && (vc.gain *= vc.fade) < 0.001f) { vc.active = false; break; }
      }
      if (vc.active) playing++;
    }
    voicesPlaying = playing;
    float vol = volumeGain;
    const Biquad q = bassEq;
    xSemaphoreGive(voiceLock);

    static float x1 = 0, x2 = 0, y1 = 0, y2 = 0;      // bass filter state
    for (int i = 0; i < BLOCK; i++) {
      float x = mix[i] * q.pre;
      float y = q.b0 * x + q.b1 * x1 + q.b2 * x2 - q.a1 * y1 - q.a2 * y2;
      x2 = x1; x1 = x; y2 = y1; y1 = y;
      float s = y * vol;
      // v0.13: soft limit instead of a hard clip, so several loud sounds together don't crackle
      float a = fabsf(s);
      if (a > 0.8f) s = copysignf(0.8f + 0.2f * tanhf((a - 0.8f) / 0.2f), s);
      out[2 * i] = out[2 * i + 1] = (int16_t)(s * 32767);
    }
    size_t written;
    i2s_write(I2S_NUM_0, out, sizeof(out), &written, portMAX_DELAY);   // blocks: sets the pace
  }
}

// ---------------- Setup ----------------
bool startI2S() {
  i2s_config_t cfg = {};
  cfg.mode = (i2s_mode_t)(I2S_MODE_MASTER | I2S_MODE_TX);
  cfg.sample_rate = SAMPLE_RATE;
  cfg.bits_per_sample = I2S_BITS_PER_SAMPLE_16BIT;
  cfg.channel_format = I2S_CHANNEL_FMT_RIGHT_LEFT;
  cfg.communication_format = I2S_COMM_FORMAT_STAND_I2S;
  cfg.dma_buf_count = 6;
  cfg.dma_buf_len = BLOCK;
  cfg.tx_desc_auto_clear = true;          // silence, not a buzz, if mixing ever falls behind
  if (i2s_driver_install(I2S_NUM_0, &cfg, 0, nullptr) != ESP_OK) return false;
  i2s_pin_config_t pins = {};
  pins.mck_io_num = I2S_PIN_NO_CHANGE;    // PCM5102A makes its own clock (tie its SCK pin to GND)
  pins.bck_io_num = PIN_I2S_BCK;
  pins.ws_io_num = PIN_I2S_WS;
  pins.data_out_num = PIN_I2S_DOUT;
  pins.data_in_num = I2S_PIN_NO_CHANGE;
  return i2s_set_pin(I2S_NUM_0, &pins) == ESP_OK;
}

// ---------------- Status LED (RGB LED on the Nano itself) ----------------
//   green slow blink   waiting for the main controller (nothing heard on I2C for 3 s)
//   green steady       talking to the main controller
//   amber instead of green: no SD card, playing the built-in sounds only
//   red fast blink     audio output (I2S) failed to start: no sound possible
//   blue flash         a command arrived from the main controller
// The yellow L LED is the SD card's clock pin (D13) on this board, so it isn't used for status.
void rgbSet(bool r, bool g, bool b) {
  if (RGB_SWAP_GREEN_BLUE) { bool t = g; g = b; b = t; }
  digitalWrite(LED_RED, r ? LOW : HIGH);     // lit when LOW
  digitalWrite(LED_GREEN, g ? LOW : HIGH);
  digitalWrite(LED_BLUE, b ? LOW : HIGH);
}

void updateStatusLed() {
  unsigned long now = millis();
  bool r = false, g = false, b = false;
  if (!audioOk) r = (now / 125) % 2;
  else {
    bool linked = lastI2cAt && now - lastI2cAt < 3000;
    bool on = linked || (now / 1000) % 2;
    if (on) { g = true; r = !sdOk; }          // amber = red + green
    if (now - cmdFlashAt < 60) { r = false; g = false; b = true; }
  }
  rgbSet(r, g, b);
}

void setup() {
  aux2Setup();                                                      // first thing: aux 2 lamp dark (it is ON while DIM is open)
  digitalWrite(PIN_AMP_SHDN, LOW); pinMode(PIN_AMP_SHDN, OUTPUT);   // amplifier off until the audio is running
  pinMode(LED_RED, OUTPUT); pinMode(LED_GREEN, OUTPUT); pinMode(LED_BLUE, OUTPUT);
  rgbSet(false, false, false);
  Serial.begin(115200);
  delay(300);
  Serial.printf("araTrain Sound v0.%d, PSRAM free: %u KB\n", FW_VERSION, ESP.getFreePsram() / 1024);

  sdOk = sdTryBegin();
  if (sdOk) { Serial.println("SD card found - loading sounds"); loadCard(); }
  else Serial.println("No SD card - using built-in sounds");
  for (int id = CLIP_ENGINE; id <= CLIP_BRAKE; id++) if (!clipReady(id)) synthFallback(id);

  voiceLock = xSemaphoreCreateMutex();
  ampLock = xSemaphoreCreateMutex();
  for (int i = 0; i <= MAX_CLIPS; i++) clipGain[i] = 1;   // v0.14: every sound at full volume until the main board says otherwise
  cmdQueue = xQueueCreate(64, sizeof(Cmd));
  audioOk = startI2S();
  Serial.println(audioOk ? "I2S audio ready" : "I2S failed to start");

  xTaskCreatePinnedToCore(audioTask,   "audio", 6144, nullptr, 10, nullptr, 1);

  // MAX9744 amplifier on its own I2C bus: set the starting volume, then switch it on
  Wire1.begin(PIN_AMP_SDA, PIN_AMP_SCL, 100000);
  ampOk = ampWrite(ampLevel(volumeSet));
  if (ampOk) volumeGain = AMP_DIGITAL_GAIN;
  delay(50);                                  // let the I2S stream settle before the amp wakes
  digitalWrite(PIN_AMP_SHDN, HIGH);
  Serial.println(ampOk ? "MAX9744 amplifier found" : "No MAX9744 on A0/A1 - using digital volume");

  xTaskCreatePinnedToCore(commandTask, "cmds",  4096, nullptr, 5,  nullptr, 0);

  Wire.onReceive(onReceive);
  Wire.onRequest(onRequest);
  Wire.begin(I2C_ADDR, PIN_SDA, PIN_SCL, 100000);
  Serial.printf("Listening on I2C address 0x%02X\n", I2C_ADDR);
  xTaskCreatePinnedToCore(watchTask, "watch", 4096, nullptr, 1, nullptr, 0);   // v0.8: serial report, card and amp watch
}

void loop() {
  updateStatusLed();                 // all the sound work happens in the tasks
  float t = aux2Target;              // aux 2 lamp: full change in about half a second
  if (t != aux2Level) aux2Level += constrain(t - aux2Level, -0.04f, 0.04f);
  aux2Write(aux2Mars ? aux2Level * marsShape(millis()) : aux2Level);
  vTaskDelay(pdMS_TO_TICKS(20));
}
