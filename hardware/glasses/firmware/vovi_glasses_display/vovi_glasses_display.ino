// VoVi glasses display - ESP32-S3 receives JPEG frames from the laptop over Wi-Fi and shows them,
// on one display (monocular) or two (binocular, one per eye).
// Hearing person's glasses (XIAO ESP32S3 Sense, HAS_CAMERA 1): the same display + the camera streams
// JPEG frames of the signer in front of the wearer to the laptop (port 3334), which recognises the
// signs and sends the text back to this display.
//
// Board: ESP32-S3 Super Mini (BOARD 1, ROLE 0 deaf / 1 hearing: Tools > Board "ESP32S3 Dev Module", PSRAM "QSPI PSRAM",
//   Flash 4MB) or Seeed XIAO ESP32S3 (BOARD 0, PSRAM "OPI PSRAM"). Libraries (Library Manager):
//   "GFX Library for Arduino" (Arduino_GFX, moononournation)   "JPEGDEC" (bitbank2)
// Wi-Fi: copy secrets.example.h to secrets.h and fill in the network the laptop is on.
// Hearing glasses with the transparent OLED (ROLE 1 -> TOLED 1): add --hearing-res 128x64 on the laptop.
// Laptop: python -m vovi_hud.app --display glasses --glasses-res 240 --glasses-eyes 1|2 --glasses-host <IP>
// VoVi Watch (hardware/watch): EYES 1, ROTATION 1 (landscape 280x240; 3 = the other way round),
//   laptop: python -m vovi_hud.app --watch deaf|hearing --watch-host <IP>
//
// Protocol (vovi_hud/glasses_link.py), reply 'A' after drawing:
//   "VG" + uint32 BE length + JPEG                         -> the (only) display
//   "VB" + uint32 + JPEG left + uint32 + JPEG right        -> left / right display
//   "VH" + 4 bytes motor amplitude + uint16 BE hold ms     -> vibration motors (no reply; motors stop
//                                                             by themselves after hold ms)
// Camera (vovi_hud/glasses_cam.py), port 3334, glasses -> laptop, laptop replies 'A' per frame:
//   "VC" + uint32 BE length + JPEG                         (newest frame only: no lag builds up)
// Microphones (vovi_hud/glasses_mic.py), port 3336, glasses -> laptop, continuous, no replies:
//   once:  "VM" + uint8 channels + uint8 bits (16) + uint32 BE sample rate
//   then:  "VA" + uint16 BE frames + frames x channels x int16 LE (channel order: mic 1, 2, 3, 4)
// The laptop already applies each eye's alignment (convergence, calibration) and optical flip,
// so the glasses just draw. Two displays share the SPI bus, DC, RST and backlight; each has its
// own CS pin, driven here (the bus itself has no CS) - both CS low during init = same setup.

#include <WiFi.h>
#include <ESPmDNS.h>
#include <Arduino_GFX_Library.h>
#include <JPEGDEC.h>
#include "secrets.h"            // WIFI_SSID, WIFI_PASS
#include "driver/i2s_std.h"     // microphones (ESP-IDF I2S driver; up here so the Arduino prototypes see it)
#include "driver/gpio.h"

