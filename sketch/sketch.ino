/*
 * DEFUSE THE Q! — Arduino UNO Q (STM32U585 MCU Sketch)
 * Controls the onboard 8x13 LED Matrix and MCU RGB LEDs (LED3 & LED4, Active Low)
 * Receives live game state from Linux MPU Python backend via Arduino_RouterBridge.
 *
 * NOTE: Do NOT call Serial1.begin() — Serial1 is reserved for Arduino_RouterBridge.
 * NOTE: Arduino_LED_Matrix on UNO Q Zephyr uses renderBitmap(frame, 8, 13) —
 *       NOT beginDraw/draw/endDraw (those are ArduinoGraphics text/shape APIs).
 */

#include <Arduino_LED_Matrix.h>
#include <Arduino_RouterBridge.h>

Arduino_LED_Matrix matrix;

// Glyph IDs shared with python/main.py
enum GlyphId {
  GLYPH_IDLE = 0,
  GLYPH_BOLT = 1,
  GLYPH_CROSS = 2,
  GLYPH_ARROW_R = 3,
  GLYPH_DIAMOND = 4,
  GLYPH_SKULL = 5,
  GLYPH_CHECK = 6,
  GLYPH_BOOM = 7
};

// RGB Color Codes shared with python/main.py
// 0=OFF, 1=RED, 2=GREEN, 3=BLUE, 4=YELLOW, 5=CYAN, 6=MAGENTA, 7=WHITE
enum RgbColor {
  COL_OFF = 0,
  COL_RED = 1,
  COL_GREEN = 2,
  COL_BLUE = 3,
  COL_YELLOW = 4,
  COL_CYAN = 5,
  COL_MAGENTA = 6,
  COL_WHITE = 7
};

// Pulse Modes: 0=STEADY, 1=SLOW_PULSE, 2=FAST_PULSE, 3=STRIKE_FLASH
volatile int currentGlyph = GLYPH_IDLE;
volatile int currentLed3 = COL_CYAN;
volatile int currentLed4 = COL_BLUE;
volatile int currentPulse = 1;
volatile int currentStrikes = 0;

unsigned long lastAnimMs = 0;
bool blinkPhase = true;
int idleCol = 0;

// 8 rows x 13 cols = 104 pixels per glyph
const uint8_t GLYPHS[8][104] = {
  // 0: IDLE (Q / Radar)
  {
    0,0,0,0,1,1,1,1,1,0,0,0,0,
    0,0,0,1,0,0,0,0,0,1,0,0,0,
    0,0,1,0,0,0,1,0,0,0,1,0,0,
    0,0,1,0,0,0,0,0,0,0,1,0,0,
    0,0,1,0,0,0,0,1,0,0,1,0,0,
    0,0,1,0,0,0,0,0,1,0,1,0,0,
    0,0,0,1,0,0,0,0,0,1,0,0,0,
    0,0,0,0,1,1,1,1,1,0,1,0,0
  },
  // 1: BOLT (Lightning)
  {
    0,0,0,0,0,0,1,1,1,0,0,0,0,
    0,0,0,0,0,1,1,1,0,0,0,0,0,
    0,0,0,0,1,1,1,0,0,0,0,0,0,
    0,0,0,1,1,1,1,1,1,1,0,0,0,
    0,0,0,0,0,0,1,1,1,0,0,0,0,
    0,0,0,0,0,1,1,1,0,0,0,0,0,
    0,0,0,0,1,1,0,0,0,0,0,0,0,
    0,0,0,1,1,0,0,0,0,0,0,0,0
  },
  // 2: CROSS (+)
  {
    0,0,0,0,0,1,1,1,0,0,0,0,0,
    0,0,0,0,0,1,1,1,0,0,0,0,0,
    0,0,1,1,1,1,1,1,1,1,1,0,0,
    0,0,1,1,1,1,1,1,1,1,1,0,0,
    0,0,1,1,1,1,1,1,1,1,1,0,0,
    0,0,0,0,0,1,1,1,0,0,0,0,0,
    0,0,0,0,0,1,1,1,0,0,0,0,0,
    0,0,0,0,0,0,0,0,0,0,0,0,0
  },
  // 3: ARROW_R (->)
  {
    0,0,0,0,0,0,0,1,0,0,0,0,0,
    0,0,0,0,0,0,0,1,1,0,0,0,0,
    0,1,1,1,1,1,1,1,1,1,0,0,0,
    0,1,1,1,1,1,1,1,1,1,1,0,0,
    0,1,1,1,1,1,1,1,1,1,1,0,0,
    0,1,1,1,1,1,1,1,1,1,0,0,0,
    0,0,0,0,0,0,0,1,1,0,0,0,0,
    0,0,0,0,0,0,0,1,0,0,0,0,0
  },
  // 4: DIAMOND (<>)
  {
    0,0,0,0,0,0,1,0,0,0,0,0,0,
    0,0,0,0,0,1,1,1,0,0,0,0,0,
    0,0,0,0,1,1,0,1,1,0,0,0,0,
    0,0,0,1,1,0,0,0,1,1,0,0,0,
    0,0,0,1,1,0,0,0,1,1,0,0,0,
    0,0,0,0,1,1,0,1,1,0,0,0,0,
    0,0,0,0,0,1,1,1,0,0,0,0,0,
    0,0,0,0,0,0,1,0,0,0,0,0,0
  },
  // 5: SKULL / DANGER
  {
    0,0,0,0,1,1,1,1,1,0,0,0,0,
    0,0,0,1,1,1,1,1,1,1,0,0,0,
    0,0,0,1,0,1,1,1,0,1,0,0,0,
    0,0,0,1,0,1,1,1,0,1,0,0,0,
    0,0,0,1,1,1,0,1,1,1,0,0,0,
    0,0,0,0,1,1,1,1,1,0,0,0,0,
    0,0,0,0,1,0,1,0,1,0,0,0,0,
    0,0,0,0,0,0,0,0,0,0,0,0,0
  },
  // 6: CHECKMARK (DEFUSED)
  {
    0,0,0,0,0,0,0,0,0,0,0,1,0,
    0,0,0,0,0,0,0,0,0,0,1,1,0,
    0,0,0,0,0,0,0,0,0,1,1,0,0,
    0,1,0,0,0,0,0,0,1,1,0,0,0,
    0,1,1,0,0,0,0,1,1,0,0,0,0,
    0,0,1,1,0,0,1,1,0,0,0,0,0,
    0,0,0,1,1,1,1,0,0,0,0,0,0,
    0,0,0,0,1,1,0,0,0,0,0,0,0
  },
  // 7: BOOM (EXPLOSION)
  {
    1,0,1,0,0,0,1,0,0,0,1,0,1,
    0,1,0,1,0,1,1,1,0,1,0,1,0,
    0,0,1,1,1,1,1,1,1,1,1,0,0,
    1,1,1,1,1,0,1,0,1,1,1,1,1,
    1,1,1,1,1,0,1,0,1,1,1,1,1,
    0,0,1,1,1,1,1,1,1,1,1,0,0,
    0,1,0,1,0,1,1,1,0,1,0,1,0,
    1,0,1,0,0,0,1,0,0,0,1,0,1
  }
};

