// VoVi hearing glasses: a spare Seeed XIAO ESP32S3 used ONLY as the 3.3 V supply of one ESP32-CAM
// (no 3.3 V LDO in hand for the 11/28 demo, 2026-11-26).
//
// Wiring (hardware/glasses/drawings/wiring_hearing.png):
//   battery + (after the switch) -> XIAO back pad BAT+      battery - -> XIAO back pad BAT- (the pad nearer USB-C)
//   XIAO 3V3 pin -> ESP32-CAM 3.3V pin (bottom of its right header)   XIAO GND pin -> ESP32-CAM GND
//
// The XIAO's 3.3 V regulator has no enable pin, so its 3V3 output stays on while the chip itself sleeps.
// This sketch puts the ESP32-S3 into deep sleep at once with no wake-up source: no Wi-Fi, ~tens of uA,
// all of the regulator's current (up to ~700 mA) is left for the camera.
//
// Arduino: Tools > Board "XIAO_ESP32S3". To upload again later: hold BOOT, plug in USB-C, release BOOT
// (a sleeping chip has no USB port to upload to).

#include "esp_sleep.h"

void setup() {
  esp_deep_sleep_start();   // never returns; power-cycle or RESET only re-enters this
}

void loop() {}