// ---- configuration -----------------------------------------------------------------------
// BOARD 1 = ESP32-S3 Super Mini (both glasses since 2026-11-24). Arduino: Tools > Board "ESP32S3 Dev Module",
//           PSRAM "QSPI PSRAM", Flash Size "4MB", USB CDC On Boot "Enabled".
// BOARD 2 = ESP32-S3 DevKitC-1: same LCD / mic pins as the Super Mini, the 4 motors on 15-18 (GPIO 44 is wired
//           to the on-board USB-UART chip there). Arduino: "ESP32S3 Dev Module", PSRAM "OPI PSRAM" for R8
//           modules (N8R8 / N16R8), else "Disabled" (the frame buffer then comes from internal RAM).
// BOARD 0 = Seeed XIAO ESP32S3 (earlier plan; pin map kept)
// ROLE  0 = deaf user's glasses: display + 2 vibration motors + 4 mics   (mDNS vovi-glasses.local)
// ROLE  1 = hearing person's glasses: display only (camera = separate ESP32-CAM, ../vovi_esp32cam, or the
//           laptop webcam with --hearing-cam local)                      (mDNS vovi-hearing.local)
#define BOARD 1
#define ROLE 0
// BENCH 1 = breadboard demo (no glasses, 11/28): ROLE 0 -> LCD + 4 mics + 4 motors (mDNS vovi-bench-lcd.local),
//   ROLE 1 -> transparent OLED (vovi-bench-toled.local): names never clash with the glasses. OLED upright
//   (flex cable down); motors run from the board's 5V pin (USB) instead of the battery -> lower duty.
#define BENCH 0
#define EYES 1                  // 1 = monocular, 2 = binocular (binocular needs D4 for the 2nd CS: MICS 0)
#define ROTATION 0              // 0 = glasses (240x280 portrait); watch: 1 or 3 (280x240 landscape)
#define HAS_CAMERA 0            // 1 = hearing person's glasses: XIAO ESP32S3 Sense (camera board attached)
#define CAM_SIZE FRAMESIZE_VGA  // 640x480 (QVGA 320x240 if Wi-Fi is weak: recognition lost ~2 points on 320)
#define CAM_QUALITY 14          // JPEG quality 0-63, lower = better (~25-40 KB per VGA frame)
#define CAM_VFLIP 0             // set to 1 / 1 if the picture is upside down / mirrored in the camera pod
#define CAM_HMIRROR 0
#if HAS_CAMERA
#include "esp_camera.h"     // part of the ESP32 Arduino core (esp32-camera)
#endif
// ---- microphones (hardware/glasses/drawings/wiring_deaf.png): INMP441 I2S, all on one clock ----------
// Pins: Super Mini SD_L 13, SD_R 12, SCK 10, WS 11 | XIAO SD_L D0, SD_R D4, SCK D6, WS D7 (see the wiring section).
// 4: mic 1+2 (left temple) on SD_L, mic 3+4 (right temple) on SD_R, SCK + WS shared -> two I2S ports, the
//    second one a slave of the first, so the 4 channels are sampled at the same instants (time differences
//    between ALL mics, left-right included). XIAO only: the LCD backlight is then wired to 3V3 (D0 is a mic line).
// 4 (11/28 build, final 2026-11-25): FRONT mic at each hinge + BACK mic at each ear bend (front-back ~90 mm,
//    left-right ~150-170 mm) -> front / back AND left / right. Two data lines, same SCK / WS:
//    left pair on PIN_MIC_SD_L (hinge L/R -> GND = left slot, ear bend L/R -> 3V3 = right slot), right pair on
//    PIN_MIC_SD_R the same way. Channel order: 1 left front, 2 left back, 3 right front, 4 right back.
// 2: only the two hinge mics on PIN_MIC_SD_R (left hinge L/R -> GND, right hinge L/R -> 3V3): left / right only.
// 0: no mics.
#if ROLE == 1
#define MICS 0
#else
#define MICS 4                  // 0 = no mics soldered yet (the display and motors still work); 2 = hinge mics only
#endif
#define MIC_RATE 32000          // samples/s per mic (front-back 104 mm = 0.30 ms = ~10 samples)
#define MIC_SHIFT 14            // INMP441 24-bit in a 32-bit slot -> int16 (14 = x4 gain; 16 = no gain)
#define MIC_PORT 3336
#define DISPLAY_ST7789_280      // 1.69" 240x280 IPS LCD (bought)
// #define DISPLAY_ST7789_240   // 1.54" 240x240 IPS LCD
// #define DISPLAY_SSD1351_128  // 1.5" 128x128 RGB OLED
// #define DISPLAY_SSD1309_128x64  // 1.51" 128x64 TRANSPARENT OLED (SSD1309, SPI) - hearing glasses 11/28: set automatically below

