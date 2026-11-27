// VoVi hearing glasses: a spare ESP32-S3 DevKitC-1 used ONLY as the 3.3 V supply of one ESP32-CAM
// (no 3.3 V LDO in hand for the 11/28 demo; one DevKitC-1 per camera, 2026-11-26).
//
// Wiring (hardware/glasses/drawings/wiring_hearing.png):
//   battery + bus (no switch) -> DevKitC-1 5V pin    battery - -> DevKitC-1 GND
//   DevKitC-1 3V3 pin -> ESP32-CAM 3.3V pin (bottom of its right header)   DevKitC-1 GND -> ESP32-CAM GND
// The DevKitC-1's 5V pin feeds its low-dropout 3.3 V regulator (SGM2212, ~800 mA, per forum reports -
// measure 3V3 with a meter before connecting the camera). Never plug USB into the DevKitC-1 while the
// battery is connected (switch off first).
//
// The regulator has no enable pin, so 3V3 stays on while the chip itself sleeps. This sketch puts the
// ESP32-S3 into deep sleep at once with no wake-up source: no Wi-Fi, the regulator's current is left for
// the camera. Works the same on a XIAO ESP32S3 (battery on its BAT+/BAT- pads instead of 5V).
//
// Arduino: Tools > Board "ESP32S3 Dev Module" (XIAO: "XIAO_ESP32S3"). To upload again later: hold BOOT,
// press and release RESET (or plug in USB), release BOOT - a sleeping chip does not answer the uploader.

#include "esp_sleep.h"
#include "driver/gpio.h"

// DevKitC-1 has an RGB LED (WS2812): GPIO48 on v1.0 boards, GPIO38 on v1.1. Left alone in deep sleep its data
// pin floats and the LED can latch a random colour (often white, up to ~50 mA from the battery), so it is
// written OFF on both pins and the pins are held LOW through deep sleep. Harmless on a XIAO.
static const int RGB_PINS[] = {48, 38};

void setup() {
  for (int p : RGB_PINS) rgbLedWrite(p, 0, 0, 0);
  delay(5);
  for (int p : RGB_PINS) {
    pinMode(p, OUTPUT);
    digitalWrite(p, LOW);
    gpio_hold_en((gpio_num_t)p);
  }
  gpio_deep_sleep_hold_en();
  esp_deep_sleep_start();   // never returns; power-cycle or RESET only re-enters this
}

void loop() {}
