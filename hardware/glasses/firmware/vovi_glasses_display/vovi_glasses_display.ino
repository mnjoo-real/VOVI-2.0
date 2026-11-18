// VoVi glasses display - ESP32-S3 receives JPEG frames from the laptop over Wi-Fi and shows them,
// on one display (monocular) or two (binocular, one per eye).
//
// Board: Seeed XIAO ESP32S3 (PSRAM: Tools > PSRAM > "OPI PSRAM"). Libraries (Library Manager):
//   "GFX Library for Arduino" (Arduino_GFX, moononournation)   "JPEGDEC" (bitbank2)
// Wi-Fi: copy secrets.example.h to secrets.h and fill in the network the laptop is on.
// Laptop: python -m vovi_hud.app --display glasses --glasses-res 240 --glasses-eyes 1|2 --glasses-host <IP>
//
// Protocol (vovi_hud/glasses_link.py), reply 'A' after drawing:
//   "VG" + uint32 BE length + JPEG                         -> the (only) display
//   "VB" + uint32 + JPEG left + uint32 + JPEG right        -> left / right display
// The laptop already applies each eye's alignment (convergence, calibration) and optical flip,
// so the glasses just draw. Two displays share the SPI bus, DC, RST and backlight; each has its
// own CS pin, driven here (the bus itself has no CS) - both CS low during init = same setup.

#include <WiFi.h>
#include <ESPmDNS.h>
#include <Arduino_GFX_Library.h>
#include <JPEGDEC.h>
#include "secrets.h"            // WIFI_SSID, WIFI_PASS

// ---- configuration -----------------------------------------------------------------------
#define EYES 2                  // 1 = monocular, 2 = binocular
#define DISPLAY_ST7789_280      // 1.69" 240x280 IPS LCD (bought)
// #define DISPLAY_ST7789_240   // 1.54" 240x240 IPS LCD
// #define DISPLAY_SSD1351_128  // 1.5" 128x128 RGB OLED

// ---- wiring (XIAO ESP32S3 pin labels -> GPIO) ----------------------------------------------
#define PIN_SCK    7   // D8
#define PIN_MOSI   9   // D10
#define PIN_DC     3   // D2
#define PIN_RST    4   // D3
#define PIN_BL     1   // D0  (LCD backlight; OLED has none)
#define PIN_CS_R   2   // D1  right display (the only one when EYES == 1)
#define PIN_CS_L   5   // D4  left display

#define PORT      3333
#define MAX_JPEG  (96 * 1024)

Arduino_DataBus *bus = new Arduino_ESP32SPI(PIN_DC, GFX_NOT_DEFINED /* CS driven below */, PIN_SCK, PIN_MOSI,
                                            GFX_NOT_DEFINED);
#if defined(DISPLAY_ST7789_280)
// 240x280 panel on the 240x320 ST7789 RAM: 20-row offset top and bottom
Arduino_GFX *gfx = new Arduino_ST7789(bus, PIN_RST, 0 /* rotation */, true /* IPS */, 240, 280, 0, 20, 0, 20);
#elif defined(DISPLAY_ST7789_240)
// ST7789 datasheet (참고문헌/ST7789.pdf): VDD 2.4-3.3 V, I/O 1.65-3.3 V; SPI write clock >= 16 ns (<= 62.5 MHz).
// Its RAM is 240x320, so a 240x240 panel needs a row offset of 80 when rotated by 180 deg (rotation 2):
// if the picture is cut / shifted after changing the rotation, add the offsets (0, 0, 0, 80) to this constructor.
Arduino_GFX *gfx = new Arduino_ST7789(bus, PIN_RST, 0 /* rotation */, true /* IPS */, 240, 240);
#else
Arduino_GFX *gfx = new Arduino_SSD1351(bus, PIN_RST, 0 /* rotation */, 128, 128);
#endif

WiFiServer server(PORT);
JPEGDEC jpeg;
uint8_t *buf[2] = {nullptr, nullptr};

// select which display(s) the next SPI writes go to: 'L', 'R' or 'B' (both)
void select(char which) {
  digitalWrite(PIN_CS_R, (which == 'R' || which == 'B') ? LOW : HIGH);
#if EYES == 2
  digitalWrite(PIN_CS_L, (which == 'L' || which == 'B') ? LOW : HIGH);
#endif
}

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