// ---- wiring --------------------------------------------------------------------------------
#if BOARD == 2
// ESP32-S3 DevKitC-1 (antenna up): left row 4 5 6 7 15 16 17 18 8 3 46 9 10 11 12 13 14, right row 43 44 1 2 ...
// LCD 1 2 (right row) + 4-7, mics 10-13, motors 15-18 - all on the left row except CS / BLK.
// Avoided: strapping 0 3 45 46, USB 19 20, UART 43 44 (USB-UART chip), PSRAM 35-37, RGB LED 38 / 48.
#define PIN_CS_R   1
#define PIN_BL     2
#define PIN_SCK    4
#define PIN_MOSI   5
#define PIN_DC     6
#define PIN_RST    7
#define PIN_CS_L  -1
#define PIN_MOTOR_R  15     // right FRONT
#define PIN_MOTOR_RB 16     // right BACK
#define PIN_MOTOR_L  17     // left FRONT
#define PIN_MOTOR_LB 18     // left BACK
#define PIN_MIC_SCK  10
#define PIN_MIC_WS   11
#define PIN_MIC_SD_R 12
#define PIN_MIC_SD_L 13
#elif BOARD == 1
// ESP32-S3 Super Mini: the printed numbers ARE the GPIOs. LCD on the row 1-7, motors + mics on the row 8-13
// (the other long edge). No strapping pins (0, 3, 45, 46), not the USB pins (19, 20), not UART0 (43, 44).
#define PIN_CS_R   1
#define PIN_BL     2
#define PIN_SCK    4
#define PIN_MOSI   5
#define PIN_DC     6
#define PIN_RST    7
#define PIN_CS_L  -1
#define PIN_MOTOR_R  8      // right temple FRONT (MOTORS 2: the right motor)
#define PIN_MOTOR_L  9      // left temple FRONT  (MOTORS 2: the left motor)
#define PIN_MOTOR_RB 3      // right temple BACK (MOTORS 4) - strapping pin, fine as an output after boot
#define PIN_MOTOR_LB 44     // left temple BACK  (MOTORS 4) - U0RXD, free with USB CDC on boot
#define PIN_MIC_SCK  10  // I2S bit clock (shared)
#define PIN_MIC_WS   11  // I2S word select (shared)
#define PIN_MIC_SD_R 12  // MICS 4: right hinge + right ear bend | MICS 2: both hinge mics
#define PIN_MIC_SD_L 13  // MICS 4: left hinge + left ear bend
#else
// XIAO ESP32S3 pin labels -> GPIO
#define PIN_SCK    7   // D8
#define PIN_MOSI   9   // D10
#define PIN_DC     3   // D2
#define PIN_RST    4   // D3
#if MICS == 4
#define PIN_BL    -1   // backlight wired to 3V3 (D0 is mic 1+2's data line)
#else
#define PIN_BL     1   // D0  (LCD backlight; OLED has none)
#endif
#define PIN_CS_R   2   // D1  right display (the only one when EYES == 1)
#define PIN_CS_L   5   // D4  left display (EYES 2 only)
#define PIN_MOTOR_R  6   // D5
#define PIN_MOTOR_L  8   // D9
#define PIN_MIC_SCK  43  // D6  I2S bit clock (shared)
#define PIN_MIC_WS   44  // D7  I2S word select (shared)
#define PIN_MIC_SD_R  5  // D4  mic 3 + 4 (right temple)
#define PIN_MIC_SD_L  1  // D0  mic 1 + 2 (left temple)
#endif
#if BOARD >= 1 && EYES == 2
#error "the Super Mini build is wired for one display: EYES 1"
#endif
#if BOARD == 0 && MICS > 0 && EYES == 2
#error "mics use D4 (the 2nd display's CS): set EYES 1 or MICS 0"
#endif
#if BOARD == 0 && MICS > 0 && !ARDUINO_USB_CDC_ON_BOOT
#error "set Tools > USB CDC On Boot: Enabled (Serial must stay off D6/D7, which carry the mic clocks)"
#endif

