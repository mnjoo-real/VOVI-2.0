// VoVi OLED sign demo (VOVI-1.0 board: ESP32-S3, 2x SSD1306 128x64, 4x INMP441).
//
// Live (live.py on the Mac, over the CP2102 USB-UART at 921600 baud):
//   board -> Mac : microphone audio, 16 kHz mono mix of the enabled mics + per-mic RMS
//   Mac -> board : finished 128x64 frames for each OLED (VoVi avatar / caption)
// Offline (no frame from the Mac for 3 s): loops the baked clip in frames.h
// (make_frames.py: VoVi SvgRenderer avatar on OLED1, caption + progress bar on OLED2).
//
// Wiring as the VOVI-1.0 firmware: OLED1 SDA17/SCL18 (Wire), OLED2 SDA19/SCL20 (Wire1), 0x3C.
// Mic1/2 SCK4 WS5 SD6 (I2S0, L/R), Mic3/4 SCK12 WS11 SD10 (I2S1, L/R).
// Both screens are mirrored left-right in the SSD1306 (segment remap) because they are viewed
// through a reflector; MIRROR 0 = normal.
// GPIO19/20 are the native USB pins: flash through the UART (CP2102) port.
//
// Serial protocol (little-endian):
//   audio  board->Mac : "VOA1" u16 n, u16 rms[4], i16 pcm[n]
//   frame  Mac->board : "VOF1" u8 screen(0/1), u8 bitmap[1024] (SSD1306 page format)
//   mics   Mac->board : "VOM1" u8 mask (bit i = mic i+1 in the mix), u8 gain shift (8..20)
//   probe  Mac->board : "VOP1" u8 bits: bit0 pull-up on SD GPIO6 (mic1/2), bit1 on SD GPIO10 (mic3/4).
//                       A slot no mic drives then reads all ones instead of 0 (wiring diagnosis).
#include <Wire.h>
#include "driver/i2s_std.h"
#include "driver/gpio.h"
#include "frames.h"

static const uint8_t ADDR = 0x3C;
#define MIRROR 1
static TwoWire &SIGN_BUS = Wire;      // OLED1 SDA17/SCL18
static TwoWire &CAPTION_BUS = Wire1;  // OLED2 SDA19/SCL20
static const uint32_t BAUD = 921600;
static const int SR = 16000;
static const int N = 256;             // samples per audio packet (16 ms)
static const uint32_t OFFLINE_MS = 3000;

static const uint8_t INIT[] = {
  0xAE, 0xD5, 0x80, 0xA8, 0x3F, 0xD3, 0x00, 0x40, 0x8D, 0x14, 0x20, 0x00,
  MIRROR ? 0xA0 : 0xA1, 0xC8, 0xDA, 0x12, 0x81, 0xCF, 0xD9, 0xF1, 0xDB, 0x40, 0xA4, 0xA6, 0xAF};

static bool ok[2];
static uint8_t buf[1024];
static uint8_t rx[1024];
static volatile uint32_t lastFrameMs = 0;
static volatile uint8_t micMask = 0x0F;
static volatile uint8_t gainShift = 14;   // 32-bit slot >> 14 = 24-bit sample x 4 in int16 range
static i2s_chan_handle_t rxch[2];

// ------------------------------------------------------------------ OLED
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

// ------------------------------------------------------------------ microphones
static void i2sInit(int idx, int port, int sck, int ws, int sd) {
  i2s_chan_config_t cc = I2S_CHANNEL_DEFAULT_CONFIG((i2s_port_t)port, I2S_ROLE_MASTER);
  cc.dma_desc_num = 8;
  cc.dma_frame_num = N;
  ESP_ERROR_CHECK(i2s_new_channel(&cc, NULL, &rxch[idx]));
  i2s_std_config_t sc = {
    .clk_cfg = I2S_STD_CLK_DEFAULT_CONFIG(SR),
    .slot_cfg = I2S_STD_PHILIPS_SLOT_DEFAULT_CONFIG(I2S_DATA_BIT_WIDTH_32BIT, I2S_SLOT_MODE_STEREO),
    .gpio_cfg = {.mclk = I2S_GPIO_UNUSED, .bclk = (gpio_num_t)sck, .ws = (gpio_num_t)ws,
                 .dout = I2S_GPIO_UNUSED, .din = (gpio_num_t)sd,
                 .invert_flags = {false, false, false}},
  };
  ESP_ERROR_CHECK(i2s_channel_init_std_mode(rxch[idx], &sc));
  ESP_ERROR_CHECK(i2s_channel_enable(rxch[idx]));
}

