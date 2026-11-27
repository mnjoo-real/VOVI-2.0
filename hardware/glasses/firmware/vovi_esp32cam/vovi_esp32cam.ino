// VoVi hearing glasses - camera: AI-Thinker ESP32-CAM (OV2640) streams JPEG frames of the signer in
// front of the wearer to the laptop, which recognises the signs and sends the text to the hearing
// glasses' display (a separate ESP32-S3 Super Mini running ../vovi_glasses_display with BOARD 1).
//
// Same protocol as the XIAO Sense camera (vovi_hud/glasses_cam.py), so the laptop side is unchanged:
//   port 3334, glasses -> laptop:  "VC" + uint32 BE length + JPEG, laptop replies 'A' per frame
//   (one frame in flight + "grab latest": the laptop always gets the newest picture)
//
// Board: Tools > Board > "AI Thinker ESP32-CAM" (PSRAM on). Upload with the ESP32-CAM-MB board (or a
// 3.3 V USB-serial: 5V, GND, U0T, U0R, IO0 to GND while resetting). Wi-Fi: copy secrets.example.h to
// secrets.h. mDNS name: vovi-cam-left.local / vovi-cam-right.local (CAM_SIDE below; 11/28: one on each side of
// the hearing glasses, the laptop uses whichever sees the signer better).
// Laptop:  python -m vovi_hud.app ... --hearing-glasses vovi-hearing.local --hearing-cam vovi-cam-left.local,vovi-cam-right.local
// USB serial (11/28 backup, no Wi-Fi needed): plug the ESP32-CAM-MB into the laptop and run the app with
//   --hearing-cam serial   -> the laptop sends "S" + 'Q' (320x240) or 'V' (640x480) over the MB's serial port,
//   the camera turns Wi-Fi off and sends the same "VC" frames at SER_BAUD (Serial Monitor: set SER_BAUD).
// Power in the glasses: 3.3 V from an LDO (AP2112K / ME6211) on the 3V3 pin - NOT the battery on 5V
// (the board's AMS1117 drops >1 V and the camera browns out on Wi-Fi bursts).

#include <WiFi.h>
#include <ESPmDNS.h>
#include "esp_camera.h"
#include "secrets.h"            // WIFI_SSID, WIFI_PASS

#define CAM_SIDE 'R'            // 'L' = left side of the hearing glasses, 'R' = right (upload once per board)
#define CAM_SIZE FRAMESIZE_VGA  // 640x480 (QVGA 320x240 if Wi-Fi is weak)
#define CAM_QUALITY 14          // JPEG 0-63, lower = better (~25-40 KB per VGA frame)
#define CAM_VFLIP 0             // 1 if the picture is upside down in the pod
#define CAM_HMIRROR 0           // 1 if it is mirrored
#define CAM_PORT 3334
#define PIN_FLASH_LED 4         // the bright white LED: kept off
#define SER_BAUD 2000000         // USB serial streaming speed (the MB's CH340 does 2 Mbaud; 921600 if frames break)
#define CAM_TX_POWER WIFI_POWER_11dBm  // lower Wi-Fi transmit power = smaller current bursts (camera reset on
                                       // "Brownout detector was triggered"); the laptop is a few metres away

bool cameraBegin() {
  camera_config_t c = {};
  // AI-Thinker ESP32-CAM pin map
  c.pin_pwdn = 32;  c.pin_reset = -1;  c.pin_xclk = 0;
  c.pin_sccb_sda = 26;  c.pin_sccb_scl = 27;
  c.pin_d7 = 35;  c.pin_d6 = 34;  c.pin_d5 = 39;  c.pin_d4 = 36;
  c.pin_d3 = 21;  c.pin_d2 = 19;  c.pin_d1 = 18;  c.pin_d0 = 5;
  c.pin_vsync = 25;  c.pin_href = 23;  c.pin_pclk = 22;
  c.xclk_freq_hz = 20000000;
  c.ledc_timer = LEDC_TIMER_0;  c.ledc_channel = LEDC_CHANNEL_0;
  c.pixel_format = PIXFORMAT_JPEG;
  c.frame_size = CAM_SIZE;
  c.jpeg_quality = CAM_QUALITY;
  c.fb_count = 2;
  c.fb_location = CAMERA_FB_IN_PSRAM;
  c.grab_mode = CAMERA_GRAB_LATEST;
  if (esp_camera_init(&c) != ESP_OK) return false;
  sensor_t *s = esp_camera_sensor_get();
  s->set_vflip(s, CAM_VFLIP);
  s->set_hmirror(s, CAM_HMIRROR);
  return true;
}