// ---- vibration motors (hardware/haptics/README.md): NPN transistor per motor, PWM on the free pins
#if ROLE == 1
#define HAPTICS 0               // hearing glasses: no motors
#else
#define HAPTICS 1               // 0 = no motors attached
#endif
// 4 motors (final, 2026-11-25): front + back on each temple; the laptop's 4 amplitudes (R-front, R-back,
// L-front, L-back) drive them one to one (phantom point along each temple, vovi_hud/haptics.py).
// 2 motors: one per temple; each side's pair of amplitudes is merged with the energy model (sqrt(a^2 + b^2)).
#if BOARD >= 1
#define MOTORS 4
#else
#define MOTORS 2                // XIAO: no pins left for the back motors next to the 4 mics
#endif
#if MOTORS == 4
const int MOTOR_PIN[MOTORS] = {PIN_MOTOR_R, PIN_MOTOR_RB, PIN_MOTOR_L, PIN_MOTOR_LB};   // same order as the laptop
#else
const int MOTOR_PIN[MOTORS] = {PIN_MOTOR_R, PIN_MOTOR_L};   // right temple, left temple
#endif
#if BENCH
#define MOTOR_MAX_DUTY 150      // of 255: ~60 % of USB 5 V = ~3 V average (3 V coin motors)
#else
#define MOTOR_MAX_DUTY 180      // of 255: ~70 % of a 4.2 V battery = ~3 V average (3 V coin motors)
#endif
#define MOTOR_PWM_HZ   20000    // above hearing: no whine

#define PORT      3333
#define CAM_PORT  3334
#define MAX_JPEG  (96 * 1024)

// Hearing glasses (ROLE 1, 11/28 demo): the transparent OLED instead of the LCD (same pins: CS, SCK->CLK, MOSI->DIN,
// DC, RST; the OLED has no backlight). It is mounted UPSIDE DOWN (flex cable up): OLED_FLIP 1 turns the picture
// 180 deg in the controller. Set TOLED 0 to put the LCD back on the hearing glasses.
#ifndef TOLED
#define TOLED (ROLE == 1)
#endif
#define OLED_FLIP (!BENCH)      // 1 = glass upside down (flex cable at the top); 0 = flex cable at the bottom
#if TOLED
#undef DISPLAY_ST7789_280
#define DISPLAY_SSD1309_128x64
#endif

Arduino_DataBus *bus = new Arduino_ESP32SPI(PIN_DC, GFX_NOT_DEFINED /* CS driven below */, PIN_SCK, PIN_MOSI,
                                            GFX_NOT_DEFINED);
