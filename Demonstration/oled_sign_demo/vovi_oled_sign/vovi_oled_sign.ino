// VoVi OLED sign demo: loops the VoVi avatar (SvgRenderer, AI-Hub KSL clips baked by
// make_frames.py) on OLED1 and the word caption + progress bar on OLED2.
// Standalone (no Wi-Fi / PC). Both screens are mirrored left-right in the SSD1306
// (segment remap) because they are viewed through a reflector; MIRROR 0 = normal.
// Same wiring as the VOVI-1.0 firmware: 2x SSD1306 128x64 at 0x3C,
// OLED1 SDA17/SCL18 (Wire), OLED2 SDA19/SCL20 (Wire1).
// GPIO19/20 are the native USB pins: once this runs, flash through the UART port
// or hold BOOT while resetting.
#include <Wire.h>
#include "frames.h"

static const uint8_t ADDR = 0x3C;
#define MIRROR 1
static TwoWire &SIGN_BUS = Wire;      // OLED1 SDA17/SCL18
static TwoWire &CAPTION_BUS = Wire1;  // OLED2 SDA19/SCL20

static const uint8_t INIT[] = {
  0xAE, 0xD5, 0x80, 0xA8, 0x3F, 0xD3, 0x00, 0x40, 0x8D, 0x14, 0x20, 0x00,
  MIRROR ? 0xA0 : 0xA1, 0xC8, 0xDA, 0x12, 0x81, 0xCF, 0xD9, 0xF1, 0xDB, 0x40, 0xA4, 0xA6, 0xAF};

static bool ok[2];
static uint8_t buf[1024];

static bool cmd(TwoWire &w, uint8_t c) {
  w.beginTransmission(ADDR);
  w.write(0x00);
  w.write(c);
  return w.endTransmission() == 0;
}

static bool oledInit(TwoWire &w) {
  for (uint8_t c : INIT)
    if (!cmd(w, c)) return false;
  return true;
}

static void oledShow(TwoWire &w, const uint8_t *data) {
  cmd(w, 0x21); cmd(w, 0); cmd(w, 127);  // column range
  cmd(w, 0x22); cmd(w, 0); cmd(w, 7);    // page range (horizontal addressing)
  for (int i = 0; i < 1024; i += 64) {
    w.beginTransmission(ADDR);
    w.write(0x40);
    w.write(data + i, 64);
    w.endTransmission();
  }
}

void setup() {
  Serial.begin(115200);
  Wire.begin(17, 18, 400000);
  Wire1.begin(19, 20, 400000);
  ok[0] = oledInit(Wire);
  ok[1] = oledInit(Wire1);
  Serial.printf("OLED1 %s, OLED2 %s\n", ok[0] ? "ok" : "missing", ok[1] ? "ok" : "missing");
}

void loop() {
  for (int f = 0; f < SIGN_FRAMES; ++f) {
    uint32_t t0 = millis();
    if (ok[0]) {
      memcpy_P(buf, SIGN[f], 1024);
      oledShow(SIGN_BUS, buf);
    }
    if (ok[1]) {
      memcpy_P(buf, CAPTION[CAPTION_OF[f]], 1024);
      int end = 6 + PROGRESS[f];  // progress bar rows 59-60 = page 7 bits 3-4
      for (int x = 6; x <= end; ++x) buf[7 * 128 + x] |= 0x18;
      oledShow(CAPTION_BUS, buf);
    }
    uint32_t dt = millis() - t0;
    if (dt < FRAME_MS) delay(FRAME_MS - dt);
  }
}
