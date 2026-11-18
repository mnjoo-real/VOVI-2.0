// VoVi glasses display - ESP32-S3 receives JPEG frames from the laptop over Wi-Fi and shows them.
//
// Board: Seeed XIAO ESP32S3 (PSRAM: Tools > PSRAM > "OPI PSRAM"). Libraries (Library Manager):
//   "GFX Library for Arduino" (Arduino_GFX, moononournation)   "JPEGDEC" (bitbank2)
// Wi-Fi: copy secrets.example.h to secrets.h and fill in the network the laptop is on.
// Laptop: python -m vovi_hud.app --display glasses --glasses-res 240 --glasses-host <IP shown on the display>
//
// Protocol (vovi_hud/glasses_link.py): "VG" + uint32 big-endian length + JPEG; reply 'A' after drawing.

#include <WiFi.h>
#include <ESPmDNS.h>
#include <Arduino_GFX_Library.h>
#include <JPEGDEC.h>
#include "secrets.h"            // WIFI_SSID, WIFI_PASS

// ---- display: choose one --------------------------------------------------------------
#define DISPLAY_ST7789_240      // 1.54" 240x240 IPS LCD
// #define DISPLAY_SSD1351_128  // 1.5" 128x128 RGB OLED

// ---- wiring (XIAO ESP32S3 pin labels -> GPIO) -------------------------------------------
#define PIN_SCK   7    // D8
#define PIN_MOSI  9    // D10
#define PIN_CS    2    // D1
#define PIN_DC    3    // D2
#define PIN_RST   4    // D3
#define PIN_BL    1    // D0  (LCD backlight; not used by the OLED)

#define PORT      3333
#define MAX_JPEG  (96 * 1024)

Arduino_DataBus *bus = new Arduino_ESP32SPI(PIN_DC, PIN_CS, PIN_SCK, PIN_MOSI, GFX_NOT_DEFINED);
#ifdef DISPLAY_ST7789_240
Arduino_GFX *gfx = new Arduino_ST7789(bus, PIN_RST, 0 /* rotation */, true /* IPS */, 240, 240);
#else
Arduino_GFX *gfx = new Arduino_SSD1351(bus, PIN_RST, 0 /* rotation */, 128, 128);
#endif

WiFiServer server(PORT);
JPEGDEC jpeg;
uint8_t *buf = nullptr;

int drawBlock(JPEGDRAW *d) {
  gfx->draw16bitBeRGBBitmap(d->x, d->y, d->pPixels, d->iWidth, d->iHeight);
  return 1;
}

bool readExact(WiFiClient &c, uint8_t *dst, size_t n, uint32_t timeout_ms = 2000) {
  size_t got = 0;
  uint32_t t0 = millis();
  while (got < n) {
    if (!c.connected() || millis() - t0 > timeout_ms) return false;
    int a = c.available();
    if (a <= 0) { delay(1); continue; }
    got += c.read(dst + got, min((size_t)a, n - got));
  }
  return true;
}

void message(const String &s) {
  gfx->fillScreen(BLACK);
  gfx->setTextColor(WHITE);
  gfx->setTextSize(gfx->width() >= 200 ? 2 : 1);
  gfx->setCursor(4, gfx->height() / 2 - 10);
  gfx->println(s);
}

void setup() {
  Serial.begin(115200);
#ifdef DISPLAY_ST7789_240
  pinMode(PIN_BL, OUTPUT);
  digitalWrite(PIN_BL, HIGH);
#endif
  gfx->begin(40000000);
  buf = (uint8_t *)ps_malloc(MAX_JPEG);
  if (!buf) { message("no PSRAM"); while (true) delay(1000); }
  message("Wi-Fi ...");
  WiFi.mode(WIFI_STA);
  WiFi.setSleep(false);                       // no power-save pauses: steady frame timing
  WiFi.begin(WIFI_SSID, WIFI_PASS);
  while (WiFi.status() != WL_CONNECTED) delay(200);
  MDNS.begin("vovi-glasses");                 // laptop can use vovi-glasses.local
  server.begin();
  server.setNoDelay(true);
  message(WiFi.localIP().toString());         // the laptop needs this address
  Serial.printf("ready: %s:%d\n", WiFi.localIP().toString().c_str(), PORT);
}

void loop() {
  WiFiClient c = server.available();
  if (!c) { delay(10); return; }
  c.setNoDelay(true);
  gfx->fillScreen(BLACK);                     // black = see-through
  uint32_t frames = 0, t0 = millis();
  while (c.connected()) {
    uint8_t hdr[6];
    if (!readExact(c, hdr, 6, 10000)) break;
    if (hdr[0] != 'V' || hdr[1] != 'G') break;
    uint32_t n = ((uint32_t)hdr[2] << 24) | ((uint32_t)hdr[3] << 16) | ((uint32_t)hdr[4] << 8) | hdr[5];
    if (n == 0 || n > MAX_JPEG || !readExact(c, buf, n)) break;
    if (jpeg.openRAM(buf, n, drawBlock)) {
      jpeg.setPixelType(RGB565_BIG_ENDIAN);
      jpeg.decode(0, 0, 0);
      jpeg.close();
    }
    c.write('A');
    if (++frames % 100 == 0)
      Serial.printf("%lu frames, %.1f fps\n", frames, frames * 1000.0 / (millis() - t0));
  }
  c.stop();
  message(WiFi.localIP().toString());
}