uint8_t frameBuffer[104];

void writeRgbLed(int rPin, int gPin, int bPin, int colorCode) {
  // UNO Q RGB LEDs (LED3 & LED4) are Active Low: LOW = ON, HIGH = OFF
  bool r = (colorCode == COL_RED || colorCode == COL_YELLOW || colorCode == COL_MAGENTA || colorCode == COL_WHITE);
  bool g = (colorCode == COL_GREEN || colorCode == COL_YELLOW || colorCode == COL_CYAN || colorCode == COL_WHITE);
  bool b = (colorCode == COL_BLUE || colorCode == COL_CYAN || colorCode == COL_MAGENTA || colorCode == COL_WHITE);
  digitalWrite(rPin, r ? LOW : HIGH);
  digitalWrite(gPin, g ? LOW : HIGH);
  digitalWrite(bPin, b ? LOW : HIGH);
}

void applyHardwareLeds(bool showMatrix, bool flashLeds) {
  int gIdx = currentGlyph;
  if (gIdx < 0 || gIdx > 7) gIdx = 0;

  for (int i = 0; i < 104; i++) {
    frameBuffer[i] = showMatrix ? GLYPHS[gIdx][i] : 0;
  }

  // Bottom-left corner pixels encode current strike count (0..3) visibly on hardware!
  if (currentStrikes >= 1) frameBuffer[7 * 13 + 0] = 1;
  if (currentStrikes >= 2) frameBuffer[7 * 13 + 1] = 1;
  if (currentStrikes >= 3) frameBuffer[7 * 13 + 2] = 1;

  matrix.loadPixels(frameBuffer, 104);

#ifdef LED3_R
  if (currentPulse == 3) {
    // Strike alarm flashes both RGBs red
    writeRgbLed(LED3_R, LED3_G, LED3_B, flashLeds ? COL_RED : COL_OFF);
    writeRgbLed(LED4_R, LED4_G, LED4_B, flashLeds ? COL_RED : COL_OFF);
  } else {
    writeRgbLed(LED3_R, LED3_G, LED3_B, currentLed3);
    writeRgbLed(LED4_R, LED4_G, LED4_B, currentLed4);
  }
#endif
}

// RPC Endpoint invoked from Linux MPU Python via Bridge.call("set_bomb_state", ...)
void set_bomb_state(int glyphId, int led3Color, int led4Color, int pulseMode, int strikes) {
  currentGlyph = glyphId;
  currentLed3 = led3Color;
  currentLed4 = led4Color;
  currentPulse = pulseMode;
  currentStrikes = strikes;
  blinkPhase = true;
  applyHardwareLeds(true, true);
}

void setup() {
#ifdef LED3_R
  pinMode(LED3_R, OUTPUT);
  pinMode(LED3_G, OUTPUT);
  pinMode(LED3_B, OUTPUT);
  pinMode(LED4_R, OUTPUT);
  pinMode(LED4_G, OUTPUT);
  pinMode(LED4_B, OUTPUT);
#endif

  matrix.begin();
  Bridge.begin();
  Bridge.provide_safe("set_bomb_state", set_bomb_state);

  applyHardwareLeds(true, true);
}

void loop() {
  unsigned long now = millis();
  unsigned long interval = 500;
  if (currentPulse == 0) interval = 1000;      // STEADY
  else if (currentPulse == 1) interval = 550;  // SLOW PULSE
  else if (currentPulse == 2) interval = 180;  // FAST PULSE
  else if (currentPulse == 3) interval = 110;  // STRIKE ALARM

  if (now - lastAnimMs >= interval) {
    lastAnimMs = now;
    if (currentPulse == 0) {
      applyHardwareLeds(true, true);
    } else {
      blinkPhase = !blinkPhase;
      applyHardwareLeds(blinkPhase, blinkPhase);
    }
  }
  delay(20);
}