#if defined(DISPLAY_ST7789_280)
// 240x280 panel on the 240x320 ST7789 RAM: 20-row offset top and bottom
Arduino_GFX *gfx = new Arduino_ST7789(bus, PIN_RST, ROTATION, true /* IPS */, 240, 280, 0, 20, 0, 20);
#elif defined(DISPLAY_ST7789_240)
// ST7789 datasheet (참고문헌/ST7789.pdf): VDD 2.4-3.3 V, I/O 1.65-3.3 V; SPI write clock >= 16 ns (<= 62.5 MHz).
// Its RAM is 240x320, so a 240x240 panel needs a row offset of 80 when rotated by 180 deg (rotation 2):
// if the picture is cut / shifted after changing the rotation, add the offsets (0, 0, 0, 80) to this constructor.
Arduino_GFX *gfx = new Arduino_ST7789(bus, PIN_RST, 0 /* rotation */, true /* IPS */, 240, 240);
#elif defined(DISPLAY_SSD1309_128x64)
// SSD1309 128x64 mono: draw into a 1-bit canvas (a pixel is lit if its colour is >= half bright - the laptop sends
// white text on black), flush() sends the 1 KB frame. Black = see-through.
class SSD1309_SPI : public Arduino_G {
 public:
  SSD1309_SPI(Arduino_DataBus *b, int8_t rst) : Arduino_G(128, 64), _bus(b), _rst(rst) {}
  bool begin(int32_t speed = GFX_NOT_DEFINED) override {
    if (!_bus->begin(speed == GFX_NOT_DEFINED ? 8000000 : speed)) return false;
    if (_rst >= 0) { pinMode(_rst, OUTPUT); digitalWrite(_rst, HIGH); delay(5); digitalWrite(_rst, LOW); delay(20); digitalWrite(_rst, HIGH); delay(20); }
    static const uint8_t init[] = {
      0xAE, 0xD5, 0xA0, 0xA8, 0x3F, 0xD3, 0x00, 0x40,          // off, clock, 64 rows, no offset, start line 0
      0x20, 0x00,                                              // horizontal addressing: 1024 bytes in one go
      (uint8_t)(OLED_FLIP ? 0xA0 : 0xA1), (uint8_t)(OLED_FLIP ? 0xC0 : 0xC8),   // column / row direction (180 deg turn)
      0xDA, 0x12, 0x81, 0xCF, 0xD9, 0xF1, 0xDB, 0x34,          // COM pins, contrast, pre-charge, VCOMH
      0xA4, 0xA6, 0xAF};                                       // show RAM, not inverted, on
    _bus->beginWrite();
    for (uint8_t c : init) _bus->writeCommand(c);
    _bus->endWrite();
    return true;
  }
  void drawBitmap(int16_t, int16_t, uint8_t *bmp, int16_t w, int16_t h, uint16_t, uint16_t) override {
    _bus->beginWrite();
    _bus->writeCommand(0x21); _bus->writeCommand(0); _bus->writeCommand(127);
    _bus->writeCommand(0x22); _bus->writeCommand(0); _bus->writeCommand(7);
    _bus->writeBytes(bmp, w * h / 8);
    _bus->endWrite();
  }
  void drawIndexedBitmap(int16_t, int16_t, uint8_t *, uint16_t *, int16_t, int16_t, int16_t) override {}
  void draw3bitRGBBitmap(int16_t, int16_t, uint8_t *, int16_t, int16_t) override {}
  void draw16bitRGBBitmap(int16_t, int16_t, uint16_t *, int16_t, int16_t) override {}
  void draw24bitRGBBitmap(int16_t, int16_t, uint8_t *, int16_t, int16_t) override {}
 private:
  Arduino_DataBus *_bus;
  int8_t _rst;
};
Arduino_GFX *gfx = new Arduino_Canvas_Mono(128, 64, new SSD1309_SPI(bus, PIN_RST), 0, 0, true /* SSD13xx page bytes */);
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

// ---- vibration
uint32_t motorOff = 0;                          // millis() when the motors stop (0 = off)

void motorsBegin() {
#if HAPTICS
  for (int i = 0; i < MOTORS; i++) { ledcAttach(MOTOR_PIN[i], MOTOR_PWM_HZ, 8); ledcWrite(MOTOR_PIN[i], 0); }
#endif
}

void motorsSet(const uint8_t *amp, uint16_t hold_ms) {
#if HAPTICS
  bool on = false;
  for (int i = 0; i < MOTORS; i++) {
#if MOTORS == 4
    float a = amp[i];                           // one byte per motor
#else
    float a = sqrtf((float)amp[2 * i] * amp[2 * i] + (float)amp[2 * i + 1] * amp[2 * i + 1]);   // side i merges bytes 2i, 2i+1
#endif
    uint32_t v = a > 255.0f ? 255 : (uint32_t)(a + 0.5f);
    ledcWrite(MOTOR_PIN[i], v * MOTOR_MAX_DUTY / 255);
    on |= v > 0;
  }
  motorOff = on ? (millis() + hold_ms) | 1 : 0;
#endif
}

void motorsTick() {                             // safety: stop if the laptop goes quiet
#if HAPTICS
  if (motorOff && (int32_t)(millis() - motorOff) >= 0) {
    for (int i = 0; i < MOTORS; i++) ledcWrite(MOTOR_PIN[i], 0);
    motorOff = 0;
  }
#endif
}

bool readExact(WiFiClient &c, uint8_t *dst, size_t n, uint32_t timeout_ms = 2000) {
  size_t got = 0;
  uint32_t t0 = millis();
  while (got < n) {
    if (!c.connected() || millis() - t0 > timeout_ms) return false;
    int a = c.available();
    if (a <= 0) { motorsTick(); delay(1); continue; }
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
    gfx->flush();                               // canvas displays (transparent OLED): send the frame
  }
}