static void audioTask(void *) {
  static int32_t raw[2][N * 2];
  static uint8_t pkt[4 + 2 + 8 + N * 2];
  memcpy(pkt, "VOA1", 4);
  pkt[4] = N & 0xFF; pkt[5] = N >> 8;
  int16_t *pcm = (int16_t *)(pkt + 14);
  for (;;) {
    size_t got;
    for (int b = 0; b < 2; ++b)
      i2s_channel_read(rxch[b], raw[b], sizeof(raw[b]), &got, portMAX_DELAY);
    uint8_t mask = micMask, sh = gainShift;
    int nmic = __builtin_popcount(mask);
    double sq[4] = {0, 0, 0, 0};
    for (int i = 0; i < N; ++i) {
      int32_t ch[4] = {raw[0][2 * i] >> sh, raw[0][2 * i + 1] >> sh,
                       raw[1][2 * i] >> sh, raw[1][2 * i + 1] >> sh};
      int32_t mix = 0;
      for (int c = 0; c < 4; ++c) {
        sq[c] += (double)ch[c] * ch[c];
        if (mask & (1 << c)) mix += ch[c];
      }
      if (nmic) mix /= nmic;
      pcm[i] = (int16_t)constrain(mix, -32768, 32767);
    }
    for (int c = 0; c < 4; ++c) {
      uint32_t r = (uint32_t)sqrt(sq[c] / N);
      if (r > 65535) r = 65535;
      pkt[6 + 2 * c] = r & 0xFF; pkt[7 + 2 * c] = r >> 8;
    }
    Serial.write(pkt, sizeof(pkt));
  }
}

// ------------------------------------------------------------------ Mac -> board
static int readExact(uint8_t *dst, int n, uint32_t timeoutMs) {
  int got = 0;
  uint32_t t0 = millis();
  while (got < n && millis() - t0 < timeoutMs) {
    int a = Serial.available();
    if (a > 0) got += Serial.readBytes(dst + got, min(a, n - got));
    else delay(1);
  }
  return got;
}

static void pollSerial() {
  static uint32_t win = 0;              // last 4 bytes, newest in the low byte
  while (Serial.available()) {
    win = (win << 8) | (uint8_t)Serial.read();
    if (win == 0x564F4631) {            // "VOF1"
      win = 0;
      uint8_t screen;
      if (readExact(&screen, 1, 200) != 1 || screen > 1) continue;
      if (readExact(rx, 1024, 500) != 1024) continue;
      lastFrameMs = millis() | 1;
      if (ok[screen]) oledShow(screen == 0 ? Wire : Wire1, rx);
    } else if (win == 0x564F5031) {     // "VOP1"
      win = 0;
      uint8_t m;
      if (readExact(&m, 1, 200) != 1) continue;
      gpio_set_pull_mode(GPIO_NUM_6, (m & 1) ? GPIO_PULLUP_ONLY : GPIO_FLOATING);
      gpio_set_pull_mode(GPIO_NUM_10, (m & 2) ? GPIO_PULLUP_ONLY : GPIO_FLOATING);
    } else if (win == 0x564F4D31) {     // "VOM1"
      win = 0;
      uint8_t m[2];
      if (readExact(m, 2, 200) != 2) continue;
      micMask = m[0] & 0x0F;
      if (m[1] >= 8 && m[1] <= 20) gainShift = m[1];
    }
  }
}

// ------------------------------------------------------------------ main
void setup() {
  Serial.setRxBufferSize(8192);
  Serial.setTxBufferSize(4096);
  Serial.begin(BAUD);
  Wire.begin(17, 18, 400000);
  Wire1.begin(19, 20, 400000);
  ok[0] = oledInit(Wire);
  ok[1] = oledInit(Wire1);
  i2sInit(0, I2S_NUM_0, 4, 5, 6);
  i2sInit(1, I2S_NUM_1, 12, 11, 10);
  xTaskCreatePinnedToCore(audioTask, "mic", 8192, NULL, 5, NULL, 1);
}

void loop() {
  static int f = 0;
  static uint32_t next = 0;
  pollSerial();
  bool online = lastFrameMs && millis() - lastFrameMs < OFFLINE_MS;
  if (online || (int32_t)(millis() - next) < 0) { delay(1); return; }
  next = millis() + FRAME_MS;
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
  f = (f + 1) % SIGN_FRAMES;
}