bool readJpeg(WiFiClient &c, uint8_t *dst, uint32_t &n) {
  uint8_t l[4];
  if (!readExact(c, l, 4)) return false;
  n = ((uint32_t)l[0] << 24) | ((uint32_t)l[1] << 16) | ((uint32_t)l[2] << 8) | l[3];
  return n > 0 && n <= MAX_JPEG && readExact(c, dst, n);
}

void show(uint8_t *data, uint32_t n) {
  if (jpeg.openRAM(data, n, drawBlock)) {
    jpeg.setPixelType(RGB565_BIG_ENDIAN);
    // centre the frame (240x240 from the laptop on a 240x280 panel: 20 black = see-through rows above / below)
    jpeg.decode((gfx->width() - jpeg.getWidth()) / 2, (gfx->height() - jpeg.getHeight()) / 2, 0);
    jpeg.close();
  }
}

void message(const String &s) {
  select('B');
  gfx->fillScreen(BLACK);
  gfx->setTextColor(WHITE);
  gfx->setTextSize(gfx->width() >= 200 ? 2 : 1);
  gfx->setCursor(4, gfx->height() / 2 - 10);
  gfx->println(s);
}

void setup() {
  Serial.begin(115200);
  pinMode(PIN_CS_R, OUTPUT);
#if EYES == 2
  pinMode(PIN_CS_L, OUTPUT);
#endif
  select('B');                                  // both displays get the same init sequence
#if defined(DISPLAY_ST7789_240) || defined(DISPLAY_ST7789_280)
  pinMode(PIN_BL, OUTPUT);
  digitalWrite(PIN_BL, HIGH);
#endif
  gfx->begin(40000000);                         // 40 MHz (datasheet max 62.5); use 20-27 MHz if long wires flicker
  for (int i = 0; i < EYES; i++) buf[i] = (uint8_t *)ps_malloc(MAX_JPEG);
  if (!buf[0] || (EYES == 2 && !buf[1])) { message("no PSRAM"); while (true) delay(1000); }
  message("Wi-Fi ...");
  WiFi.mode(WIFI_STA);
  WiFi.setSleep(false);                         // no power-save pauses: steady frame timing
  WiFi.begin(WIFI_SSID, WIFI_PASS);
  while (WiFi.status() != WL_CONNECTED) delay(200);
  MDNS.begin("vovi-glasses");                   // laptop can use vovi-glasses.local
  server.begin();
  server.setNoDelay(true);
  message(WiFi.localIP().toString());           // the laptop needs this address
  Serial.printf("ready: %s:%d, %d display(s)\n", WiFi.localIP().toString().c_str(), PORT, EYES);
}

void loop() {
  WiFiClient c = server.available();
  if (!c) { delay(10); return; }
  c.setNoDelay(true);
  select('B');
  gfx->fillScreen(BLACK);                       // black = see-through
  uint32_t frames = 0, t0 = millis();
  while (c.connected()) {
    uint8_t kind[2];
    if (!readExact(c, kind, 2, 10000) || kind[0] != 'V') break;
    uint32_t n0 = 0, n1 = 0;
    if (kind[1] == 'G') {                       // one image
      if (!readJpeg(c, buf[0], n0)) break;
      select(EYES == 2 ? 'B' : 'R');            // binocular glasses + mono stream: same image on both
      show(buf[0], n0);
    } else if (kind[1] == 'B') {                // left + right
      if (!readJpeg(c, buf[0], n0)) break;
      if (EYES == 2) {
        if (!readJpeg(c, buf[1], n1)) break;
        select('L'); show(buf[0], n0);
        select('R'); show(buf[1], n1);
      } else {                                  // one display: keep the right eye's image
        if (!readJpeg(c, buf[0], n1)) break;
        select('R'); show(buf[0], n1);
      }
    } else break;
    c.write('A');
    if (++frames % 100 == 0)
      Serial.printf("%lu frames, %.1f fps\n", frames, frames * 1000.0 / (millis() - t0));
  }
  c.stop();
  message(WiFi.localIP().toString());
}