void message(const String &s) {
  select('B');
  gfx->fillScreen(RGB565_BLACK);
  gfx->setTextColor(RGB565_WHITE);
  gfx->setTextSize(gfx->width() >= 200 ? 2 : 1);
  gfx->setCursor(4, gfx->height() / 2 - 10);
  gfx->println(s);
  gfx->flush();
}

#if MICS > 0
// ---- microphones ------------------------------------------------------------------------------------
i2s_chan_handle_t micRx[2] = {nullptr, nullptr};   // [0] = right pair (master, makes the clock), [1] = left pair (slave)
WiFiServer micServer(MIC_PORT);
#define MIC_BLOCK 256                                // frames per block (8 ms at 32 kHz)

static i2s_std_config_t micConfig(int sd) {
  i2s_std_config_t c = {};
  c.clk_cfg = I2S_STD_CLK_DEFAULT_CONFIG(MIC_RATE);
  c.slot_cfg = I2S_STD_PHILIPS_SLOT_DEFAULT_CONFIG(I2S_DATA_BIT_WIDTH_32BIT, I2S_SLOT_MODE_STEREO);
  c.gpio_cfg.mclk = I2S_GPIO_UNUSED;
  c.gpio_cfg.bclk = (gpio_num_t)PIN_MIC_SCK;
  c.gpio_cfg.ws = (gpio_num_t)PIN_MIC_WS;
  c.gpio_cfg.dout = I2S_GPIO_UNUSED;
  c.gpio_cfg.din = (gpio_num_t)sd;
  return c;
}

bool micBegin() {
  i2s_chan_config_t cc = I2S_CHANNEL_DEFAULT_CONFIG(I2S_NUM_0, I2S_ROLE_MASTER);
  cc.dma_desc_num = 6;
  cc.dma_frame_num = MIC_BLOCK;
#if MICS == 4
  // the slave first: it routes SCK / WS (input) to I2S1; the master then drives the same two pins
  i2s_chan_config_t cs = cc;
  cs.id = I2S_NUM_1;
  cs.role = I2S_ROLE_SLAVE;
  i2s_std_config_t sl = micConfig(PIN_MIC_SD_L);
  if (i2s_new_channel(&cs, nullptr, &micRx[1]) != ESP_OK || i2s_channel_init_std_mode(micRx[1], &sl) != ESP_OK) return false;
#endif
  i2s_std_config_t ms = micConfig(PIN_MIC_SD_R);
  if (i2s_new_channel(&cc, nullptr, &micRx[0]) != ESP_OK || i2s_channel_init_std_mode(micRx[0], &ms) != ESP_OK) return false;
#if MICS == 4
  // the master set SCK / WS to output only: turn their input back on so the slave still hears them
  gpio_set_direction((gpio_num_t)PIN_MIC_SCK, GPIO_MODE_INPUT_OUTPUT);
  gpio_set_direction((gpio_num_t)PIN_MIC_WS, GPIO_MODE_INPUT_OUTPUT);
  if (i2s_channel_enable(micRx[1]) != ESP_OK) return false;     // waiting for the clock before it starts
#endif
  return i2s_channel_enable(micRx[0]) == ESP_OK;
}

static inline int16_t micSample(int32_t v) {
  int32_t s = v >> MIC_SHIFT;
  return s > 32767 ? 32767 : s < -32768 ? -32768 : (int16_t)s;
}