bool readByte(WiFiClient &c, uint8_t &b, uint32_t timeout_ms) {
  uint32_t t0 = millis();
  while (c.connected() && millis() - t0 < timeout_ms) {
    if (c.available() > 0) { b = c.read(); return true; }
    delay(1);
  }
  return false;
}

WiFiServer camServer(CAM_PORT);

bool wifiUp = false;

// laptop over USB serial: "S" + size ('Q' 320x240 / 'V' 640x480), then frames "VC"+len+JPEG, 'A' per frame
void serialStream(char size) {
  sensor_t *sen = esp_camera_sensor_get();
  sen->set_framesize(sen, size == 'V' ? FRAMESIZE_VGA : FRAMESIZE_QVGA);
  for (int i = 0; i < 3; i++) { camera_fb_t *f = esp_camera_fb_get(); if (f) esp_camera_fb_return(f); }  // drop old size
  if (wifiUp) { camServer.end(); MDNS.end(); }
  WiFi.disconnect(true);
  WiFi.mode(WIFI_OFF);                 // no Wi-Fi bursts while on USB (less current, no brownout)
  wifiUp = false;
  while (true) {
    camera_fb_t *fb = esp_camera_fb_get();
    if (!fb) { delay(5); continue; }
    uint8_t hdr[6] = {'V', 'C', (uint8_t)(fb->len >> 24), (uint8_t)(fb->len >> 16), (uint8_t)(fb->len >> 8), (uint8_t)fb->len};
    Serial.write(hdr, 6);
    Serial.write(fb->buf, fb->len);
    esp_camera_fb_return(fb);
    uint32_t t0 = millis();
    int a = -1;
    while (millis() - t0 < 3000) {
      if (Serial.available()) { a = Serial.read(); if (a == 'A' || a == 'S') break; }
      else delay(1);
    }
    if (a == 'S') {                    // laptop restarted: new size request
      uint32_t t1 = millis();
      while (!Serial.available() && millis() - t1 < 200) delay(1);
      int z = Serial.available() ? Serial.read() : 'Q';
      sen->set_framesize(sen, z == 'V' ? FRAMESIZE_VGA : FRAMESIZE_QVGA);
      continue;
    }
    if (a != 'A') return;              // laptop gone: wait for the next "S"
  }
}

void setup() {
  pinMode(PIN_FLASH_LED, OUTPUT);
  digitalWrite(PIN_FLASH_LED, LOW);
  Serial.setTxBufferSize(16384);
  Serial.begin(SER_BAUD);
  if (!cameraBegin()) {
    Serial.println("camera init failed - check the ribbon cable and the 3.3 V supply");
    while (true) delay(1000);
  }
  WiFi.mode(WIFI_STA);
  WiFi.setSleep(false);
  WiFi.begin(WIFI_SSID, WIFI_PASS);   // not waited for: USB serial works without Wi-Fi
  WiFi.setTxPower(CAM_TX_POWER);
}

void loop() {
  if (Serial.available()) {
    int b = Serial.read();
    if (b == 'S') {
      uint32_t t1 = millis();
      while (!Serial.available() && millis() - t1 < 200) delay(1);
      serialStream(Serial.available() ? Serial.read() : 'Q');
    }
    return;
  }
  if (!wifiUp) {
    if (WiFi.getMode() == WIFI_OFF || WiFi.status() != WL_CONNECTED) { delay(20); return; }
    MDNS.begin(CAM_SIDE == 'R' ? "vovi-cam-right" : "vovi-cam-left");
    camServer.begin();
    camServer.setNoDelay(true);
    wifiUp = true;
    Serial.printf("ready: camera on %s:%d (%s.local)\n", WiFi.localIP().toString().c_str(), CAM_PORT,
                  CAM_SIDE == 'R' ? "vovi-cam-right" : "vovi-cam-left");
  }
  WiFiClient c = camServer.available();
  if (!c) { delay(20); return; }
  c.setNoDelay(true);
  uint32_t n = 0, t0 = millis();
  while (c.connected()) {
    camera_fb_t *fb = esp_camera_fb_get();
    if (!fb) { delay(5); continue; }
    uint8_t hdr[6] = {'V', 'C', (uint8_t)(fb->len >> 24), (uint8_t)(fb->len >> 16), (uint8_t)(fb->len >> 8), (uint8_t)fb->len};
    bool ok = c.write(hdr, 6) == 6 && c.write(fb->buf, fb->len) == fb->len;
    esp_camera_fb_return(fb);
    if (!ok) break;
    uint8_t a = 0;
    if (!readByte(c, a, 3000) || a != 'A') break;
    if (++n % 100 == 0) Serial.printf("camera: %lu frames, %.1f fps\n", n, n * 1000.0 / (millis() - t0));
  }
  c.stop();
}