// runs on core 0: always drains the DMA (so the two ports stay in step), sends when a laptop is connected
void micTask(void *) {
  static int32_t raw[2][MIC_BLOCK * 2];
  static uint8_t out[4 + MIC_BLOCK * MICS * 2];
  micServer.begin();
  micServer.setNoDelay(true);
  WiFiClient c;
  uint32_t blocks = 0;
  for (;;) {
    size_t got[2] = {0, 0};
#if MICS == 4
    i2s_channel_read(micRx[1], raw[1], sizeof(raw[1]), &got[1], portMAX_DELAY);
#endif
    i2s_channel_read(micRx[0], raw[0], sizeof(raw[0]), &got[0], portMAX_DELAY);
    if (!c || !c.connected()) {
      c = micServer.available();
      if (c) {
        c.setNoDelay(true);
        uint8_t h[8] = {'V', 'M', MICS, 16, (uint8_t)(MIC_RATE >> 24), (uint8_t)(MIC_RATE >> 16), (uint8_t)(MIC_RATE >> 8), (uint8_t)MIC_RATE};
        c.write(h, 8);
        Serial.println("mic: laptop connected");
      }
      continue;
    }
    size_t frames = got[0] / 8;
#if MICS == 4
    frames = min(frames, got[1] / 8);
#endif
    out[0] = 'V'; out[1] = 'A'; out[2] = frames >> 8; out[3] = frames & 0xFF;
    int16_t *o = (int16_t *)(out + 4);                // little-endian on the ESP32-S3
    for (size_t i = 0; i < frames; i++) {
#if MICS == 4
      *o++ = micSample(raw[1][2 * i]);                // mic 1: left hinge (front, left slot)
      *o++ = micSample(raw[1][2 * i + 1]);            // mic 2: left ear bend (back)
#endif
      *o++ = micSample(raw[0][2 * i]);                // MICS 4: mic 3 right hinge     | MICS 2: LEFT hinge
      *o++ = micSample(raw[0][2 * i + 1]);            // MICS 4: mic 4 right ear bend  | MICS 2: RIGHT hinge
    }
    size_t n = 4 + frames * MICS * 2;
    if (c.write(out, n) != n) { c.stop(); Serial.println("mic: laptop gone"); }
    else if (++blocks % 1000 == 0) Serial.printf("mic: %lu blocks sent\n", blocks);
  }
}
#endif

#if HAS_CAMERA
// ---- camera (XIAO ESP32S3 Sense camera connector; none of these pins is used by the displays) ----
WiFiServer camServer(CAM_PORT);

bool cameraBegin() {
  camera_config_t c = {};
  c.pin_pwdn = -1;  c.pin_reset = -1;  c.pin_xclk = 10;
  c.pin_sccb_sda = 40;  c.pin_sccb_scl = 39;
  c.pin_d7 = 48;  c.pin_d6 = 11;  c.pin_d5 = 12;  c.pin_d4 = 14;
  c.pin_d3 = 16;  c.pin_d2 = 18;  c.pin_d1 = 17;  c.pin_d0 = 15;
  c.pin_vsync = 38;  c.pin_href = 47;  c.pin_pclk = 13;
  c.xclk_freq_hz = 20000000;
  c.ledc_timer = LEDC_TIMER_0;  c.ledc_channel = LEDC_CHANNEL_0;
  c.pixel_format = PIXFORMAT_JPEG;
  c.frame_size = CAM_SIZE;
  c.jpeg_quality = CAM_QUALITY;
  c.fb_count = 2;
  c.fb_location = CAMERA_FB_IN_PSRAM;
  c.grab_mode = CAMERA_GRAB_LATEST;              // always the newest picture
  if (esp_camera_init(&c) != ESP_OK) return false;
  sensor_t *s = esp_camera_sensor_get();         // OV2640 / OV3660 / OV5640: all auto-detected
  s->set_vflip(s, CAM_VFLIP);
  s->set_hmirror(s, CAM_HMIRROR);
  return true;
}

// runs on core 0 next to Wi-Fi; the display loop keeps core 1
void cameraTask(void *) {
  camServer.begin();
  camServer.setNoDelay(true);
  for (;;) {
    WiFiClient c = camServer.available();
    if (!c) { delay(20); continue; }
    c.setNoDelay(true);
    uint32_t n = 0, t0 = millis();
    while (c.connected()) {
      camera_fb_t *fb = esp_camera_fb_get();
      if (!fb) { delay(5); continue; }
      uint8_t hdr[6] = {'V', 'C', (uint8_t)(fb->len >> 24), (uint8_t)(fb->len >> 16), (uint8_t)(fb->len >> 8), (uint8_t)fb->len};
      bool ok = c.write(hdr, 6) == 6 && c.write(fb->buf, fb->len) == fb->len;
      esp_camera_fb_return(fb);
      if (!ok) break;
      uint8_t a = 0;                             // wait for the laptop's ack (one frame in flight)
      if (!readExact(c, &a, 1, 3000) || a != 'A') break;
      if (++n % 100 == 0) Serial.printf("camera: %lu frames, %.1f fps\n", n, n * 1000.0 / (millis() - t0));
    }
    c.stop();
  }
}
#endif

void setup() {
  motorsBegin();                                // first: motor pins must not float
  Serial.begin(115200);
  pinMode(PIN_CS_R, OUTPUT);
#if EYES == 2
  pinMode(PIN_CS_L, OUTPUT);
#endif
  select('B');                                  // both displays get the same init sequence
#if (defined(DISPLAY_ST7789_240) || defined(DISPLAY_ST7789_280)) && PIN_BL >= 0
  pinMode(PIN_BL, OUTPUT);
  digitalWrite(PIN_BL, HIGH);
#endif
#ifdef DISPLAY_SSD1309_128x64
  gfx->begin(8000000);                          // SSD1309 SPI: 10 MHz max (datasheet), 8 MHz is plenty for 1 KB frames
#else
  gfx->begin(40000000);                         // 40 MHz (datasheet max 62.5); use 20-27 MHz if long wires flicker
#endif
  for (int i = 0; i < EYES; i++) {
    buf[i] = (uint8_t *)ps_malloc(MAX_JPEG);
    if (!buf[i]) buf[i] = (uint8_t *)malloc(MAX_JPEG);   // no PSRAM (DevKitC-1 N8): 96 KB of internal RAM is fine
  }
  if (!buf[0] || (EYES == 2 && !buf[1])) { message("no PSRAM"); while (true) delay(1000); }
  message("Wi-Fi ...");
  WiFi.mode(WIFI_STA);
  WiFi.setSleep(false);                         // no power-save pauses: steady frame timing
  WiFi.begin(WIFI_SSID, WIFI_PASS);
  while (WiFi.status() != WL_CONNECTED) delay(200);
  MDNS.begin(BENCH ? (ROLE == 1 ? "vovi-bench-toled" : "vovi-bench-lcd") : (HAS_CAMERA || ROLE == 1) ? "vovi-hearing" : (ROTATION & 1) ? "vovi-watch" : "vovi-glasses");   // laptop can use <name>.local
  server.begin();
  server.setNoDelay(true);
#if HAS_CAMERA
  if (cameraBegin()) xTaskCreatePinnedToCore(cameraTask, "camera", 8192, nullptr, 1, nullptr, 0);
  else { message("no camera"); delay(2000); }
#endif
#if MICS > 0
  if (micBegin()) xTaskCreatePinnedToCore(micTask, "mic", 6144, nullptr, 2, nullptr, 0);
  else { message("no mics"); delay(2000); }
#endif
  message(WiFi.localIP().toString());           // the laptop needs this address
  Serial.printf("ready: %s:%d, %d display(s)%s, %d mic(s)%s\n", WiFi.localIP().toString().c_str(), PORT, EYES,
                HAS_CAMERA ? ", camera on port 3334" : "", MICS, MICS ? " on port 3336" : "");
}

void loop() {
  WiFiClient c = server.available();
  motorsTick();
  if (!c) { delay(10); return; }
  c.setNoDelay(true);
  select('B');
  gfx->fillScreen(RGB565_BLACK);                       // black = see-through
  gfx->flush();
  uint32_t frames = 0, t0 = millis();
  while (c.connected()) {
    uint8_t kind[2];
    if (!readExact(c, kind, 2, 10000) || kind[0] != 'V') break;
    uint32_t n0 = 0, n1 = 0;
    if (kind[1] == 'H') {                       // vibration: 4 amplitudes + hold ms, no reply
      uint8_t h[6];
      if (!readExact(c, h, 6)) break;
      motorsSet(h, ((uint16_t)h[4] << 8) | h[5]);
      continue;
    }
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
  uint8_t zero[4] = {0, 0, 0, 0};
  motorsSet(zero, 0);                           // laptop gone: motors off
  message(WiFi.localIP().toString());
}
